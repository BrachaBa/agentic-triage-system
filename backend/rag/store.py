import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import chromadb
from chromadb import Collection

from .chunker import chunk_text
from .embedder import embed_sync


@dataclass
class RAGSystem:
    client: object  # genai.Client
    collection: Collection
    data_dir: str = "data"
    k: int = 4


class _GeminiEmbeddingFunction(chromadb.EmbeddingFunction):
    """Synchronous ChromaDB embedding function backed by Gemini text-embedding-004."""

    def __init__(self, genai_client):
        self._client = genai_client

    def __call__(self, input: chromadb.Documents) -> chromadb.Embeddings:
        return [embed_sync(doc, self._client) for doc in input]


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Strip YAML front-matter, return (metadata_dict, body)."""
    metadata: dict = {}
    if text.startswith("---"):
        end = text.find("---", 3)
        if end != -1:
            fm_block = text[3:end].strip()
            for line in fm_block.splitlines():
                if ":" in line:
                    key, _, val = line.partition(":")
                    metadata[key.strip()] = val.strip()
            text = text[end + 3 :].strip()
    return metadata, text


def ingest_data(
    documents: list[dict],
    client,
    collection_name: str = "org_knowledge",
    persist_dir: str = "data/chroma_db",
    chunk_size: int = 500,
    overlap: int = 100,
) -> RAGSystem:
    """
    Build (or reuse) a ChromaDB collection from a list of document dicts.

    Each document dict must have:
        - "text"   : str  — raw content (may include YAML front-matter)
        - "source" : str  — human-readable identifier (filename, URL, …)

    Skips ingestion if the collection already has documents.
    """
    Path(persist_dir).mkdir(parents=True, exist_ok=True)
    chroma_client = chromadb.PersistentClient(path=persist_dir)

    embed_fn = _GeminiEmbeddingFunction(client)
    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    if collection.count() > 0:
        return RAGSystem(client=client, collection=collection)

    ids, texts, metadatas = [], [], []
    for doc in documents:
        meta_fm, body = _parse_frontmatter(doc["text"])
        source = doc.get("source", "unknown")
        chunks = chunk_text(body, chunk_size=chunk_size, overlap=overlap)
        for i, chunk in enumerate(chunks):
            chunk_id = f"{source}__chunk_{i}"
            ids.append(chunk_id)
            texts.append(chunk)
            metadatas.append({"source": source, **meta_fm})

    if ids:
        collection.add(documents=texts, ids=ids, metadatas=metadatas)

    return RAGSystem(client=client, collection=collection)


def retrieve(query: str, rag_system: RAGSystem, k: int | None = None) -> list[dict]:
    """
    Return k most relevant chunks for the query.

    Each result dict: {"text": str, "source": str, "distance": float}
    """
    n = k if k is not None else rag_system.k
    results = rag_system.collection.query(query_texts=[query], n_results=n)

    chunks: list[dict] = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc, meta, dist in zip(docs, metas, distances):
        chunks.append(
            {
                "text": doc,
                "source": meta.get("source", "unknown"),
                "distance": round(dist, 4),
                **{k: v for k, v in meta.items() if k != "source"},
            }
        )
    return chunks
