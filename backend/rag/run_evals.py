"""
Standalone eval runner.

Usage:
    python -m rag.run_evals
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from google import genai


def _load_documents(data_dir: str) -> list[dict]:
    docs = []
    for path in sorted(Path(data_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append({"source": path.name, "text": text})
    return docs


async def _main():
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    data_dir = os.environ.get("RAG_DATA_DIR", "data")
    chroma_dir = os.environ.get("RAG_CHROMA_DIR", "data/chroma_db")
    collection_name = os.environ.get("RAG_COLLECTION_NAME", "org_knowledge")
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

    from rag.store import ingest_data
    from rag.evals import run_evals

    docs = _load_documents(data_dir)
    rag = ingest_data(docs, client, collection_name=collection_name, persist_dir=chroma_dir)

    print(f"Running evals against {rag.collection.count()} chunks …\n")
    summary = await run_evals(client, rag, model=model)

    print(f"Average score: {summary['average_score']} / 5")
    print(f"Questions evaluated: {summary['total_questions']}\n")
    for r in summary["results"]:
        print(f"Q: {r['question']}")
        print(f"   Score: {r['score']}/5 — {r['reason']}")
        print(f"   Answer: {r['answer'][:120]}…\n")


def main():
    asyncio.run(_main())


if __name__ == "__main__":
    main()
