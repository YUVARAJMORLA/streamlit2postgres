from psycopg2.extras import RealDictCursor

from database.connection import db_connection


def execute_sql(config: dict, sql: str) -> dict:
    """Execute a SQL query against PostgreSQL and return rows as dictionaries.

    Kept modular so SQL validation or safety checks can be plugged in before execution.
    """
    cleaned_sql = sql.strip()
    if not cleaned_sql:
        raise ValueError("SQL query cannot be empty.")

    with db_connection(config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(cleaned_sql)
            if cur.description is not None:
                rows = [dict(row) for row in cur.fetchall()]
                columns = [desc[0] for desc in cur.description]
                return {
                    "rows": rows,
                    "row_count": len(rows),
                    "columns": columns,
                }

            conn.commit()
            return {
                "rows": [],
                "row_count": cur.rowcount if cur.rowcount >= 0 else 0,
                "columns": [],
            }
