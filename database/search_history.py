
from database.db import get_connection


def create_history_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def save_search(query):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "INSERT INTO search_history (query) VALUES (?)",
        (query,)
    )

    connection.commit()
    connection.close()


def get_search_history(limit=10):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT query, searched_at
        FROM search_history
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    history = cursor.fetchall()

    connection.close()

    return history


def clear_search_history():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM search_history")

    connection.commit()
    connection.close()
