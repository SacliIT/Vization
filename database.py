import sqlite3
from werkzeug.security import generate_password_hash
import json

DATABASE = "database.db"

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def create_users_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def save_summary(user_id, video, transcript, summary):
    summary_json = json.dumps(summary)

    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO summaries
                (user_id, video_id, video_url, video_title, thumbnail_url, transcript, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                video["video_id"],
                video["url"],
                video["title"],
                video["thumbnail"],
                transcript,
                summary_json,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def get_user_summaries(user_id, limit=None):
    query = """
        SELECT id, video_id, video_title, thumbnail_url, video_url, created_at
        FROM summaries
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
    """
    params = [user_id]

    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    conn = get_db_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows

def count_user_summaries(user_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT COUNT(*) AS total FROM summaries WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return row["total"]

def count_user_summaries_since(user_id, since):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT COUNT(*) AS total FROM summaries WHERE user_id = ? AND created_at >= ?",
        (user_id, since),
    ).fetchone()
    conn.close()
    return row["total"]

def get_summary_by_id(summary_id, user_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM summaries WHERE id = ? AND user_id = ?",
        (summary_id, user_id),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    record = dict(row)
    record["summary"] = json.loads(row["summary"])
    return record

def delete_summary(summary_id, user_id):
    conn = get_db_connection()
    cursor = conn.execute(
        "DELETE FROM summaries WHERE id = ? AND user_id = ?",
        (summary_id, user_id),
    )
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted

def create_summaries_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            video_id TEXT NOT NULL,
            video_url TEXT NOT NULL,
            video_title TEXT,
            thumbnail_url TEXT,
            transcript TEXT,
            summary TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()

def init_db():
    create_users_table()
    create_summaries_table()
    print("Database is ready!")

def create_user(username, email, password):
    password_hash = generate_password_hash(password)

    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user_by_username(username):
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()
    return user

if __name__ == "__main__":
    init_db()
    create_user("juan", "juan@email.com", "secret123")
    create_user("maria", "maria@email.com", "secret123")
    juan = get_user_by_username("juan")
    maria = get_user_by_username("maria")

    video = {
        "video_id": "abcdefghijk",
        "url": "https://www.youtube.com/watch?v=abcdefghijk",
        "title": "Delete test video",
        "thumbnail": "https://img.youtube.com/vi/x/hqdefault.jpg",
    }
    summary = {"short_summary": "t", "key_points": [], "technical_terms": [], "main_lessons": []}

    new_id = save_summary(juan["id"], video, "text", summary)
    print("Saved id:", new_id)

    print("Maria tries to delete:", delete_summary(new_id, maria["id"]))
    print("Juan deletes:", delete_summary(new_id, juan["id"]))
    print("Juan deletes again:", delete_summary(new_id, juan["id"]))