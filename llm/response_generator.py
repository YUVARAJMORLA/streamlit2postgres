import json

from google import genai

from llm.gemini_client import get_gemini_client, get_gemini_model


def generate_natural_language_response(
    question: str,
    sql: str,
    results: list[dict],
    client: genai.Client | None = None,
    model: str | None = None,
) -> str:
    """Convert PostgreSQL query results into a concise natural-language answer."""
    active_client = client or get_gemini_client()
    active_model = model or get_gemini_model()

    serialized_results = json.dumps(results, indent=2, default=str)

    prompt = f"""You are a helpful data assistant explaining PostgreSQL query results to a user.

Original User Question:
{question.strip()}

Executed SQL Query:
{sql.strip()}

Actual PostgreSQL Query Results ({len(results)} row(s)):
{serialized_results}

Instructions:
1. Answer the user's question in clear, concise natural language.
2. Base your answer strictly on the actual PostgreSQL results shown above.
3. Do NOT invent, assume, or extrapolate any user records or values not present in the results.
4. If the query returned 0 rows, clearly state that no matching records were found.
5. For aggregate queries (such as COUNT, SUM, AVG, or GROUP BY), state the exact returned values clearly.
"""

    response = active_client.models.generate_content(
        model=active_model,
        contents=prompt,
    )

    answer = (response.text or "").strip()
    if not answer:
        raise RuntimeError("Gemini returned an empty natural-language response.")
    return answer
