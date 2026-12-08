import re

from google import genai

from llm.gemini_client import get_gemini_client, get_gemini_model


def _clean_sql_output(raw_text: str) -> str:
    """Strip accidental Markdown code fences and surrounding whitespace from SQL."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def generate_sql(
    question: str,
    schema_context: str,
    client: genai.Client | None = None,
    model: str | None = None,
) -> str:
    """Convert a natural-language question into a PostgreSQL SQL query using Gemini."""
    if not question.strip():
        raise ValueError("Question cannot be empty.")

    active_client = client or get_gemini_client()
    active_model = model or get_gemini_model()

    prompt = f"""You are an expert PostgreSQL SQL generator.
Convert the user's natural-language question into a single valid PostgreSQL SQL query using ONLY the database schema provided below.

PostgreSQL Schema (public):
{schema_context}

Instructions:
1. Use valid PostgreSQL syntax and functions (e.g., CURRENT_DATE, INTERVAL, ILIKE, DATE_TRUNC, COUNT, GROUP BY, ORDER BY).
2. Use only the tables and columns present in the schema above.
3. Return ONLY the raw SQL query without Markdown code fences (no ```sql or ```), comments, or explanations.
4. End the SQL query with a semicolon.

User Question:
{question.strip()}
"""

    response = active_client.models.generate_content(
        model=active_model,
        contents=prompt,
    )

    raw_sql = (response.text or "").strip()
    sql = _clean_sql_output(raw_sql)
    if not sql:
        raise RuntimeError("Gemini returned an empty SQL query.")
    return sql
