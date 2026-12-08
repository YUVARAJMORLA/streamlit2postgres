from contextlib import contextmanager
import os

from dotenv import load_dotenv
import psycopg2

load_dotenv()


def get_db_config() -> dict:
    """Read PostgreSQL connection settings from environment variables."""
    return {
        "host": os.getenv("PGHOST", "localhost"),
        "port": os.getenv("PGPORT", "5432"),
        "dbname": os.getenv("PGDATABASE", "postgres"),
        "user": os.getenv("PGUSER", "postgres"),
        "password": os.getenv("PGPASSWORD", ""),
    }


@contextmanager
def db_connection(config: dict):
    """Yield a PostgreSQL connection and close it when done."""
    conn = psycopg2.connect(**config)
    try:
        yield conn
    finally:
        conn.close()
