"""
Admin module - Admin question management with CRUD operations and SQLite persistence.
"""
from dataclasses import dataclass
from typing import List, Optional
from game import Question
from storage import Database


@dataclass
class Admin:
    """
    Admin class - manages question CRUD operations with database persistence.
    """
    id: str
    username: str
    password_hash: str = ""
    _db: Optional[Database] = None
    
    def __post_init__(self):
        if self._db is None:
            self._db = Database()
    
    def set_database(self, db: Database) -> None:
        """Set the database instance for persistence."""
        self._db = db
    
    def authenticate(self, password: str) -> bool:
        """Simple password check."""
        return self.password_hash == password
    
    def update_questions(self, questions: List[Question]) -> bool:
        """
        Update/replace all questions in the database.
        This is the main CRUD operation for bulk question updates.
        """
        if not self._db:
            return False
        return self._db.save_questions(questions)
    
    def add_question(self, question: Question) -> bool:
        """Add a single question to the database."""
        if not self._db:
            return False
        return self._db.add_question(question)
    
    def remove_question(self, question_id: str) -> bool:
        """Remove a question by ID."""
        if not self._db:
            return False
        return self._db.delete_question(question_id)
    
    def get_question(self, question_id: str) -> Optional[Question]:
        """Get a question by ID."""
        if not self._db:
            return None
        return self._db.get_question(question_id)
    
    def get_all_questions(self) -> List[Question]:
        """Get all questions from database."""
        if not self._db:
            return Question.get_default_questions()
        return self._db.get_all_questions()
    
    def update_question(self, question: Question) -> bool:
        """Update an existing question."""
        if not self._db:
            return False
        return self._db.update_question(question)
    
    @classmethod
    def create_admin(cls, username: str, password: str, db: Optional[Database] = None) -> 'Admin':
        """Create a new admin and save to database."""
        import uuid
        admin = cls(
            id=str(uuid.uuid4())[:8],
            username=username,
            password_hash=password
        )
        if db:
            db.save_admin(admin)
            admin._db = db
        return admin
    
    @classmethod
    def get_admin(cls, username: str, db: Database) -> Optional['Admin']:
        """Retrieve an admin from database by username."""
        return db.get_admin(username)