import sqlite3
from pathlib import Path
from datetime import datetime

# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATABASE_PATH = DATA_DIR / "research.db"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ============================================================
# DATABASE CONNECTION
# ============================================================


def get_connection():
    """
    Create a SQLite database connection.
    """

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    connection.row_factory = sqlite3.Row

    return connection

# ============================================================
# INITIALIZE DATABASE
# ============================================================


def initialize_database():
    """
    Create the papers table if it does not already exist.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS papers (

                id TEXT PRIMARY KEY,

                filename TEXT NOT NULL,

                stored_filename TEXT NOT NULL,

                title TEXT NOT NULL,

                pages INTEGER DEFAULT 0,

                characters INTEGER DEFAULT 0,

                text TEXT DEFAULT '',

                created_at TEXT NOT NULL

            )
            """
        )

        connection.commit()

    finally:

        connection.close()

# ============================================================
# INSERT PAPER
# ============================================================


def insert_paper(
    paper_id,
    filename,
    stored_filename,
    title,
    pages,
    characters,
    text
):
    """
    Insert a research paper into SQLite.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        created_at = datetime.now().isoformat(
            timespec="seconds"
        )

        cursor.execute(
            """
            INSERT INTO papers (
                id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                text,
                created_at
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,

            (
                paper_id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                text,
                created_at
            )
        )

        connection.commit()

    finally:

        connection.close()

# ============================================================
# GET ALL PAPERS
# ============================================================


def get_all_papers():
    """
    Return all research papers.

    Full extracted text is intentionally excluded from the
    normal library response to keep API responses smaller.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                created_at
            FROM papers
            ORDER BY created_at DESC
            """
        )

        rows = cursor.fetchall()

        return [
            dict(row)
            for row in rows
        ]

    finally:

        connection.close()

# ============================================================
# GET SINGLE PAPER
# ============================================================


def get_paper(
    paper_id
):
    """
    Return metadata for one research paper.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                created_at
            FROM papers
            WHERE id = ?
            """,

            (
                paper_id,
            )
        )

        row = cursor.fetchone()

        if not row:

            return None

        return dict(
            row
        )

    finally:

        connection.close()

# ============================================================
# GET PAPER TEXT
# ============================================================


def get_paper_text(
    paper_id
):
    """
    Return paper metadata together with extracted text.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                text,
                created_at
            FROM papers
            WHERE id = ?
            """,

            (
                paper_id,
            )
        )

        row = cursor.fetchone()

        if not row:

            return None

        return dict(
            row
        )

    finally:

        connection.close()

# ============================================================
# DELETE PAPER
# ============================================================


def delete_paper(
    paper_id
):
    """
    Delete a paper from SQLite.

    Returns:
        Deleted paper metadata, or None if it didn't exist.
    """

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # ----------------------------------------------------
        # Retrieve before deleting
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT
                id,
                filename,
                stored_filename,
                title,
                pages,
                characters,
                created_at
            FROM papers
            WHERE id = ?
            """,

            (
                paper_id,
            )
        )

        row = cursor.fetchone()

        if not row:

            return None

        paper = dict(
            row
        )

        # ----------------------------------------------------
        # Delete
        # ----------------------------------------------------

        cursor.execute(
            """
            DELETE FROM papers
            WHERE id = ?
            """,

            (
                paper_id,
            )
        )

        connection.commit()

        return paper

    finally:

        connection.close()

# ============================================================
# PAPER COUNT
# ============================================================


def get_paper_count():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM papers
            """
        )

        result = cursor.fetchone()

        return int(
            result[0]
        )

    finally:

        connection.close()

# ============================================================
# TOTAL CHARACTERS
# ============================================================


def get_total_characters():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COALESCE(
                SUM(characters),
                0
            )
            FROM papers
            """
        )

        result = cursor.fetchone()

        return int(
            result[0]
        )

    finally:

        connection.close()

# ============================================================
# DATABASE HEALTH
# ============================================================


def database_health():

    try:

        connection = get_connection()

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT 1
            """
        )

        cursor.fetchone()

        connection.close()

        return True

    except Exception:

        return False
