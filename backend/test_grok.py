from app.services.grok_service import generate_response


if __name__ == "__main__":
    result = generate_response(
        "Explain Database Normalization in simple Hinglish. "
        "Keep technical terms in English."
    )

    print("\n--- GROQ RESPONSE ---\n")
    print(result)