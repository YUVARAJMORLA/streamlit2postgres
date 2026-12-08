from psycopg2.extras import RealDictCursor

from database.connection import db_connection

SCHEMA_QUERY = """
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
"""


def fetch_public_schema(config: dict) -> list[dict]:
    """Dynamically retrieve table, column, and data type metadata from public schema."""
    with db_connection(config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(SCHEMA_QUERY)
            return [dict(row) for row in cur.fetchall()]


def format_schema_context(schema_rows: list[dict]) -> str:
    """Format retrieved schema rows into a readable prompt context grouped by table."""
    if not schema_rows:
        return "No tables found in the 'public' schema."

    tables: dict[str, list[str]] = {}
    for row in schema_rows:
        table_name = row["table_name"]
        col_desc = f"- {row['column_name']} ({row['data_type']})"
        tables.setdefault(table_name, []).append(col_desc)

    sections = []
    for table_name, columns in tables.items():
        sections.append(f"Table: {table_name}\n" + "\n".join(columns))
    return "\n\n".join(sections)
