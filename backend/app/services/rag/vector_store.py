import json
import math
import os
from pathlib import Path
from typing import Dict, List

from app.services.rag.embeddings import (
    generate_embeddings,
    generate_single_embedding,
)

USE_BLOB_STORAGE = bool(os.getenv("BLOB_STORE_ID"))
BLOB_ACCESS = "private"

if USE_BLOB_STORAGE:
    from vercel.blob import sync as blob
else:
    import chromadb

    BACKEND_DIR = Path(__file__).resolve().parents[3]
    CHROMA_DIR = BACKEND_DIR / "data" / "chroma"
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(
        name="mindkoto_documents",
        metadata={"hnsw:space": "cosine"},
    )


def _blob_path(source_id: str) -> str:
    return f"mindkoto/sources/{source_id}.json"


def store_chunks(source_id: str, chunks: List[Dict]) -> int:
    if not chunks:
        return 0

    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    if USE_BLOB_STORAGE:
        payload = json.dumps(
            {"chunks": chunks, "embeddings": embeddings},
            ensure_ascii=False,
        ).encode("utf-8")
        blob.put_blob(
            _blob_path(source_id),
            payload,
            access=BLOB_ACCESS,
            content_type="application/json",
            allow_overwrite=True,
        )
        return len(chunks)

    ids = [f"{source_id}_{chunk['chunk_id']}" for chunk in chunks]
    metadatas = [
        {
            "source_id": source_id,
            **{
                key: value
                for key, value in chunk.items()
                if key not in {"chunk_id", "text"} and value is not None
                and isinstance(value, (str, int, float, bool))
            },
        }
        for chunk in chunks
    ]
    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    return len(ids)


def search_chunks(query: str, source_id: str, top_k: int = 5) -> List[Dict]:
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    query_embedding = generate_single_embedding(query)

    if USE_BLOB_STORAGE:
        try:
            stored = blob.get_blob(_blob_path(source_id), access=BLOB_ACCESS)
        except blob.BlobNotFoundError:
            return []

        payload = json.loads(stored.body)
        ranked = []
        for chunk, embedding in zip(payload["chunks"], payload["embeddings"]):
            similarity = sum(a * b for a, b in zip(query_embedding, embedding))
            ranked.append((similarity, chunk))

        ranked.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "chunk_id": f"{source_id}_{chunk['chunk_id']}",
                "text": chunk["text"],
                "metadata": {
                    "source_id": source_id,
                    **{
                        key: value
                        for key, value in chunk.items()
                        if key not in {"chunk_id", "text"} and value is not None
                    },
                },
                "distance": 1.0 - similarity,
            }
            for similarity, chunk in ranked[:top_k]
        ]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"source_id": source_id},
        include=["documents", "metadatas", "distances"],
    )

    if not results["ids"]:
        return []

    return [
        {
            "chunk_id": chunk_id,
            "text": results["documents"][0][index],
            "metadata": results["metadatas"][0][index],
            "distance": results["distances"][0][index],
        }
        for index, chunk_id in enumerate(results["ids"][0])
    ]
