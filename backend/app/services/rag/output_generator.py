
import json
import re
from typing import Dict, List, Any

from json_repair import repair_json

from app.services.rag.vector_store import search_chunks
from app.services.grok_service import generate_response


RETRIEVAL_QUERIES = [
    "Main concepts, topics, definitions and terminology",
    "Methods, algorithms, processes and techniques",
    "Examples, applications and practical use cases",
    "Important facts, findings, results and conclusions",
    "Comparisons, advantages, disadvantages and limitations",
]

REQUIRED_FIELDS = [
    "explained_notes",
    "flowcharts_and_diagrams",
    "flashcards",
    "quick_revision_sheet",
    "important_topics_and_quick_test",
]


def retrieve_source_context(
    source_id: str,
    top_k: int = 5
) -> List[Dict[str, Any]]:

    unique_chunks = {}

    for query in RETRIEVAL_QUERIES:
        results = search_chunks(
            query=query,
            source_id=source_id,
            top_k=top_k
        )

        for result in results:
            unique_chunks[result["chunk_id"]] = result

    chunks = list(unique_chunks.values())

    chunks.sort(
        key=lambda item: (
            item["metadata"].get("start_time", item["metadata"].get("page_number", 0)),
            item["metadata"].get("chunk_index", 0)
        )
    )

    return chunks


def build_source_context(chunks: List[Dict[str, Any]]) -> str:

    context_parts = []

    for chunk in chunks:
        metadata = chunk["metadata"]
        if "start_time" in metadata:
            start = max(0, int(float(metadata["start_time"])))
            end = max(start, int(float(metadata.get("end_time", start))))
            source = f"[Video timestamp {start // 60:02d}:{start % 60:02d}–{end // 60:02d}:{end % 60:02d}]"
        elif metadata.get("source_type") == "youtube_transcript":
            source = "[User-provided YouTube transcript]"
        else:
            page = metadata.get("page_number", "Unknown")
            source = f"[Source page {page}]"
        content = chunk.get("text", "").strip()

        if content:
            context_parts.append(
                f"{source}\n{content}"
            )

    return "\n\n".join(context_parts)


RESOURCE_INSTRUCTIONS = {
    "explained_notes": """
Generate detailed, student-friendly explained notes.

Return this JSON structure:
{
  "title": "string",
  "introduction": "string",
  "sections": [
    {
      "heading": "string",
      "explanation": "string",
      "key_points": ["string"],
      "source_pages": [1]
    }
  ],
  "conclusion": "string"
}

Include the major concepts and explain them clearly.
""",

    "flowcharts_and_diagrams": """
Generate a useful flowchart or concept relationship diagram.

Return this JSON structure:
{
  "title": "string",
  "description": "string",
  "mermaid_code": "string"
}

The Mermaid code must represent concepts or processes
actually discussed in the source.
Keep Mermaid syntax valid. Translate diagram labels where practical.
""",

    "flashcards": """
Generate at least 6 meaningful study flashcards.

Return this JSON structure:
{
  "flashcards": [
    {
      "question": "string",
      "answer": "string",
      "source_pages": [1]
    }
  ]
}

Include at least 6 different questions.
""",

    "quick_revision_sheet": """
Create a concise but useful revision sheet.

Return this JSON structure:
{
  "summary": "string",
  "definitions": [
    {
      "term": "string",
      "meaning": "string"
    }
  ],
  "important_facts": ["string"],
  "formulas": ["string"],
  "exam_tips": ["string"]
}

Do not invent formulas. Use empty lists where appropriate.
""",

    "important_topics_and_quick_test": """
Identify the important topics and create at least 5 MCQs.

Return this JSON structure:
{
  "important_topics": [
    {
      "topic": "string",
      "importance": "string",
      "reason": "string"
    }
  ],
  "questions": [
    {
      "question": "string",
      "options": ["option 1", "option 2", "option 3", "option 4"],
      "correct_answer": "option 1",
      "explanation": "string",
      "source_pages": [1]
    }
  ]
}

Every question must have exactly 4 options.
The correct_answer must exactly match one option.
Include at least 5 questions.
"""
}


