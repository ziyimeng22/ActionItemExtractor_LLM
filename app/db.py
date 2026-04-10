from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "app.db"

# Shared connection — opened once at startup, reused across all requests
_connection: Optional[sqlite3.Connection] = None


def get_connection() -> sqlite3.Connection:
    """Return the shared database connection."""
    global _connection
    if _connection is None:
        try:
            _connection = sqlite3.connect(DB_PATH, check_same_thread=False)
            _connection.row_factory = sqlite3.Row
        except sqlite3.Error as e:
            logger.error("Failed to connect to database: %s", e)
            raise
    return _connection


def init_db() -> None:
    """Create the data directory and database tables if they don't exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER,
                text TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (note_id) REFERENCES notes(id)
            );
            """
        )
        conn.commit()
    except sqlite3.Error as e:
        logger.error("Failed to initialize database: %s", e)
        raise


def insert_note(content: str) -> int:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO notes (content) VALUES (?)", (content,))
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.Error as e:
        logger.error("Failed to insert note: %s", e)
        raise


def list_notes() -> list[sqlite3.Row]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, content, created_at FROM notes ORDER BY id DESC")
        return list(cursor.fetchall())
    except sqlite3.Error as e:
        logger.error("Failed to list notes: %s", e)
        raise


def get_note(note_id: int) -> Optional[sqlite3.Row]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, content, created_at FROM notes WHERE id = ?",
            (note_id,),
        )
        return cursor.fetchone()
    except sqlite3.Error as e:
        logger.error("Failed to get note %d: %s", note_id, e)
        raise


def insert_action_items(items: list[str], note_id: Optional[int] = None) -> list[int]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        ids: list[int] = []
        for item in items:
            cursor.execute(
                "INSERT INTO action_items (note_id, text) VALUES (?, ?)",
                (note_id, item),
            )
            ids.append(int(cursor.lastrowid))
        conn.commit()
        return ids
    except sqlite3.Error as e:
        logger.error("Failed to insert action items: %s", e)
        raise


def list_action_items(note_id: Optional[int] = None) -> list[sqlite3.Row]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        if note_id is None:
            cursor.execute(
                "SELECT id, note_id, text, done, created_at FROM action_items ORDER BY id DESC"
            )
        else:
            cursor.execute(
                "SELECT id, note_id, text, done, created_at FROM action_items WHERE note_id = ? ORDER BY id DESC",
                (note_id,),
            )
        return list(cursor.fetchall())
    except sqlite3.Error as e:
        logger.error("Failed to list action items: %s", e)
        raise


def mark_action_item_done(action_item_id: int, done: bool) -> None:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE action_items SET done = ? WHERE id = ?",
            (1 if done else 0, action_item_id),
        )
        conn.commit()
    except sqlite3.Error as e:
        logger.error("Failed to mark action item %d: %s", action_item_id, e)
        raise


def get_action_item(action_item_id: int) -> Optional[sqlite3.Row]:
    """Get a single action item by ID. Returns None if not found."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, note_id, text, done, created_at FROM action_items WHERE id = ?",
            (action_item_id,),
        )
        return cursor.fetchone()
    except sqlite3.Error as e:
        logger.error("Failed to get action item %d: %s", action_item_id, e)
        raise


