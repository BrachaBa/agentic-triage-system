from google import genai

EMBEDDING_MODEL = "models/gemini-embedding-001"


async def embed(chunk: str, client: genai.Client) -> list[float]:
    """Embed a text chunk asynchronously using text-embedding-004."""
    response = await client.aio.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=chunk,
    )
    return list(response.embeddings[0].values)


def embed_sync(chunk: str, client: genai.Client) -> list[float]:
    """Embed a text chunk synchronously (used during ingestion before event loop)."""
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=chunk,
    )
    return list(response.embeddings[0].values)
