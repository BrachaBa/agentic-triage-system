"""
Standalone script: load all markdown docs from data/ and ingest into ChromaDB.

Usage:
    python -m rag.ingest
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types


def _load_documents(data_dir: str) -> list[dict]:
    docs = []
    for path in sorted(Path(data_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append({"source": path.name, "text": text})
    return docs


def main():
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    data_dir = os.environ.get("RAG_DATA_DIR", "data")
    chroma_dir = os.environ.get("RAG_CHROMA_DIR", "data/chroma_db")
    collection_name = os.environ.get("RAG_COLLECTION_NAME", "org_knowledge")

    docs = _load_documents(data_dir)
    if not docs:
        print(f"No markdown files found in {data_dir}/", file=sys.stderr)
        sys.exit(1)

    print(f"Ingesting {len(docs)} documents from {data_dir}/ …")

    from rag.store import ingest_data

    rag = ingest_data(
        docs,
        client,
        collection_name=collection_name,
        persist_dir=chroma_dir,
    )
    print(f"Done. Collection '{collection_name}' has {rag.collection.count()} chunks.")


if __name__ == "__main__":
    main()
