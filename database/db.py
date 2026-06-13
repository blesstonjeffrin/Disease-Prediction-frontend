import sqlite3
import os
from contextlib import contextmanager

DATABASE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'health_assistant.db')


@contextmanager
def get_db():
    """Context manager that yields a SQLite connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize all database tables."""
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS Users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT,
                full_name TEXT,
                age INTEGER,
                gender TEXT,
                language TEXT DEFAULT 'en',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ChatHistory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                message TEXT NOT NULL,
                sender TEXT NOT NULL CHECK(sender IN ('user', 'bot')),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS Symptoms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                symptom_list TEXT NOT NULL,
                raw_input TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS Predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                disease TEXT NOT NULL,
                confidence REAL NOT NULL,
                risk_level TEXT NOT NULL,
                symptoms_used TEXT NOT NULL,
                precautions TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS Reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                filepath TEXT NOT NULL,
                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
            );
        """)
    print("[DB] Database initialized successfully.")


# ─── User helpers ────────────────────────────────────────────────────────────

def create_user(username, email, password_hash, full_name='', age=None, gender=''):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO Users (username, email, password_hash, full_name, age, gender) VALUES (?,?,?,?,?,?)",
            (username, email, password_hash, full_name, age, gender)
        )


def get_or_create_local_user(username, full_name='', age=None, gender=''):
    """
    Get or create a local shadow user for API-authenticated users.
    Used when the external API authenticates a user but we need a local
    record for chat history, predictions, and reports.
    Returns the local user dict.
    """
    with get_db() as conn:
        row = conn.execute("SELECT * FROM Users WHERE username=?", (username,)).fetchone()
        if row:
            conn.execute(
                "UPDATE Users SET full_name=?, age=?, gender=? WHERE username=?",
                (full_name, age, gender, username)
            )
            row = conn.execute("SELECT * FROM Users WHERE username=?", (username,)).fetchone()
            return dict(row)
        # Create minimal local record — no password_hash needed (auth is external)
        conn.execute(
            "INSERT INTO Users (username, full_name, age, gender) VALUES (?,?,?,?)",
            (username, full_name or username, age, gender)
        )
        row = conn.execute("SELECT * FROM Users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_username(username):
    with get_db() as conn:
        return conn.execute("SELECT * FROM Users WHERE username=?", (username,)).fetchone()


def get_user_by_id(user_id):
    with get_db() as conn:
        return conn.execute("SELECT * FROM Users WHERE id=?", (user_id,)).fetchone()


def get_user_by_email(email):
    with get_db() as conn:
        return conn.execute("SELECT * FROM Users WHERE email=?", (email,)).fetchone()


def update_user_language(user_id, language):
    with get_db() as conn:
        conn.execute("UPDATE Users SET language=? WHERE id=?", (language, user_id))


# ─── Chat history helpers ────────────────────────────────────────────────────

def save_chat_message(user_id, session_id, message, sender):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO ChatHistory (user_id, session_id, message, sender) VALUES (?,?,?,?)",
            (user_id, session_id, message, sender)
        )


def get_chat_history(user_id, session_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT message, sender, timestamp FROM ChatHistory WHERE user_id=? AND session_id=? ORDER BY timestamp ASC",
            (user_id, session_id)
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_sessions(user_id):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT DISTINCT ch.session_id, MIN(ch.timestamp) as started,
               p.disease, p.risk_level
               FROM ChatHistory ch
               LEFT JOIN Predictions p ON p.session_id = ch.session_id AND p.user_id = ch.user_id
               WHERE ch.user_id=?
               GROUP BY ch.session_id
               ORDER BY started DESC LIMIT 10""",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


# ─── Symptom helpers ─────────────────────────────────────────────────────────

def save_symptoms(user_id, session_id, symptom_list, raw_input=''):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO Symptoms (user_id, session_id, symptom_list, raw_input) VALUES (?,?,?,?)",
            (user_id, session_id, ','.join(symptom_list), raw_input)
        )


def get_symptoms(user_id, session_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT symptom_list FROM Symptoms WHERE user_id=? AND session_id=? ORDER BY timestamp DESC LIMIT 1",
            (user_id, session_id)
        ).fetchone()
        if rows:
            return [s.strip() for s in rows['symptom_list'].split(',') if s.strip()]
        return []


# ─── Prediction helpers ──────────────────────────────────────────────────────

def save_prediction(user_id, session_id, disease, confidence, risk_level, symptoms_used, precautions):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO Predictions
               (user_id, session_id, disease, confidence, risk_level, symptoms_used, precautions)
               VALUES (?,?,?,?,?,?,?)""",
            (user_id, session_id, disease, confidence, risk_level,
             ','.join(symptoms_used), ','.join(precautions))
        )


def get_prediction(user_id, session_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM Predictions WHERE user_id=? AND session_id=? ORDER BY timestamp DESC LIMIT 1",
            (user_id, session_id)
        ).fetchone()
        return dict(row) if row else None


def get_prediction_history(user_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT disease, confidence, risk_level, timestamp FROM Predictions WHERE user_id=? ORDER BY timestamp DESC LIMIT 20",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


# ─── Report helpers ───────────────────────────────────────────────────────────

def save_report(user_id, session_id, filename, filepath):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO Reports (user_id, session_id, filename, filepath) VALUES (?,?,?,?)",
            (user_id, session_id, filename, filepath)
        )


def get_reports(user_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT filename, filepath, generated_at FROM Reports WHERE user_id=? ORDER BY generated_at DESC",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]
