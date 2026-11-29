"""Shared async SQLAlchemy engine and session, via psycopg 3's native asyncio support
(`postgresql+psycopg` + `create_async_engine` -- no separate async driver package needed,
unlike MySQL's psycopg2/aiomysql split).

Lives here rather than in `registry/db.py` (its previous home) because it is no longer
registry-specific: `app/auth/` needs the same engine, and having auth import from a module
named for the document registry would be misleading about what owns what.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

import structlog
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import get_settings

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from sqlalchemy import Connection
    from sqlalchemy.ext.asyncio import AsyncConnection

log = structlog.get_logger(__name__)

_ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
"""Resolved from this file, not the process's working directory. The api runs from `/app`, the CLI
from the repo root, and pytest from wherever it was invoked -- a relative path works in some of
those and silently picks up nothing in the others."""

_INITIAL_REVISION = "2adf560892da"
"""The revision whose schema `SQLModel.metadata.create_all` used to produce. Only used to stamp a
database that predates Alembic; see `_migrate_to_head`. Do not repoint this at a later revision --
it would claim migrations had run that never did."""

# Advisory-lock key serializing schema creation across processes. Arbitrary, but must be
# identical in every process: Postgres advisory locks are bare int64 keys in one global
# namespace per database, so this only has to avoid colliding with another user of the same
# database. Nothing else in this project takes advisory locks.
_SCHEMA_LOCK_KEY = 8_242_197_531_004_112


@lru_cache
def get_engine() -> AsyncEngine:
    """The app's own connection, as `app_db_user` -- never `postgres_user`.

    This is what makes `documentrecord`'s row-level-security policy real rather than
    decorative. `postgres_user` is the postgres image's bootstrap account, which the official
    image always creates as a superuser, and a superuser bypasses RLS regardless of `FORCE ROW
    LEVEL SECURITY` -- silently, with no error to notice. Every request-time query (this
    engine, via `get_session()`) has to run as a role RLS actually applies to, or the whole
    point of the migration that creates `app_db_user` is theatre. `get_admin_engine()` below is
    the deliberate exception, confined to schema DDL.
    """
    settings = get_settings()
    # Postgres' own client encoding is negotiated automatically by psycopg 3 and matches
    # the server's (UTF8, per docker-compose.yml's postgres POSTGRES_INITDB_ARGS) -- there
    # isn't a `charset` connect param the way MySQL needs `utf8mb4` to opt into full
    # 4-byte Unicode; plain Postgres UTF8 already covers that, so nothing to set here.
    return create_async_engine(
        settings.app_database_url.get_secret_value(),
        pool_pre_ping=True,  # reconnect instead of surfacing a dead-connection error
        pool_recycle=settings.db_pool_recycle,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
    )


@lru_cache
def get_admin_engine() -> AsyncEngine:
    """The schema-owning connection, as `postgres_user` -- for DDL only.

    Used by `init_db` (Alembic, procrastinate's one-time schema apply) and nothing else.
    Row-level security does not stop this role from seeing every tenant's rows -- it is the
    postgres image's bootstrap superuser, and superusers bypass RLS unconditionally. That is
    correct for a migration; it would be the opposite of correct for a request. Do not reach
    for this engine from `app/api/` or `app/worker/tasks.py` -- if a query needs it, that query
    needs to go through `get_engine()` and a documented reason it's exempt from RLS, not a
    quieter way to bypass the policy this file exists to enforce.
    """
    settings = get_settings()
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_recycle=settings.db_pool_recycle,
        # Deliberately small and separate from the request-serving pool's budget: this engine
        # exists for the one boot-time migration burst, not for steady traffic, and its
        # connections must not compete with `get_engine()`'s for a share of Postgres'
        # `max_connections` (see `db_pool_size`'s own docstring for that arithmetic).
        pool_size=2,
        max_overflow=1,
        pool_timeout=settings.db_pool_timeout,
    )


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), class_=AsyncSession, expire_on_commit=False)


_init_lock = asyncio.Lock()
_initialized = False


async def init_db() -> None:
    """Bring the schema to head. Cheap to call repeatedly -- it does real work once per process
    and returns immediately afterwards.

    The run-once guard is not just tidiness: callers include `ingest_document`, so without
    it every single document ingest would pay an Alembic version-check round-trip. The lock
    makes concurrent first calls (two uploads racing on a fresh process) do the DDL once
    rather than both attempting it.

    Alembic owns our tables now (`_migrate_to_head`), procrastinate owns its own
    (`_apply_procrastinate_schema`). The model modules are imported by `migrations/env.py` rather
    than here, because that is where `SQLModel.metadata` has to be populated -- a model whose module
    is not imported there is invisible to `--autogenerate` and its table is silently omitted from the
    migration, which is the same failure this used to warn about for `create_all`.
    """
    global _initialized  # noqa: PLW0603
    if _initialized:
        return

    async with _init_lock:
        if _initialized:  # another coroutine won the race while we waited
            return
        # The asyncio lock above only serializes coroutines *within one process*, which is not
        # the concurrency that matters here: gunicorn boots GUNICORN_WORKERS processes at once,
        # each running this lifespan, and the `worker` container runs it too. All of them raced
        # the DDL below. `create_all`'s checkfirst and procrastinate's existence check are both
        # check-then-create, so the loser gets a DuplicateObject/DuplicateTable at startup --
        # observed as `type "procrastinate_job_status" already exists`, which crashed a gunicorn
        # worker and read as a database fault rather than a race.
        #
        # A Postgres advisory lock is the cross-process equivalent. Transaction-scoped
        # (`_xact_`), so it releases when this block exits even if the DDL raises -- a
        # session-level lock leaked by a crashed process would deadlock every later boot.
        async with get_admin_engine().begin() as conn:
            await conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _SCHEMA_LOCK_KEY})
            await _migrate_to_head(conn)
            # Inside the lock on purpose: a process that waited here must re-check rather than
            # act on what it saw before the winner ran.
            await _apply_procrastinate_schema(conn)
        await _verify_runtime_role()
        _initialized = True


async def _verify_runtime_role() -> None:
    """Refuse startup if the runtime connection can bypass document row-level security.

    `APP_DATABASE_URL` is an operator-provided full DSN override, so its name alone cannot
    prove that it connects as a restricted role. PostgreSQL silently skips RLS for superusers
    and roles with `BYPASSRLS`, including when `FORCE ROW LEVEL SECURITY` is enabled.
    """
    async with get_engine().connect() as conn:
        result = await conn.execute(
            text("SELECT rolname, rolsuper, rolbypassrls FROM pg_catalog.pg_roles WHERE rolname = current_user")
        )
        role = result.one_or_none()

    if role is None:
        msg = "Unable to verify the runtime PostgreSQL role; refusing to continue."
        raise RuntimeError(msg)
    if role.rolsuper or role.rolbypassrls:
        msg = f"Runtime PostgreSQL role {role.rolname!r} must not be SUPERUSER or BYPASSRLS."
        raise RuntimeError(msg)


async def _migrate_to_head(conn: AsyncConnection) -> None:
    """Bring our own tables to the latest Alembic revision. Must hold `_SCHEMA_LOCK_KEY`.

    Replaced `SQLModel.metadata.create_all`, which creates missing *tables* and never missing
    *columns*: adding a field to an existing model changed nothing, this function reported success,
    and the next query failed with `column ... does not exist`. Dropping the volume was the
    documented workaround, and it stopped being acceptable once Postgres held tenants and API keys,
    which are not rebuildable.

    Runs on the caller's connection so the migration is inside the transaction already holding the
    advisory lock. Alembic would otherwise open its own, and the lock would not cover the DDL at all.

    **A database built by the old `create_all` has the tables but no `alembic_version`.** Running
    `upgrade head` there would try to create tables that already exist and fail every boot, so it is
    stamped at the initial revision instead and later revisions apply normally. Rule 8: the absent
    version row has to mean "this is the schema the first revision describes", which is what
    `create_all` produced.
    """
    from alembic import command  # noqa: PLC0415 -- keeps import cost off every non-boot import
    from alembic.config import Config  # noqa: PLC0415
    from alembic.runtime.migration import MigrationContext  # noqa: PLC0415

    def _run(sync_conn: Connection) -> None:
        # All of it inside one `run_sync`: alembic's commands are synchronous and
        # `context.configure(connection=...)` wants a sync `Connection`. Handing them the
        # `AsyncConnection` fails inside `Dialect.has_table` with a message about internal dialect
        # use, which reads as an alembic bug rather than the wrong connection type.
        config = Config(str(_ALEMBIC_INI))
        config.attributes["connection"] = sync_conn

        if MigrationContext.configure(sync_conn).get_current_revision() is None and inspect(sync_conn).has_table(
            "documentrecord"
        ):
            log.info("db.stamping_pre_alembic_schema", revision=_INITIAL_REVISION)
            command.stamp(config, _INITIAL_REVISION)

        command.upgrade(config, "head")

    await conn.run_sync(_run)


async def _apply_procrastinate_schema(conn: AsyncConnection) -> None:
    """Create procrastinate's tables/functions on first run.

    Must be called while holding `_SCHEMA_LOCK_KEY` -- it takes the passed-in connection rather
    than opening its own so the caller's lock genuinely covers the check and the apply.

    Done here rather than as a documented `procrastinate schema --apply` deploy step because a
    forgotten deploy step fails at runtime as "relation procrastinate_jobs does not exist" --
    the same confusing shape this module's docstring already warns about for un-imported model
    modules. One less thing to remember, failing at startup instead of on first upload.

    Guarded by an existence check because `procrastinate/sql/schema.sql` uses bare
    `CREATE TABLE`, not `IF NOT EXISTS` -- calling `apply_schema_async` unconditionally would
    fail on every start after the first. Checked, not assumed.

    **This covers the initial install only, not version upgrades.** Bumping procrastinate to a
    release that changes its schema still needs `procrastinate schema --migrate` (or the
    per-version SQL under `procrastinate/sql/migrations/`); this function will see the tables
    already there and do nothing. That's the honest boundary of the convenience.
    """
    from app.worker.app import app as procrastinate_app  # noqa: PLC0415 -- avoids an import cycle

    if (await conn.execute(text("SELECT to_regclass('procrastinate_jobs')"))).scalar() is None:
        # Runs on procrastinate's own pool, not `conn` -- its schema SQL is a single multi-statement
        # script its connector executes itself. That's a second connection, so the ordering matters:
        # this is awaited to completion (and its DDL committed) before the caller's transaction ends
        # and releases the advisory lock, which is what makes the next process see a finished schema
        # rather than a half-built one.
        async with procrastinate_app.open_async():
            await procrastinate_app.schema_manager.apply_schema_async()

    # Without these, every upload is a 500 (`permission denied for table procrastinate_jobs`): the
    # api enqueues as `app_db_user`. The migration's `ALTER DEFAULT PRIVILEGES` does not reach these
    # tables -- it is still uncommitted on `conn` when procrastinate's own connection creates them.
    # Run on every start, not only after a fresh apply, so a database built before this fix is
    # repaired too. Both statements are idempotent. The role name is operator config, not input.
    role = get_settings().app_db_user
    await conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"))
    await conn.execute(text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"))


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_session_factory()() as session:
        yield session
