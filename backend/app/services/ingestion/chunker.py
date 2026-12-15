
from typing import List, Dict


def chunk_text(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 200
) -> List[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid overlap")

    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(start + chunk_size, text_length)

        if end < text_length:
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = max(start + 1, end - overlap)

        # Move forward to the next word boundary
        while next_start < text_length and text[next_start] != " ":
            next_start += 1

        start = next_start

    return chunks


def chunk_pages(
    pages: List[Dict],
    chunk_size: int = 1200,
    overlap: int = 200
) -> List[Dict]:

    all_chunks = []

    for page in pages:

        page_number = page["page_number"]

        page_chunks = chunk_text(
            page.get("text", ""),
            chunk_size,
            overlap
        )

        for index, content in enumerate(page_chunks):

            all_chunks.append({
                "chunk_id": len(all_chunks) + 1,
                "page_number": page_number,
                "chunk_index": index,
                "text": content
            })

    return all_chunks


def chunk_transcript(
    segments: List[Dict],
    chunk_size: int = 1200,
    overlap: int = 200,
) -> List[Dict]:
    """Chunk transcript captions while retaining their time range."""
    all_chunks = []
    buffered = []
    buffered_size = 0

    def emit(items):
        if not items:
            return
        text = " ".join(item["text"] for item in items)
        all_chunks.append({
            "chunk_id": len(all_chunks) + 1,
            "chunk_index": len(all_chunks),
            "start_time": float(items[0]["start"]),
            "end_time": float(items[-1]["start"]) + float(items[-1].get("duration", 0)),
            "text": text,
        })

    for segment in segments:
        text = " ".join(str(segment.get("text", "")).split())
        if not text:
            continue
        item = {
            "start": float(segment.get("start", 0)),
            "duration": float(segment.get("duration", 0)),
            "text": text,
        }
        if buffered and buffered_size + len(text) > chunk_size:
            emit(buffered)
            # Preserve short context overlap at the segment boundary.
            overlap_items = []
            size = 0
            for previous in reversed(buffered):
                if size + len(previous["text"]) > overlap:
                    break
                overlap_items.insert(0, previous)
                size += len(previous["text"])
            buffered = overlap_items
            buffered_size = size
        buffered.append(item)
        buffered_size += len(text)

    emit(buffered)
    return all_chunks


def chunk_transcript_text(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 200,
) -> List[Dict]:
    """Chunk transcript text supplied by the user when server fetch is blocked."""
    return [
        {
            "chunk_id": index + 1,
            "chunk_index": index,
            "text": content,
        }
        for index, content in enumerate(chunk_text(text, chunk_size, overlap))
    ]
