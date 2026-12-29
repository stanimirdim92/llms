
from pydantic import BaseModel, ConfigDict, Field

# `datetime` must stay a runtime import. This module has no `from __future__ import
# annotations`, so pydantic evaluates these annotations eagerly when it builds the model
# classes; moving it into a TYPE_CHECKING block (as ruff's TC003 suggests) makes
# DocumentStatusResponse fail at import with an unresolvable `datetime` name.


class AskRequest(BaseModel):
    """Carries no tenant/session field, by design.

    Retrieval scope comes from the `x-api-key` header via `api/deps.py::current_tenant`. An
    earlier version accepted `session_id` here, which let any caller read another tenant's
    documents just by passing their id. `extra="forbid"` makes a request that still sends
    one fail with a 422 rather than being silently ignored -- a stale client is told plainly
    instead of quietly getting results scoped to somebody else.
    """

    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=1,
        max_length=4000,
        description="The question to answer, grounded in the retrieved documents. Bounded at 4000 "
        "characters -- roughly 1000 tokens, far more than any real question and well under the "
        "context the retrieved chunks need.",
    )
    """Bounded, unlike every other free-text field's sibling in this file was not.

    Unbounded, the only ceiling was nginx's upload-sized body limit, so a single request could
    push a megabyte of prose straight into an embedding call and a generation call -- a cost
    and latency amplifier with no guard, and one whose provider-side rejection would surface
    as an opaque 500 rather than a 422 naming the problem.
    """


class CitationResponse(BaseModel):
    quoted_text: str = Field(description="The exact source text the answer is grounded in")
    chunk_id: str = Field(description="Identifier of the specific chunk this citation points to")
    doc_id: str = Field(description="Identifier of the document the cited chunk belongs to")
    page_no: int | None = Field(description="Page number the citation was found on, if known")


class RetrievedChunkResponse(BaseModel):
    chunk_id: str = Field(description="Identifier of this chunk")
    doc_id: str = Field(description="Identifier of the document this chunk belongs to")
    chunk_type: str = Field(description='Kind of content this chunk holds -- "text", "table", or "figure"')
    page_no: int | None = Field(description="Page number this chunk was found on, if known")
    section_path: str = Field(description="Section heading path within the document, if available")
    text: str = Field(description="The chunk's content (prose, a serialized table, or a figure caption)")


class AskResponse(BaseModel):
    answer: str = Field(description="The generated answer text")
    scoped_to: list[str] = Field(
        default_factory=list,
        description="Filenames the search was restricted to, because the question named them. "
        "Empty means every document this tenant has uploaded was searched. Present so "
        "narrowing is never silent -- an answer drawn from one document reads identically to one "
        "drawn from everything.",
    )
    citations: list[CitationResponse] = Field(description="Sources the answer explicitly cites")
    retrieved_chunks: list[RetrievedChunkResponse] = Field(
        description="Every chunk retrieved and reranked for this question, cited or not"
    )
    truncated: bool = Field(
        default=False,
        description="True when the answer was cut off by the model's token ceiling rather than "
        "finished. The text ends mid-sentence and `citations` is short, because citation blocks "
        "arrive as the text is generated -- so a client must not present a truncated answer as a "
        "complete one. Re-ask a narrower question rather than retrying the same one.",
    )

