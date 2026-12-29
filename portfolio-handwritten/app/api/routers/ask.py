
from fastapi import APIRouter

from app.api.schemas import AskRequest, AskResponse, CitationResponse, RetrievedChunkResponse

# from app.generation.answer_service import Answer, AnswerService
# from app.generation.corpus_answer_service import AggregateAnswerService
# from app.generation.intent_router import Intent, IntentUnavailableError, classify_intent
# from app.registry.db import list_document_records
# from app.retrieval.document_scope import DocumentScope, mentions_a_document, resolve_scope
# from app.vectorstore.qdrant_store import RetrievalUnavailableError

router = APIRouter()

_OUT_OF_SCOPE_ANSWER = (
    "I can only answer questions grounded in the documents you've uploaded. This one isn't -- "
    "ask about something in your documents, or check GET /v1/documents for what's searchable."
)
_AGGREGATE_NOT_SUPPORTED_ANSWER = (
    "Questions spanning your whole document collection aren't supported yet. Ask about one "
    "document or a specific fact instead."
)
"""The `aggregate` answer while `AGGREGATE_ANSWERING` is off. Its real answer path (Phase 2.4,
`corpus_answer_service.py`) is built but ships only once the eval says it beats this refusal.
Refusing honestly still beats routing the question through the factual pipeline, which would
answer a collection-wide question from the five chunks nearest one embedding."""

#
# @lru_cache
# def _service() -> AnswerService:
#     return AnswerService()
#
#
# @lru_cache
# def _aggregate_service() -> AggregateAnswerService:
#     return AggregateAnswerService()
#
#
# def _answer_response(result: Answer, *, scoped_to: list[str]) -> AskResponse:
#     """An answer built from retrieved chunks, factual or corpus-level, in the one response shape."""
#     return AskResponse(
#         answer=result.text,
#         scoped_to=scoped_to,
#         citations=[
#             CitationResponse(quoted_text=c.quoted_text, chunk_id=c.chunk_id, doc_id=c.doc_id, page_no=c.page_no)
#             for c in result.citations
#         ],
#         retrieved_chunks=[
#             RetrievedChunkResponse(
#                 chunk_id=doc.metadata.get("chunk_id", ""),
#                 doc_id=doc.metadata.get("doc_id", ""),
#                 chunk_type=doc.metadata.get("chunk_type", "text"),
#                 page_no=doc.metadata.get("page_no"),
#                 section_path=doc.metadata.get("section_path", ""),
#                 text=doc.page_content,
#             )
#             for doc in result.retrieved_chunks
#         ],
#         truncated=result.truncated,
#     )
#
#
# def _plain_answer(text: str) -> AskResponse:
#     """An `AskResponse` for the three intents Phase 2.0 doesn't retrieve for -- no citations, no
#     retrieved chunks, because nothing was retrieved. Same response shape as a normal answer so
#     callers don't need a second code path for "the system chose not to search".
#     """
#     return AskResponse(answer=text, citations=[], retrieved_chunks=[])
#
#
# async def _document_summary(tenant_id: str) -> str:
#     """Answers a `metadata` question straight from the registry -- Phase 2.0's whole point.
#
#     Mirrors `GET /v1/documents`'s own read and default `limit` (100, not `_document_scope`'s
#     200) so a metadata question and the listing endpoint report the same count for the same
#     tenant. Retrieval cannot answer this class of question at all: the embedding of "list my
#     documents" lands nearest whatever chunk happens to be semantically adjacent, which is how a
#     metadata question reached production grounded in a stranger's figure-caption text.
#     """
#     await init_db()
#     async with get_session() as session:
#         records = await list_document_records(session, tenant_id=tenant_id, limit=100)
#
#     if not records:
#         return "You haven't uploaded any documents yet."
#     lines = [f"You have {len(records)} document{'s' if len(records) != 1 else ''}:"]
#     lines.extend(f"- {record.filename} ({record.status}, {record.chunk_count} chunks)" for record in records)
#     return "\n".join(lines)
#
#
# async def _document_scope(question: str, tenant_id: str) -> DocumentScope:
#     """Resolve a filename or `doc_id` named in the question against what this caller may read.
#
#     The registry read is gated on `mentions_a_document` so the common case -- a question that
#     names nothing -- costs no query. `list_document_records` puts `tenant_id` in the WHERE
#     clause, so a resolved `doc_id` is always one the caller owns. That is the ownership check
#     required before any id reaches a Qdrant filter: matching on a client-supplied id alone
#     would resolve to another tenant's document while looking entirely correct.
#
#     This used to call a separate `list_scope_candidates`, because the curated corpus made "what
#     may I scope to" wider than "what do I own". The corpus is gone, so they are the same query
#     and there is one function again. Do not reintroduce a second one: the last time two existed
#     they disagreed, and the disagreement was a 404 on every document the docs told callers to
#     name.
#     """
#     if not mentions_a_document(question):
#         return DocumentScope()
#
#     await init_db()
#     async with get_session() as session:
#         # 200, not the 100 `GET /v1/documents` renders: this resolves a *name* a caller typed,
#         # so the net has to be wider than what a listing page shows.
#         records = await list_document_records(session, tenant_id=tenant_id, limit=200)
#     return resolve_scope(question, records)


@router.post(
    "/ask",
    tags=["ask"],
    summary="Ask a question over the documents your tenant has uploaded",
    description="Retrieves relevant chunks, reranks them, and generates a cited answer grounded only "
    "in what was retrieved. Searches **only** documents uploaded by the tenant the `x-api-key` "
    "header authenticates as -- never another tenant's, and there is no shared corpus. A tenant "
    "that has uploaded nothing has nothing to search. Requires a valid API key.\n\n"
    "Naming one of your own documents in the question restricts the search to that document, "
    "and `scoped_to` in the response says which. Either identifier works, both exactly as "
    "`GET /v1/documents` reports them: the **filename** written in full with its extension "
    "('give me the contents of report.pdf'), or the **doc_id**, bare or behind a `doc_id=` "
    "marker.\n\nNaming a document you do not have returns **404** rather than silently "
    "searching everything; naming one of yours that is still ingesting (or that failed) returns "
    "**409**, because answering from a document with no chunks yet would be a confident lie about "
    "a document nothing searched.",
    response_description="A cited answer, its citations, and every chunk that was retrieved/reranked",
    #dependencies=[Depends(rate_limited("ask", "rate_limit_ask"))],
)
async def ask(request: AskRequest) -> AskResponse:
    return await answer_question(request.question)


async def answer_question(question: str) -> AskResponse:
    # Dummy data until this calls Claude.
    text = "A token is a small piece of text, often a part of a word."
    return AskResponse(
        answer=f"[dummy] You asked: {question}",
        citations=[CitationResponse(quoted_text=text, chunk_id="chunk-1", doc_id="doc-1", page_no=1)],
        retrieved_chunks=[
            RetrievedChunkResponse(
                chunk_id="chunk-1",
                doc_id="doc-1",
                chunk_type="text",
                page_no=1,
                section_path="Tokens",
                text=text,
            )
        ],
    )
