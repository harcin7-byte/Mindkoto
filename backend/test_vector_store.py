
from app.services.rag.vector_store import (
    store_chunks,
    search_chunks,
)

source_id = "mindkoto_test_001"

chunks = [
    {
        "chunk_id": 1,
        "page_number": 1,
        "chunk_index": 0,
        "text": "Supervised learning uses labelled training data to train machine learning models."
    },
    {
        "chunk_id": 2,
        "page_number": 2,
        "chunk_index": 0,
        "text": "Reinforcement learning trains an agent through rewards and penalties."
    },
    {
        "chunk_id": 3,
        "page_number": 3,
        "chunk_index": 0,
        "text": "Decision trees are used for classification and regression tasks."
    },
]

stored = store_chunks(source_id, chunks)

print("Stored chunks:", stored)

results = search_chunks(
    query="How does supervised learning work?",
    source_id=source_id,
    top_k=2,
)

print("\nRetrieved results:")

for result in results:
    print("\nText:", result["text"])
    print("Metadata:", result["metadata"])
    print("Distance:", result["distance"])
