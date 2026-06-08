def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks with sentence-boundary awareness."""
    if not text or not text.strip():
        return []

    sentence_endings = (". ", ".\n", "! ", "!\n", "? ", "?\n")
    chunks: list[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        if end < text_len:
            best_boundary = -1
            search_start = max(start + 1, end - 50)

            # Walk backwards from end to find a sentence boundary
            for i in range(end, search_start - 1, -1):
                for sep in sentence_endings:
                    if text[i : i + len(sep)] == sep:
                        best_boundary = i + len(sep)
                        break
                if best_boundary != -1:
                    break

            # Fallback: last whitespace before end
            if best_boundary == -1:
                for i in range(end, start, -1):
                    if text[i - 1].isspace():
                        best_boundary = i
                        break

            if best_boundary != -1 and best_boundary > start:
                end = best_boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        start = max(start + 1, end - overlap)

    return chunks
