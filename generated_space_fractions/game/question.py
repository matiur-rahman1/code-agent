"""
Question module - Fraction question management.
"""
from dataclasses import dataclass
from typing import List, Optional
import random


@dataclass
class Question:
    """
    Question class - represents a fraction question with prompt, options, and correct answer.
    """
    id: str
    prompt: str
    options: List[str]
    correct_answer_index: int
    explanation: str = ""
    
    def get_prompt(self) -> str:
        return self.prompt
    
    def get_options(self) -> List[str]:
        return self.options
    
    def check_answer(self, answer_index: int) -> bool:
        """Check if the provided answer index is correct."""
        if not (0 <= answer_index < len(self.options)):
            return False
        return answer_index == self.correct_answer_index
    
    def get_correct_answer(self) -> str:
        """Return the correct answer text."""
        if 0 <= self.correct_answer_index < len(self.options):
            return self.options[self.correct_answer_index]
        return ""
    
    def get_explanation(self) -> str:
        return self.explanation
    
    @classmethod
    def get_default_questions(cls) -> List['Question']:
        """Return a list of default fraction questions for the game."""
        return [
            Question(
                id="q1",
                prompt="What is 1/2 + 1/4?",
                options=["1/4", "2/4", "3/4", "4/4"],
                correct_answer_index=2,
                explanation="1/2 = 2/4, so 2/4 + 1/4 = 3/4"
            ),
            Question(
                id="q2",
                prompt="Which fraction is equivalent to 2/3?",
                options=["3/4", "4/6", "5/8", "6/10"],
                correct_answer_index=1,
                explanation="2/3 = 4/6 (multiply numerator and denominator by 2)"
            ),
            Question(
                id="q3",
                prompt="What is 3/4 - 1/4?",
                options=["1/4", "2/4", "3/4", "1/2"],
                correct_answer_index=1,
                explanation="3/4 - 1/4 = 2/4 = 1/2"
            ),
            Question(
                id="q4",
                prompt="Which is larger: 2/5 or 3/8?",
                options=["2/5", "3/8", "They are equal", "Cannot be determined"],
                correct_answer_index=0,
                explanation="2/5 = 0.4, 3/8 = 0.375, so 2/5 > 3/8"
            ),
            Question(
                id="q5",
                prompt="What is 1/3 + 1/6?",
                options=["1/2", "2/9", "1/3", "2/6"],
                correct_answer_index=0,
                explanation="1/3 = 2/6, so 2/6 + 1/6 = 3/6 = 1/2"
            ),
            Question(
                id="q6",
                prompt="Simplify 8/12 to lowest terms.",
                options=["2/3", "4/6", "1/2", "3/4"],
                correct_answer_index=0,
                explanation="8/12 = 2/3 (divide numerator and denominator by 4)"
            ),
            Question(
                id="q7",
                prompt="What is 5/6 - 1/3?",
                options=["1/2", "1/3", "2/3", "3/6"],
                correct_answer_index=0,
                explanation="1/3 = 2/6, so 5/6 - 2/6 = 3/6 = 1/2"
            ),
            Question(
                id="q8",
                prompt="Which fraction represents 0.75?",
                options=["1/4", "1/2", "3/4", "2/3"],
                correct_answer_index=2,
                explanation="0.75 = 75/100 = 3/4"
            ),
            Question(
                id="q9",
                prompt="What is 2/3 × 3/4?",
                options=["1/2", "6/12", "1/4", "5/12"],
                correct_answer_index=0,
                explanation="2/3 × 3/4 = 6/12 = 1/2"
            ),
            Question(
                id="q10",
                prompt="If you have 3/4 of a pizza and eat 1/4, how much is left?",
                options=["1/4", "1/2", "2/4", "3/4"],
                correct_answer_index=1,
                explanation="3/4 - 1/4 = 2/4 = 1/2"
            ),
        ]
    
    @classmethod
    def create_fraction_addition(cls, id: str, num1: int, den1: int, num2: int, den2: int) -> 'Question':
        """Create a fraction addition question."""
        # Calculate correct answer
        from math import gcd
        common_den = den1 * den2 // gcd(den1, den2)
        result_num = num1 * (common_den // den1) + num2 * (common_den // den2)
        result_gcd = gcd(result_num, common_den)
        correct_num = result_num // result_gcd
        correct_den = common_den // result_gcd
        correct_answer = f"{correct_num}/{correct_den}"
        
        # Generate distractors
        options = [correct_answer]
        while len(options) < 4:
            wrong_num = random.randint(1, correct_num + 3)
            wrong_den = random.randint(correct_den, correct_den + 4)
            wrong = f"{wrong_num}/{wrong_den}"
            if wrong not in options:
                options.append(wrong)
        random.shuffle(options)
        correct_index = options.index(correct_answer)
        
        return cls(
            id=id,
            prompt=f"What is {num1}/{den1} + {num2}/{den2}?",
            options=options,
            correct_answer_index=correct_index,
            explanation=f"{num1}/{den1} + {num2}/{den2} = {correct_answer}"
        )


def generate_random_fraction_questions(count: int = 10) -> List[Question]:
    """Generate random fraction questions for variety."""
    questions = []
    templates = [
        lambda: Question.create_fraction_addition(
            f"gen_{i}", 
            random.randint(1, 5), random.randint(2, 8),
            random.randint(1, 5), random.randint(2, 8)
        )
        for i in range(count)
    ]
    for template in templates:
        questions.append(template())
    return questions