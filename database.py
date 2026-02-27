import sqlite3
import os

class Database:
    """Simple SQLite database for storing chat models"""
    
    def __init__(self, db_path="bot_data.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database with tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_models (
                    chat_id INTEGER PRIMARY KEY,
                    model_name TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_keys (
                    user_id INTEGER PRIMARY KEY,
                    api_key TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS group_keys (
                    chat_id INTEGER PRIMARY KEY,
                    api_key TEXT NOT NULL
                )
            """)
            conn.commit()
    
    def set_model(self, chat_id: int, model: str):
        """Set model for a chat"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO chat_models (chat_id, model_name)
                VALUES (?, ?)
            """, (chat_id, model))
            conn.commit()
    
    def set_user_key(self, user_id: int, api_key: str):
        """Set API key for a user"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_keys (user_id, api_key)
                VALUES (?, ?)
            """, (user_id, api_key))
            conn.commit()
    
    def get_user_key(self, user_id: int) -> str:
        """Get API key for a user"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT api_key FROM user_keys WHERE user_id = ?
            """, (user_id,))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def set_group_key(self, chat_id: int, api_key: str):
        """Set API key for a group"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO group_keys (chat_id, api_key)
                VALUES (?, ?)
            """, (chat_id, api_key))
            conn.commit()
    
    def get_group_key(self, chat_id: int) -> str:
        """Get API key for a group"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT api_key FROM group_keys WHERE chat_id = ?
            """, (chat_id,))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def get_model(self, chat_id: int) -> str:
        """Get model for a chat"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT model_name FROM chat_models WHERE chat_id = ?
            """, (chat_id,))
            result = cursor.fetchone()
            return result[0] if result else None