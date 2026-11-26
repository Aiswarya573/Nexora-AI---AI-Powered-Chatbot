
import sqlite3
from datetime import datetime


DATABASE = "nexora.db"


def get_connection():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    return connection


def create_tables():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (chat_id) REFERENCES chats(id)
        )
    """)

    # One PDF document per conversation
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL UNIQUE,
            filename TEXT NOT NULL,
            pages_json TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (chat_id) REFERENCES chats(id)
        )
    """)

    connection.commit()
    connection.close()


def create_chat(title="New Chat"):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO chats (title, created_at)
        VALUES (?, ?)
    """, (
        title,
        datetime.now().isoformat(timespec="seconds")
    ))

    chat_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return chat_id


def save_message(chat_id, role, content):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO messages
        (chat_id, role, content, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        chat_id,
        role,
        content,
        datetime.now().isoformat(timespec="seconds")
    ))

    connection.commit()
    connection.close()


def get_messages(chat_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT role, content, created_at
        FROM messages
        WHERE chat_id = ?
        ORDER BY id ASC
    """, (chat_id,))

    messages = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return messages


def get_all_chats():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, title, created_at
        FROM chats
        ORDER BY id DESC
    """)

    chats = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return chats


def update_chat_title(chat_id, title):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE chats
        SET title = ?
        WHERE id = ?
    """, (title, chat_id))

    connection.commit()
    connection.close()


def delete_chat(chat_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM messages
        WHERE chat_id = ?
    """, (chat_id,))

    cursor.execute("""
        DELETE FROM documents
        WHERE chat_id = ?
    """, (chat_id,))

    cursor.execute("""
        DELETE FROM chats
        WHERE id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()


# Save uploaded PDF text and page information
def save_document(chat_id, filename, pages):

    import json

    connection = get_connection()

    cursor = connection.cursor()

    pages_json = json.dumps(pages, ensure_ascii=False)

    cursor.execute("""
        INSERT INTO documents
        (chat_id, filename, pages_json, uploaded_at)

        VALUES (?, ?, ?, ?)

        ON CONFLICT(chat_id) DO UPDATE SET
            filename = excluded.filename,
            pages_json = excluded.pages_json,
            uploaded_at = excluded.uploaded_at
    """, (
        chat_id,
        filename,
        pages_json,
        datetime.now().isoformat(timespec="seconds")
    ))

    connection.commit()
    connection.close()


# Retrieve an uploaded PDF
def get_document(chat_id):

    import json

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT filename, pages_json, uploaded_at
        FROM documents
        WHERE chat_id = ?
    """, (chat_id,))

    row = cursor.fetchone()

    connection.close()

    if row is None:
        return None

    return {
        "filename": row["filename"],
        "pages": json.loads(row["pages_json"]),
        "uploaded_at": row["uploaded_at"]
    }


# Remove the PDF from a conversation
def delete_document(chat_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM documents
        WHERE chat_id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()