def build_resource_prompt(
    resource_name: str,
    context: str,
    language: str = "English",
    retry: bool = False
) -> str:

    retry_instruction = ""

    if retry:
        retry_instruction = """
IMPORTANT: Your previous response was incomplete or invalid.
Generate a complete, concise response.
Do not exceed the requested structure.
Return valid JSON only.
Follow the selected output language.
"""

    language_instruction = f"""
OUTPUT LANGUAGE:
Generate all student-facing content in: {language}.

Language rules:
- English: Use clear, simple, student-friendly English.
- Hinglish: Use natural Hindi-English conversational language.
  Primarily use Hindi expressed in Roman script.
  Keep commonly used technical terms in English.
- Hindi: Use natural, simple Hindi in Devanagari script.
- Any other language: Generate naturally in the requested language.

IMPORTANT PRESERVATION RULES:
- Preserve technical terms, algorithm names, programming
  keywords, formulas and standard abbreviations in English
  wherever translating them could reduce accuracy.
- Keep all JSON keys and field names exactly as specified.
- Translate the values inside JSON fields into the selected language.
- Keep source page numbers unchanged.
- Preserve video timestamps when citing transcript material.
- Keep Mermaid syntax, reserved keywords and diagram structure valid.
- Translate diagram labels and descriptions where practical.
- Do not change the factual meaning of the source.
"""

    return f"""
You are MindKoto, an accurate learning assistant.

Generate ONLY the following study resource:
{resource_name}

{language_instruction}

SOURCE RULES:
- Use only the supplied source material for factual claims.
- Never invent facts, examples, formulas or definitions.
- Explain concepts in simple student-friendly language.
- Preserve important technical terminology.
- Include source page numbers where available.
- For video sources, do not invent page numbers: use an empty source_pages list. Cite a timestamp in the relevant text only when one is present in the source material.
- Return one valid JSON object only.
- Do not use Markdown fences.
- Do not add introductory or concluding text outside JSON.

{retry_instruction}

RESOURCE REQUIREMENTS:
{RESOURCE_INSTRUCTIONS[resource_name]}

SOURCE MATERIAL:
{context}
"""


def extract_json(response_text: str) -> Dict[str, Any]:

    if not response_text or not response_text.strip():
        raise ValueError("Groq returned an empty response.")

    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)

    except json.JSONDecodeError:
        repaired = repair_json(cleaned)
        parsed = json.loads(repaired)

    if not isinstance(parsed, dict):
        raise ValueError("Generated resource must be a JSON object.")

    return parsed


def validate_resource(name: str, data: Dict[str, Any]) -> None:

    if name == "explained_notes":

        if not isinstance(data.get("sections"), list):
            raise ValueError("Notes sections must be a list.")

        if not data["sections"]:
            raise ValueError("No explained-note sections generated.")

    elif name == "flowcharts_and_diagrams":

        if not isinstance(data.get("mermaid_code"), str):
            raise ValueError("Mermaid code is missing.")

    elif name == "flashcards":

        cards = data.get("flashcards")

        if not isinstance(cards, list) or len(cards) < 6:
            raise ValueError("At least 6 flashcards are required.")

        for card in cards:
            if not card.get("question") or not card.get("answer"):
                raise ValueError(
                    "A flashcard is missing its question or answer."
                )

    elif name == "quick_revision_sheet":

        for field in [
            "definitions",
            "important_facts",
            "formulas",
            "exam_tips"
        ]:
            if not isinstance(data.get(field), list):
                raise ValueError(
                    f"Revision sheet field '{field}' must be a list."
                )

    elif name == "important_topics_and_quick_test":

        if not isinstance(data.get("important_topics"), list):
            raise ValueError("Important topics must be a list.")

        questions = data.get("questions")

        if not isinstance(questions, list) or len(questions) < 5:
            raise ValueError("At least 5 quiz questions are required.")

        for index, question in enumerate(questions):

            options = question.get("options")

            if not isinstance(options, list) or len(options) != 4:
                raise ValueError(
                    f"Question {index + 1} must have exactly 4 options."
                )

            if question.get("correct_answer") not in options:
                raise ValueError(
                    f"Question {index + 1} has an invalid correct answer."
                )


def generate_one_resource(
    name: str,
    context: str,
    language: str = "English"
) -> Dict[str, Any]:

    last_error = None

    for attempt in range(2):

        try:
            prompt = build_resource_prompt(
                name,
                context,
                language=language,
                retry=(attempt == 1)
            )

            print(
                f"Generating {name} in {language}: "
                f"attempt {attempt + 1}/2"
            )

            response_text = generate_response(
                prompt,
                max_tokens=8192
            )

            parsed = extract_json(response_text)

            resource = parsed

            validate_resource(name, resource)

            print(f"Successfully generated: {name}")

            return resource

        except Exception as error:

            last_error = error

            print(f"Generation failed for {name}: {error}")

    raise ValueError(
        f"Could not generate {name} after 2 attempts: {last_error}"
    )


def generate_study_outputs(
    source_id: str,
    language: str = "English"
) -> Dict[str, Any]:

    language = language.strip() or "English"

    print(f"Retrieving source material... Output language: {language}")

    chunks = retrieve_source_context(source_id)

    if not chunks:
        raise ValueError("No indexed content found for this source. Process the source again.")

    context = build_source_context(chunks)

    if not context.strip():
        raise ValueError("No usable text was retrieved from this source.")

    # Keep the context manageable for each separate generation call.
    context = context[:18000]

    outputs = {}

    for resource_name in REQUIRED_FIELDS:

        print(f"\n========== {resource_name} ==========")

        generated = generate_one_resource(
            resource_name,
            context,
            language=language
        )

        if resource_name == "flashcards":
            outputs[resource_name] = generated["flashcards"]
        else:
            outputs[resource_name] = generated

    return {
        "success": True,
        "source_id": source_id,
        "status": "generated",
        "language": language,
        "retrieved_chunks": len(chunks),
        "outputs": outputs,
        "message": "All five study outputs generated successfully."
    }
