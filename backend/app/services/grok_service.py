
from openai import OpenAI, APIStatusError
from app.core.config import settings

client = OpenAI(
    api_key=settings.GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)


def generate_response(prompt: str, max_tokens: int = 8192) -> str:
    try:
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are MindKoto, an accurate study assistant. "
                        "When JSON is requested, return exactly one valid "
                        "JSON object. Do not use Markdown fences or add "
                        "text outside the JSON."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_completion_tokens=max_tokens,
            temperature=0.2
        )

        choice = response.choices[0]
        content = choice.message.content or ""

        print("Groq finish reason:", choice.finish_reason)
        print("Groq output characters:", len(content))

        if choice.finish_reason == "length":
            raise ValueError(
                "Groq reached its output-token limit. "
                "The response was incomplete."
            )

        if not content.strip():
            raise ValueError("Groq returned an empty response.")

        return content

    except APIStatusError as error:
        print("Groq API status:", error.status_code)
        print("Groq API response:", error.response.text)
        raise
