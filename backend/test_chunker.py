
from app.services.ingestion.chunker import chunk_pages

sample_pages = [
    {
        "page_number": 1,
        "text": """
        Machine learning is a branch of artificial intelligence.
        Supervised learning uses labelled training data.
        Unsupervised learning discovers patterns in data.
        Reinforcement learning uses rewards and feedback.
        """ * 30
    },
    {
        "page_number": 2,
        "text": "Decision trees are used for classification and regression."
    }
]

chunks = chunk_pages(sample_pages)

print("\n========== CHUNKING TEST ==========")
print("Total chunks:", len(chunks))

for chunk in chunks:
    print("\nChunk ID:", chunk["chunk_id"])
    print("Page:", chunk["page_number"])
    print("Content:", chunk["text"][:150])

print("\n========== TEST COMPLETE ==========")
