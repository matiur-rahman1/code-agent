"""
Game module - Core game logic with state machine (Playing, Paused, GameOver).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
from .question import Question


class GameState(ABC):
    """Abstract base class for game states."""
    
    @abstractmethod
    def pause(self, game: 'Game') -> None:
        pass
    
    @abstractmethod
    def resume(self, game: 'Game') -> None:
        pass
    
    @abstractmethod
    def game_over(self, game: 'Game') -> None:
        pass
    
    @abstractmethod
    def get_state_name(self) -> str:
        pass


class Playing(GameState):
    """Playing state - game is actively running."""
    
    def pause(self, game: 'Game') -> None:
        game._state = Paused()
    
    def resume(self, game: 'Game') -> None:
        # Already playing, no-op
        pass
    
    def game_over(self, game: 'Game') -> None:
        game._state = GameOver()
    
    def get_state_name(self) -> str:
        return "Playing"


class Paused(GameState):
    """Paused state - game is temporarily stopped."""
    
    def pause(self, game: 'Game') -> None:
        # Already paused, no-op
        pass
    
    def resume(self, game: 'Game') -> None:
        game._state = Playing()
    
    def game_over(self, game: 'Game') -> None:
        game._state = GameOver()
    
    def get_state_name(self) -> str:
        return "Paused"


class GameOver(GameState):
    """GameOver state - game has ended."""
    
    def pause(self, game: 'Game') -> None:
        # Game over, cannot pause
        pass
    
    def resume(self, game: 'Game') -> None:
        # Game over, cannot resume
        pass
    
    def game_over(self, game: 'Game') -> None:
        # Already game over
        pass
    
    def get_state_name(self) -> str:
        return "GameOver"


@dataclass
class Game:
    """
    Game class - manages game logic, score, and state transitions.
    Follows the State pattern for Playing/Paused/GameOver states.
    """
    id: str
    questions: Optional[List[Question]] = None
    score: int = 0
    current_question_index: int = 0
    _state: GameState = field(default_factory=Playing, init=False)
    time_remaining: int = 60  # seconds
    
    def __post_init__(self):
        if self.questions is None:
            self.questions = Question.get_default_questions()
        elif len(self.questions) == 0:
            self._state = GameOver()
    
    @property
    def state(self) -> GameState:
        return self._state
    
    @property
    def state_name(self) -> str:
        return self._state.get_state_name()
    
    @property
    def current_question(self) -> Optional[Question]:
        if 0 <= self.current_question_index < len(self.questions):
            return self.questions[self.current_question_index]
        return None
    
    @property
    def is_game_over(self) -> bool:
        return isinstance(self._state, GameOver)
    
    @property
    def is_paused(self) -> bool:
        return isinstance(self._state, Paused)
    
    @property
    def is_playing(self) -> bool:
        return isinstance(self._state, Playing)
    
    def play(self) -> None:
        """Start or resume the game."""
        if isinstance(self._state, Paused):
            self._state.resume(self)
        elif isinstance(self._state, GameOver):
            # Restart game
            self.score = 0
            self.current_question_index = 0
            self.time_remaining = 60
            self._state = Playing()
    
    def pause(self) -> None:
        """Pause the game."""
        self._state.pause(self)
    
    def resume(self) -> None:
        """Resume the game from paused state."""
        self._state.resume(self)
    
    def game_over(self) -> None:
        """End the game."""
        self._state.game_over(self)
    
    def submit_answer(self, answer_index: int) -> bool:
        """Submit an answer for the current question. Returns True if correct."""
        if not self.is_playing or self.current_question is None:
            return False
        
        question = self.current_question
        is_correct = question.check_answer(answer_index)
        
        if is_correct:
            self.score += 10
        
        # Move to next question
        self.current_question_index += 1
        
        # Check if game over
        if self.current_question_index >= len(self.questions):
            self.game_over()
        
        return is_correct
    
    def view_score(self) -> int:
        """Return current score."""
        return self.score
    
    def get_progress(self) -> float:
        """Return game progress as a percentage (0.0 to 1.0)."""
        if not self.questions:
            return 1.0
        return self.current_question_index / len(self.questions)
    
    def tick_timer(self) -> bool:
        """Decrease timer by 1 second. Returns True if time ran out."""
        if self.is_playing:
            self.time_remaining -= 1
            if self.time_remaining <= 0:
                self.game_over()
                return True
        return False
    
    def reset(self) -> None:
        """Reset game to initial state."""
        self.score = 0
        self.current_question_index = 0
        self.time_remaining = 60
        self._state = Playing()