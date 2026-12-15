
from app.services.rag.vector_store import search_chunks

SOURCE_ID = "a024575c-330b-403f-b8ef-1b48002229da"

queries = [
    "What machine learning algorithms are discussed in this research paper?",
    "Explain the different types of machine learning.",
    "What are the applications of machine learning?"
]

print("\n========== MINDKOTO RETRIEVAL TEST ==========")

for query in queries:
    print(f"\nQUERY: {query}")
    print("-" * 70)

    results = search_chunks(
        query=query,
        source_id=SOURCE_ID,
        top_k=3
    )

    if not results:
        print("No relevant chunks found.")
        continue

    for index, result in enumerate(results, start=1):
        print(f"\nRESULT {index}")
        print("Page:", result["metadata"]["page_number"])
        print("Distance:", round(result["distance"], 4))
        print("Content:", result["text"])

print("\n========== RETRIEVAL TEST COMPLETE ==========")
