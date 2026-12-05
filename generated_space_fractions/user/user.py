"""
User module - User authentication, profile, and game interaction.
"""
from dataclasses import dataclass, field
from typing import Optional, List, TYPE_CHECKING
from game import Game

if TYPE_CHECKING:
    from storage import Database


@dataclass
class User:
    """
    User class - represents a player with authentication and game interaction methods.
    """
    id: str
    username: str
    password_hash: str = ""  # In real app, use proper hashing
    email: str = ""
    high_score: int = 0
    games_played: int = 0
    _db: Optional['Database'] = field(default=None, init=False, repr=False)
    
    def __post_init__(self):
        if self._db is None:
            from storage import Database
            self._db = Database()
    
    def set_database(self, db: 'Database') -> None:
        """Set the database instance for persistence."""
        self._db = db
    
    def authenticate(self, password: str) -> bool:
        """Simple password check (in real app, use bcrypt)."""
        return self.password_hash == password
    
    def play_game(self, game: Game) -> None:
        """Start playing a game."""
        self.games_played += 1
        game.play()
    
    def view_score(self, game: Game) -> int:
        """View the current game score."""
        return game.view_score()
    
    def update_high_score(self, score: int) -> bool:
        """Update high score if current score is higher."""
        if score > self.high_score:
            self.high_score = score
            if self._db:
                self._db.update_user_high_score(self.id, score)
            return True
        return False
    
    def get_stats(self) -> dict:
        """Get user statistics."""
        return {
            "username": self.username,
            "high_score": self.high_score,
            "games_played": self.games_played,
            "email": self.email
        }
    
    @classmethod
    def create_user(cls, username: str, password: str, email: str = "", db: Optional['Database'] = None) -> 'User':
        """Create a new user and save to database."""
        import uuid
        user = cls(
            id=str(uuid.uuid4())[:8],
            username=username,
            password_hash=password,  # In real app, hash this
            email=email
        )
        if db:
            if not db.save_user(user):
                return None
            user._db = db
        return user
    
    @classmethod
    def get_user(cls, username: str, db: 'Database') -> Optional['User']:
        """Retrieve a user from database by username."""
        return db.get_user(username)


class GuestUser(User):
    """Guest user for playing without account."""
    
    def __init__(self):
        super().__init__(id="guest", username="Guest", password_hash="")
    
    def authenticate(self, password: str) -> bool:
        return True  # Guest always authenticated
    
    def update_high_score(self, score: int) -> bool:
        # Guest scores not persisted
        if score > self.high_score:
            self.high_score = score
            return True
        return False