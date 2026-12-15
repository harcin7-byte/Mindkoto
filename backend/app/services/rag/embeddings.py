
from sentence_transformers import SentenceTransformer
from typing import List

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Load model once and reuse it
_model = None


def get_embedding_model():
    global _model

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def generate_embeddings(texts: List[str]) -> List[List[float]]:

    if not texts:
        return []

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()


def generate_single_embedding(text: str) -> List[float]:

    if not text.strip():
        raise ValueError("Text cannot be empty.")

    embeddings = generate_embeddings([text])

    return embeddings[0]
