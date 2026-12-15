
from pathlib import Path
from typing import List, Dict

import chromadb

from app.services.rag.embeddings import (
    generate_embeddings,
    generate_single_embedding,
)


BACKEND_DIR = Path(__file__).resolve().parents[3]
CHROMA_DIR = BACKEND_DIR / "data" / "chroma"

CHROMA_DIR.mkdir(parents=True, exist_ok=True)

client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

collection = client.get_or_create_collection(
    name="mindkoto_documents",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(
    source_id: str,
    chunks: List[Dict]
) -> int:

    if not chunks:
        return 0

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    ids = [
        f"{source_id}_{chunk['chunk_id']}"
        for chunk in chunks
    ]

    metadatas = [
        {
            "source_id": source_id,
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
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


def search_chunks(
    query: str,
    source_id: str,
    top_k: int = 5
) -> List[Dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    query_embedding = generate_single_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"source_id": source_id},
        include=["documents", "metadatas", "distances"],
    )

    matches = []

    if not results["ids"]:
        return matches

    for i, chunk_id in enumerate(results["ids"][0]):
        matches.append({
            "chunk_id": chunk_id,
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })

    return matches
