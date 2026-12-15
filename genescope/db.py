"""Connect to PostgreSQL using runtime environment variables."""

import os

import pandas as pd
import psycopg


def connect():
    """Open a database connection without embedding credentials."""
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ.get("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def load():
    """Retrieve normalized variant records and snapshot metadata."""
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT * FROM variants")
        frame = pd.DataFrame(
            cursor.fetchall(), columns=[c.name for c in cursor.description]
        )
        cursor.execute("SELECT source, retrieved_at, sha256, genes FROM snapshot")
        metadata = cursor.fetchone()
    return frame, metadata
