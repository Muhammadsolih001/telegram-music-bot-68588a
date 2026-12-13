import sqlite3
import logging
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_name: str = "music_bot.db"):
        self.db_name = db_name
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        language TEXT DEFAULT 'uz',
                        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS favorites (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        title TEXT,
                        performer TEXT,
                        file_id TEXT,
                        UNIQUE(user_id, file_id),
                        FOREIGN KEY(user_id) REFERENCES users(user_id)
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        query TEXT,
                        searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(user_id) REFERENCES users(user_id)
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS music_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        performer TEXT,
                        file_id TEXT UNIQUE,
                        source TEXT DEFAULT 'local'
                    )
                """)
                conn.commit()
                logger.info("Database initialized successfully.")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")

    def add_user(self, user_id: int, language: str = 'uz') -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO users (user_id, language) VALUES (?, ?)",
                    (user_id, language)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error adding user {user_id}: {e}")

    def set_user_language(self, user_id: int, language: str) -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE users SET language = ? WHERE user_id = ?",
                    (language, user_id)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error setting language for user {user_id}: {e}")

    def get_user_language(self, user_id: int) -> str:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT language FROM users WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    return row["language"]
        except Exception as e:
            logger.error(f"Error getting language for user {user_id}: {e}")
        return 'uz'

    def get_all_users(self) -> List[int]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT user_id FROM users")
                rows = cursor.fetchall()
                return [row["user_id"] for row in rows]
        except Exception as e:
            logger.error(f"Error fetching all users: {e}")
            return []

    def add_favorite(self, user_id: int, title: str, performer: str, file_id: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO favorites (user_id, title, performer, file_id) VALUES (?, ?, ?, ?)",
                    (user_id, title, performer, file_id)
                )
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding favorite for user {user_id}: {e}")
            return False

    def remove_favorite(self, user_id: int, file_id: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM favorites WHERE user_id = ? AND file_id = ?",
                    (user_id, file_id)
                )
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error removing favorite for user {user_id}: {e}")
            return False

    def get_favorites(self, user_id: int) -> List[dict]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT title, performer, file_id FROM favorites WHERE user_id = ?",
                    (user_id,)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting favorites for user {user_id}: {e}")
            return []

    def is_favorite(self, user_id: int, file_id: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM favorites WHERE user_id = ? AND file_id = ?",
                    (user_id, file_id)
                )
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Error checking favorite for user {user_id}: {e}")
            return False

    def add_history(self, user_id: int, query: str) -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO history (user_id, query) VALUES (?, ?)",
                    (user_id, query)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error adding history for user {user_id}: {e}")

    def get_history(self, user_id: int, limit: int = 5) -> List[str]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT DISTINCT query FROM history WHERE user_id = ? ORDER BY searched_at DESC LIMIT ?",
                    (user_id, limit)
                )
                return [row["query"] for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting history for user {user_id}: {e}")
            return []

    def save_music_cache(self, title: str, performer: str, file_id: str, source: str = 'local') -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO music_cache (title, performer, file_id, source) VALUES (?, ?, ?, ?)",
                    (title, performer, file_id, source)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error saving music cache: {e}")

    def search_music_cache(self, query: str) -> List[dict]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                q = f"%{query}%"
                cursor.execute(
                    "SELECT title, performer, file_id, source FROM music_cache WHERE title LIKE ? OR performer LIKE ? LIMIT 10",
                    (q, q)
                )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error searching music cache: {e}")
            return []