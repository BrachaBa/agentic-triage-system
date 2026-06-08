from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.triage import TriageJob
    from rag.store import RAGSystem

from .store import retrieve


async def run_rag_node(job: "TriageJob", rag_system: "RAGSystem") -> list[dict]:
    """
    Retrieve relevant knowledge chunks for the triage job and store them on the job.

    Uses the raw user input as the query. Returns the list of retrieved chunks.
    """
    query = job.raw_input
    chunks = retrieve(query, rag_system)
    job.rag_context = chunks
    return chunks
