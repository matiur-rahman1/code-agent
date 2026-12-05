"""
Database module - SQLite persistence for questions, users, admins, and scores.
"""
import sqlite3
import json
import os
from contextlib import contextmanager
from typing import List, Optional, TYPE_CHECKING
from game import Question

if TYPE_CHECKING:
    from user import User
    from admin import Admin


class Database:
    """
    Database class - handles all SQLite persistence operations.
    Uses a single SQLite database file with tables for questions, users, admins, and scores.
    """
    
    def __init__(self, db_path: str = "space_fractions.db"):
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Get a database connection with row factory and guarantee clean close."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()
    
    def _init_database(self) -> None:
        """Initialize database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Questions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS questions (
                    id TEXT PRIMARY KEY,
                    prompt TEXT NOT NULL,
                    options TEXT NOT NULL,  -- JSON array
                    correct_answer_index INTEGER NOT NULL,
                    explanation TEXT
                )
            """)
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    email TEXT,
                    high_score INTEGER DEFAULT 0,
                    games_played INTEGER DEFAULT 0
                )
            """)
            
            # Admins table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            
            # Scores table (game history)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    questions_answered INTEGER NOT NULL,
                    total_questions INTEGER NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            conn.commit()
            
            # Insert default questions if table is empty
            cursor.execute("SELECT COUNT(*) FROM questions")
            if cursor.fetchone()[0] == 0:
                self._insert_default_questions(cursor)
                conn.commit()
            
            # Insert default admin if table is empty
            cursor.execute("SELECT COUNT(*) FROM admins")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO admins (id, username, password_hash) VALUES (?, ?, ?)",
                    ("admin1", "admin", "admin123")
                )
                conn.commit()
    
    def _insert_default_questions(self, cursor: sqlite3.Cursor) -> None:
        """Insert default fraction questions."""
        default_questions = Question.get_default_questions()
        for q in default_questions:
            cursor.execute(
                "INSERT INTO questions (id, prompt, options, correct_answer_index, explanation) VALUES (?, ?, ?, ?, ?)",
                (q.id, q.prompt, json.dumps(q.options), q.correct_answer_index, q.explanation)
            )
    
    # Question CRUD operations
    def get_all_questions(self) -> List[Question]:
        """Get all questions from database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM questions ORDER BY id")
            rows = cursor.fetchall()
            return [self._row_to_question(row) for row in rows]
    
    def get_question(self, question_id: str) -> Optional[Question]:
        """Get a question by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM questions WHERE id = ?", (question_id,))
            row = cursor.fetchone()
            return self._row_to_question(row) if row else None
    
    def add_question(self, question: Question) -> bool:
        """Add a new question."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO questions (id, prompt, options, correct_answer_index, explanation) VALUES (?, ?, ?, ?, ?)",
                    (question.id, question.prompt, json.dumps(question.options), 
                     question.correct_answer_index, question.explanation)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False
    
    def update_question(self, question: Question) -> bool:
        """Update an existing question."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE questions SET prompt = ?, options = ?, correct_answer_index = ?, explanation = ? WHERE id = ?",
                (question.prompt, json.dumps(question.options), question.correct_answer_index, 
                 question.explanation, question.id)
            )
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_question(self, question_id: str) -> bool:
        """Delete a question by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM questions WHERE id = ?", (question_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def save_questions(self, questions: List[Question]) -> bool:
        """Replace all questions with new list (bulk update)."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM questions")
                for q in questions:
                    cursor.execute(
                        "INSERT INTO questions (id, prompt, options, correct_answer_index, explanation) VALUES (?, ?, ?, ?, ?)",
                        (q.id, q.prompt, json.dumps(q.options), q.correct_answer_index, q.explanation)
                    )
                conn.commit()
                return True
        except Exception:
            return False
    
    def _row_to_question(self, row: sqlite3.Row) -> Question:
        """Convert database row to Question object."""
        return Question(
            id=row["id"],
            prompt=row["prompt"],
            options=json.loads(row["options"]),
            correct_answer_index=row["correct_answer_index"],
            explanation=row["explanation"] or ""
        )
    
    # User operations
    def save_user(self, user: 'User') -> bool:
        """Save a user to database."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (id, username, password_hash, email, high_score, games_played) VALUES (?, ?, ?, ?, ?, ?)",
                    (user.id, user.username, user.password_hash, user.email, user.high_score, user.games_played)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False
    
    def get_user(self, username: str) -> Optional['User']:
        """Get a user by username."""
        from user import User
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            if row:
                return User(
                    id=row["id"],
                    username=row["username"],
                    password_hash=row["password_hash"],
                    email=row["email"] or "",
                    high_score=row["high_score"],
                    games_played=row["games_played"]
                )
            return None
    
    def update_user_high_score(self, user_id: str, score: int) -> bool:
        """Update user's high score."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET high_score = ? WHERE id = ?",
                (score, user_id)
            )
            conn.commit()
            return cursor.rowcount > 0
    
    def update_user_games_played(self, user_id: str, games_played: int) -> bool:
        """Update user's games played count."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET games_played = ? WHERE id = ?",
                (games_played, user_id)
            )
            conn.commit()
            return cursor.rowcount > 0
    
    def get_all_users(self) -> List['User']:
        """Get all users."""
        from user import User
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users ORDER BY high_score DESC")
            rows = cursor.fetchall()
            return [User(
                id=row["id"],
                username=row["username"],
                password_hash=row["password_hash"],
                email=row["email"] or "",
                high_score=row["high_score"],
                games_played=row["games_played"]
            ) for row in rows]
    
    # Admin operations
    def save_admin(self, admin: 'Admin') -> bool:
        """Save an admin to database."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO admins (id, username, password_hash) VALUES (?, ?, ?)",
                    (admin.id, admin.username, admin.password_hash)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False
    
    def get_admin(self, username: str) -> Optional['Admin']:
        """Get an admin by username."""
        from admin import Admin
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM admins WHERE username = ?", (username,))
            row = cursor.fetchone()
            if row:
                return Admin(
                    id=row["id"],
                    username=row["username"],
                    password_hash=row["password_hash"]
                )
            return None
    
    # Score operations
    def save_score(self, user_id: str, score: int, questions_answered: int, total_questions: int) -> bool:
        """Save a game score."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO scores (user_id, score, questions_answered, total_questions) VALUES (?, ?, ?, ?)",
                    (user_id, score, questions_answered, total_questions)
                )
                conn.commit()
                return True
        except Exception:
            return False
    
    def get_user_scores(self, user_id: str, limit: int = 10) -> List[dict]:
        """Get recent scores for a user."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM scores WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?",
                (user_id, limit)
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_leaderboard(self, limit: int = 10) -> List[dict]:
        """Get top scores across all users."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u.username, s.score, s.questions_answered, s.total_questions, s.timestamp
                FROM scores s
                JOIN users u ON s.user_id = u.id
                ORDER BY s.score DESC, s.timestamp ASC
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def close(self) -> None:
        """Close any open connections (no-op for this implementation)."""
        pass