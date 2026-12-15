
from app.services.rag.embeddings import generate_embeddings

texts = [
    "What is supervised learning?",
    "Supervised learning uses labelled training data.",
    "What is reinforcement learning?",
    "A decision tree is used for classification."
]

embeddings = generate_embeddings(texts)

print("\n========== EMBEDDING TEST ==========")

print("Total embeddings:", len(embeddings))

for i, embedding in enumerate(embeddings):

    print(f"\nText {i + 1}: {texts[i]}")
    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])

print("\n========== TEST COMPLETE ==========")

