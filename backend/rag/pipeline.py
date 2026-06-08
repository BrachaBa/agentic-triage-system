from google import genai

from .store import RAGSystem, retrieve

DEFAULT_MODEL = "gemini-2.5-flash"


async def answer_question(
    question: str,
    client: genai.Client,
    model: str = DEFAULT_MODEL,
    rag_system: RAGSystem | None = None,
    k: int = 4,
) -> str:
    """
    Full RAG pipeline: retrieve relevant chunks → build prompt → generate answer.

    If rag_system is None, answers without retrieval context.
    """
    context_block = ""
    if rag_system is not None:
        chunks = retrieve(question, rag_system, k=k)
        if chunks:
            context_parts = [
                f"[Source: {c.get('source', 'unknown')}]\n{c['text']}"
                for c in chunks
            ]
            context_block = (
                "Use the following organizational knowledge to answer the question.\n\n"
                + "\n\n".join(context_parts)
                + "\n\n"
            )

    prompt = (
        f"{context_block}"
        f"Question: {question}\n\n"
        "Answer concisely and accurately based on the provided context. "
        "If the context doesn't contain relevant information, say so."
    )

    response = await client.aio.models.generate_content(
        model=model,
        contents=prompt,
    )
    return response.text or ""
