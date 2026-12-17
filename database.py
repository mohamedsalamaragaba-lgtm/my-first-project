
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "clients.db")


def connect_db():
    return sqlite3.connect(DATABASE)


def initialize_database():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                active INTEGER DEFAULT 1
            )
        """)


def create_client(username, password):
    password_hash = generate_password_hash(password)

    try:
        with connect_db() as conn:
            conn.execute(
                "INSERT INTO clients (username, password_hash) VALUES (?, ?)",
                (username, password_hash)
            )
        return True
    except sqlite3.IntegrityError:
        return False


def verify_client(username, password):
    with connect_db() as conn:
        client = conn.execute(
            "SELECT password_hash, active FROM clients WHERE username = ?",
            (username,)
        ).fetchone()

    if client is None:
        return False

    password_hash, active = client

    return active == 1 and check_password_hash(password_hash, password)
