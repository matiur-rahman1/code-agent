"""
Comprehensive test suite for Space Fractions Desktop Application.
Covers domain logic, state transitions, fraction validation, Admin CRUD, and SQLite persistence.
All tests run headless (no GUI blocking).
"""
import unittest
import os
import tempfile
import shutil
from game import Game, Question, Playing, Paused, GameOver
from user import User, GuestUser
from admin import Admin
from storage import Database


class TestQuestionDomainLogic(unittest.TestCase):
    """Test Question class domain logic and fraction validation."""
    
    def test_question_creation(self):
        """Test basic question creation."""
        q = Question(
            id="test1",
            prompt="What is 1/2 + 1/4?",
            options=["1/4", "2/4", "3/4", "4/4"],
            correct_answer_index=2,
            explanation="1/2 = 2/4, so 2/4 + 1/4 = 3/4"
        )
        self.assertEqual(q.id, "test1")
        self.assertEqual(q.prompt, "What is 1/2 + 1/4?")
        self.assertEqual(len(q.options), 4)
        self.assertEqual(q.correct_answer_index, 2)
    
    def test_check_answer_correct(self):
        """Test correct answer validation."""
        q = Question(
            id="test1",
            prompt="Test",
            options=["A", "B", "C", "D"],
            correct_answer_index=2
        )
        self.assertTrue(q.check_answer(2))
        self.assertFalse(q.check_answer(0))
        self.assertFalse(q.check_answer(1))
        self.assertFalse(q.check_answer(3))
    
    def test_get_correct_answer(self):
        """Test retrieving correct answer text."""
        q = Question(
            id="test1",
            prompt="Test",
            options=["Wrong1", "Wrong2", "Correct", "Wrong3"],
            correct_answer_index=2
        )
        self.assertEqual(q.get_correct_answer(), "Correct")
    
    def test_get_explanation(self):
        """Test explanation retrieval."""
        q = Question(
            id="test1",
            prompt="Test",
            options=["A", "B", "C", "D"],
            correct_answer_index=0,
            explanation="This is why A is correct"
        )
        self.assertEqual(q.get_explanation(), "This is why A is correct")
    
    def test_default_questions_loaded(self):
        """Test default questions are properly created."""
        questions = Question.get_default_questions()
        self.assertEqual(len(questions), 10)
        for q in questions:
            self.assertIsInstance(q.id, str)
            self.assertIsInstance(q.prompt, str)
            self.assertEqual(len(q.options), 4)
            self.assertIn(q.correct_answer_index, range(4))
    
    def test_fraction_addition_question_generation(self):
        """Test programmatic fraction question generation."""
        q = Question.create_fraction_addition("gen1", 1, 2, 1, 4)
        self.assertEqual(q.id, "gen1")
        self.assertIn("1/2", q.prompt)
        self.assertIn("1/4", q.prompt)
        self.assertEqual(len(q.options), 4)
        # Correct answer should be 3/4
        self.assertIn("3/4", q.options)


class TestGameStateMachine(unittest.TestCase):
    """Test Game state machine transitions: Playing -> Paused -> Playing -> GameOver."""
    
    def setUp(self):
        """Set up a fresh game for each test."""
        self.questions = Question.get_default_questions()[:3]  # Use 3 questions for speed
        self.game = Game(id="test_game", questions=self.questions)
    
    def test_initial_state_is_playing(self):
        """Test game starts in Playing state."""
        self.assertIsInstance(self.game.state, Playing)
        self.assertEqual(self.game.state_name, "Playing")
        self.assertTrue(self.game.is_playing)
        self.assertFalse(self.game.is_paused)
        self.assertFalse(self.game.is_game_over)
    
    def test_pause_transition(self):
        """Test Playing -> Paused transition."""
        self.game.pause()
        self.assertIsInstance(self.game.state, Paused)
        self.assertEqual(self.game.state_name, "Paused")
        self.assertTrue(self.game.is_paused)
        self.assertFalse(self.game.is_playing)
    
    def test_resume_transition(self):
        """Test Paused -> Playing transition."""
        self.game.pause()
        self.game.resume()
        self.assertIsInstance(self.game.state, Playing)
        self.assertEqual(self.game.state_name, "Playing")
        self.assertTrue(self.game.is_playing)
        self.assertFalse(self.game.is_paused)
    
    def test_game_over_transition(self):
        """Test Playing -> GameOver transition."""
        self.game.game_over()
        self.assertIsInstance(self.game.state, GameOver)
        self.assertEqual(self.game.state_name, "GameOver")
        self.assertTrue(self.game.is_game_over)
        self.assertFalse(self.game.is_playing)
    
    def test_full_state_cycle(self):
        """Test complete cycle: Playing -> Paused -> Playing -> GameOver."""
        # Start in Playing
        self.assertTrue(self.game.is_playing)
        
        # Pause
        self.game.pause()
        self.assertTrue(self.game.is_paused)
        
        # Resume
        self.game.resume()
        self.assertTrue(self.game.is_playing)
        
        # Game over
        self.game.game_over()
        self.assertTrue(self.game.is_game_over)
        
        # Verify cannot resume from GameOver
        self.game.resume()
        self.assertTrue(self.game.is_game_over)
        
        # Verify cannot pause from GameOver
        self.game.pause()
        self.assertTrue(self.game.is_game_over)
    
    def test_pause_when_already_paused(self):
        """Test pause() is idempotent when already paused."""
        self.game.pause()
        self.game.pause()  # Should not change state
        self.assertTrue(self.game.is_paused)
    
    def test_resume_when_not_paused(self):
        """Test resume() is no-op when not paused."""
        self.game.resume()  # Should not change state
        self.assertTrue(self.game.is_playing)
    
    def test_submit_answer_updates_score(self):
        """Test submitting correct answer increases score."""
        initial_score = self.game.score
        q = self.game.current_question
        correct_idx = q.correct_answer_index
        
        result = self.game.submit_answer(correct_idx)
        
        self.assertTrue(result)
        self.assertEqual(self.game.score, initial_score + 10)
    
    def test_submit_wrong_answer_no_score(self):
        """Test submitting wrong answer doesn't increase score."""
        initial_score = self.game.score
        q = self.game.current_question
        wrong_idx = (q.correct_answer_index + 1) % 4
        
        result = self.game.submit_answer(wrong_idx)
        
        self.assertFalse(result)
        self.assertEqual(self.game.score, initial_score)
    
    def test_game_over_after_all_questions(self):
        """Test game ends after all questions answered."""
        # Answer all questions correctly
        for _ in range(len(self.questions)):
            q = self.game.current_question
            self.game.submit_answer(q.correct_answer_index)
        
        self.assertTrue(self.game.is_game_over)
    
    def test_view_score(self):
        """Test score viewing."""
        self.assertEqual(self.game.view_score(), 0)
        q = self.game.current_question
        self.game.submit_answer(q.correct_answer_index)
        self.assertEqual(self.game.view_score(), 10)
    
    def test_get_progress(self):
        """Test progress calculation."""
        self.assertEqual(self.game.get_progress(), 0.0)
        self.game.submit_answer(self.game.current_question.correct_answer_index)
        self.assertAlmostEqual(self.game.get_progress(), 1/3, places=2)
    
    def test_reset_game(self):
        """Test game reset functionality."""
        # Play a bit
        self.game.submit_answer(self.game.current_question.correct_answer_index)
        self.game.pause()
        
        # Reset
        self.game.reset()
        
        self.assertEqual(self.game.score, 0)
        self.assertEqual(self.game.current_question_index, 0)
        self.assertEqual(self.game.time_remaining, 60)
        self.assertTrue(self.game.is_playing)
    
    def test_timer_tick(self):
        """Test timer countdown."""
        initial_time = self.game.time_remaining
        self.game.tick_timer()
        self.assertEqual(self.game.time_remaining, initial_time - 1)
    
    def test_timer_game_over(self):
        """Test game over when timer reaches zero."""
        self.game.time_remaining = 1
        self.game.tick_timer()
        self.assertTrue(self.game.is_game_over)


class TestUserAuthentication(unittest.TestCase):
    """Test User authentication and profile management."""
    
    def setUp(self):
        """Set up temporary database for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)
    
    def tearDown(self):
        """Clean up temporary database."""
        shutil.rmtree(self.temp_dir)
    
    def test_user_creation(self):
        """Test user creation."""
        user = User.create_user("testuser", "password123", "test@example.com", self.db)
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.high_score, 0)
        self.assertEqual(user.games_played, 0)
    
    def test_user_authentication(self):
        """Test user password authentication."""
        user = User.create_user("testuser", "password123", "", self.db)
        self.assertTrue(user.authenticate("password123"))
        self.assertFalse(user.authenticate("wrongpassword"))
    
    def test_duplicate_username_fails(self):
        """Test duplicate username registration fails."""
        User.create_user("testuser", "password123", "", self.db)
        user2 = User.create_user("testuser", "differentpass", "", self.db)
        self.assertIsNone(user2)
    
    def test_get_user_from_db(self):
        """Test retrieving user from database."""
        User.create_user("testuser", "password123", "test@example.com", self.db)
        user = User.get_user("testuser", self.db)
        self.assertIsNotNone(user)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
    
    def test_update_high_score(self):
        """Test high score update."""
        user = User.create_user("testuser", "password123", "", self.db)
        self.assertTrue(user.update_high_score(50))
        self.assertEqual(user.high_score, 50)
        
        # Lower score should not update
        self.assertFalse(user.update_high_score(30))
        self.assertEqual(user.high_score, 50)
        
        # Higher score should update
        self.assertTrue(user.update_high_score(100))
        self.assertEqual(user.high_score, 100)
    
    def test_play_game_increments_counter(self):
        """Test play_game increments games_played."""
        user = User.create_user("testuser", "password123", "", self.db)
        game = Game(id="test", questions=Question.get_default_questions()[:2])
        
        user.play_game(game)
        self.assertEqual(user.games_played, 1)
    
    def test_view_score(self):
        """Test viewing game score."""
        user = User.create_user("testuser", "password123", "", self.db)
        game = Game(id="test", questions=Question.get_default_questions()[:2])
        game.score = 50
        
        score = user.view_score(game)
        self.assertEqual(score, 50)
    
    def test_guest_user(self):
        """Test GuestUser functionality."""
        guest = GuestUser()
        self.assertTrue(guest.authenticate("anything"))
        self.assertEqual(guest.username, "Guest")
        self.assertEqual(guest.id, "guest")
        
        # Guest high score works but not persisted
        self.assertTrue(guest.update_high_score(100))
        self.assertEqual(guest.high_score, 100)
    
    def test_user_stats(self):
        """Test user statistics retrieval."""
        user = User.create_user("testuser", "password123", "test@example.com", self.db)
        user.high_score = 75
        user.games_played = 5
        
        stats = user.get_stats()
        self.assertEqual(stats["username"], "testuser")
        self.assertEqual(stats["high_score"], 75)
        self.assertEqual(stats["games_played"], 5)
        self.assertEqual(stats["email"], "test@example.com")


class TestAdminQuestionCRUD(unittest.TestCase):
    """Test Admin question CRUD operations."""
    
    def setUp(self):
        """Set up temporary database for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)
        self.admin = Admin.create_admin("admin", "admin123", self.db)
    
    def tearDown(self):
        """Clean up temporary database."""
        shutil.rmtree(self.temp_dir)
    
    def test_admin_creation(self):
        """Test admin creation."""
        self.assertIsNotNone(self.admin.id)
        self.assertEqual(self.admin.username, "admin")
    
    def test_admin_authentication(self):
        """Test admin authentication."""
        self.assertTrue(self.admin.authenticate("admin123"))
        self.assertFalse(self.admin.authenticate("wrong"))
    
    def test_get_all_questions(self):
        """Test retrieving all questions."""
        questions = self.admin.get_all_questions()
        self.assertEqual(len(questions), 10)  # Default questions
    
    def test_add_question(self):
        """Test adding a new question."""
        new_q = Question(
            id="new_q1",
            prompt="Test question?",
            options=["A", "B", "C", "D"],
            correct_answer_index=0,
            explanation="Test explanation"
        )
        result = self.admin.add_question(new_q)
        self.assertTrue(result)
        
        # Verify it was added
        questions = self.admin.get_all_questions()
        self.assertEqual(len(questions), 11)
        
        # Verify we can retrieve it
        retrieved = self.admin.get_question("new_q1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.prompt, "Test question?")
    
    def test_add_duplicate_question_fails(self):
        """Test adding question with duplicate ID fails."""
        new_q = Question(
            id="q1",  # Existing ID from defaults
            prompt="Test",
            options=["A", "B", "C", "D"],
            correct_answer_index=0
        )
        result = self.admin.add_question(new_q)
        self.assertFalse(result)
    
    def test_get_question(self):
        """Test retrieving specific question."""
        q = self.admin.get_question("q1")
        self.assertIsNotNone(q)
        self.assertEqual(q.id, "q1")
    
    def test_get_nonexistent_question(self):
        """Test retrieving nonexistent question returns None."""
        q = self.admin.get_question("nonexistent")
        self.assertIsNone(q)
    
    def test_update_question(self):
        """Test updating existing question."""
        # Get existing question
        q = self.admin.get_question("q1")
        original_prompt = q.prompt
        
        # Update it
        q.prompt = "Updated question?"
        result = self.admin.update_question(q)
        self.assertTrue(result)
        
        # Verify update
        updated = self.admin.get_question("q1")
        self.assertEqual(updated.prompt, "Updated question?")
        self.assertNotEqual(updated.prompt, original_prompt)
    
    def test_delete_question(self):
        """Test deleting a question."""
        # Add a question first
        new_q = Question(
            id="to_delete",
            prompt="Delete me",
            options=["A", "B", "C", "D"],
            correct_answer_index=0
        )
        self.admin.add_question(new_q)
        
        # Delete it
        result = self.admin.remove_question("to_delete")
        self.assertTrue(result)
        
        # Verify deleted
        q = self.admin.get_question("to_delete")
        self.assertIsNone(q)
    
    def test_delete_nonexistent_question(self):
        """Test deleting nonexistent question returns False."""
        result = self.admin.remove_question("nonexistent")
        self.assertFalse(result)
    
    def test_bulk_update_questions(self):
        """Test bulk updating all questions."""
        new_questions = [
            Question(id="b1", prompt="Q1", options=["A","B","C","D"], correct_answer_index=0),
            Question(id="b2", prompt="Q2", options=["A","B","C","D"], correct_answer_index=1),
        ]
        result = self.admin.update_questions(new_questions)
        self.assertTrue(result)
        
        questions = self.admin.get_all_questions()
        self.assertEqual(len(questions), 2)
        self.assertEqual(questions[0].id, "b1")
        self.assertEqual(questions[1].id, "b2")


class TestSQLitePersistence(unittest.TestCase):
    """Test SQLite database persistence for all entities."""
    
    def setUp(self):
        """Set up temporary database for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)
    
    def tearDown(self):
        """Clean up temporary database."""
        shutil.rmtree(self.temp_dir)
    
    def test_database_initialization(self):
        """Test database tables are created."""
        # Tables should exist and have default data
        questions = self.db.get_all_questions()
        self.assertEqual(len(questions), 10)
        
        admin = self.db.get_admin("admin")
        self.assertIsNotNone(admin)
        self.assertEqual(admin.username, "admin")
    
    def test_question_persistence(self):
        """Test question save/load cycle."""
        q = Question(
            id="persist_q1",
            prompt="Persisted question?",
            options=["A", "B", "C", "D"],
            correct_answer_index=2,
            explanation="Test"
        )
        
        # Save
        self.assertTrue(self.db.add_question(q))
        
        # Load
        loaded = self.db.get_question("persist_q1")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, q.id)
        self.assertEqual(loaded.prompt, q.prompt)
        self.assertEqual(loaded.options, q.options)
        self.assertEqual(loaded.correct_answer_index, q.correct_answer_index)
        self.assertEqual(loaded.explanation, q.explanation)
    
    def test_question_update_persistence(self):
        """Test question update persistence."""
        q = Question(
            id="update_q1",
            prompt="Original",
            options=["A", "B", "C", "D"],
            correct_answer_index=0
        )
        self.db.add_question(q)
        
        # Update
        q.prompt = "Updated"
        q.correct_answer_index = 3
        self.assertTrue(self.db.update_question(q))
        
        # Verify
        loaded = self.db.get_question("update_q1")
        self.assertEqual(loaded.prompt, "Updated")
        self.assertEqual(loaded.correct_answer_index, 3)
    
    def test_question_delete_persistence(self):
        """Test question deletion persistence."""
        q = Question(
            id="delete_q1",
            prompt="To delete",
            options=["A", "B", "C", "D"],
            correct_answer_index=0
        )
        self.db.add_question(q)
        self.assertTrue(self.db.delete_question("delete_q1"))
        self.assertIsNone(self.db.get_question("delete_q1"))
    
    def test_bulk_questions_save(self):
        """Test bulk question save."""
        questions = [
            Question(id=f"bulk_{i}", prompt=f"Q{i}", options=["A","B","C","D"], correct_answer_index=i%4)
            for i in range(5)
        ]
        self.assertTrue(self.db.save_questions(questions))
        
        loaded = self.db.get_all_questions()
        self.assertEqual(len(loaded), 5)
    
    def test_user_persistence(self):
        """Test user save/load cycle."""
        user = User(
            id="user1",
            username="testuser",
            password_hash="hashedpass",
            email="test@example.com",
            high_score=100,
            games_played=5
        )
        
        self.assertTrue(self.db.save_user(user))
        
        loaded = self.db.get_user("testuser")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, "user1")
        self.assertEqual(loaded.username, "testuser")
        self.assertEqual(loaded.password_hash, "hashedpass")
        self.assertEqual(loaded.email, "test@example.com")
        self.assertEqual(loaded.high_score, 100)
        self.assertEqual(loaded.games_played, 5)
    
    def test_user_high_score_update(self):
        """Test user high score update persistence."""
        user = User(id="user1", username="testuser", password_hash="pass")
        self.db.save_user(user)
        
        self.assertTrue(self.db.update_user_high_score("user1", 200))
        
        loaded = self.db.get_user("testuser")
        self.assertEqual(loaded.high_score, 200)
    
    def test_user_games_played_update(self):
        """Test user games played update persistence."""
        user = User(id="user1", username="testuser", password_hash="pass")
        self.db.save_user(user)
        
        self.assertTrue(self.db.update_user_games_played("user1", 10))
        
        loaded = self.db.get_user("testuser")
        self.assertEqual(loaded.games_played, 10)
    
    def test_admin_persistence(self):
        """Test admin save/load cycle."""
        admin = Admin(id="admin_super", username="superadmin", password_hash="adminpass")
        self.assertTrue(self.db.save_admin(admin))
        
        loaded = self.db.get_admin("superadmin")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, "admin_super")
        self.assertEqual(loaded.username, "superadmin")
        self.assertEqual(loaded.password_hash, "adminpass")
    
    def test_score_persistence(self):
        """Test game score persistence."""
        self.assertTrue(self.db.save_score("user1", 85, 8, 10))
        
        scores = self.db.get_user_scores("user1")
        self.assertEqual(len(scores), 1)
        self.assertEqual(scores[0]["score"], 85)
        self.assertEqual(scores[0]["questions_answered"], 8)
        self.assertEqual(scores[0]["total_questions"], 10)
    
    def test_leaderboard(self):
        """Test leaderboard retrieval."""
        # Add multiple users and scores
        self.db.save_user(User(id="u1", username="player1", password_hash="p1"))
        self.db.save_user(User(id="u2", username="player2", password_hash="p2"))
        self.db.save_user(User(id="u3", username="player3", password_hash="p3"))
        
        self.db.save_score("u1", 100, 10, 10)
        self.db.save_score("u2", 80, 8, 10)
        self.db.save_score("u3", 90, 9, 10)
        
        leaderboard = self.db.get_leaderboard(10)
        self.assertEqual(len(leaderboard), 3)
        # Should be sorted by score descending
        self.assertEqual(leaderboard[0]["username"], "player1")
        self.assertEqual(leaderboard[0]["score"], 100)
        self.assertEqual(leaderboard[1]["username"], "player3")
        self.assertEqual(leaderboard[1]["score"], 90)
        self.assertEqual(leaderboard[2]["username"], "player2")
        self.assertEqual(leaderboard[2]["score"], 80)
    
    def test_get_all_users(self):
        """Test retrieving all users."""
        self.db.save_user(User(id="u1", username="user1", password_hash="p1"))
        self.db.save_user(User(id="u2", username="user2", password_hash="p2"))
        
        users = self.db.get_all_users()
        self.assertEqual(len(users), 2)
        usernames = [u.username for u in users]
        self.assertIn("user1", usernames)
        self.assertIn("user2", usernames)


class TestGameIntegration(unittest.TestCase):
    """Integration tests combining game, user, and database."""
    
    def setUp(self):
        """Set up temporary database for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)
    
    def tearDown(self):
        """Clean up temporary database."""
        shutil.rmtree(self.temp_dir)
    
    def test_full_game_flow_with_user(self):
        """Test complete game flow with user and score saving."""
        # Create user
        user = User.create_user("player1", "pass123", "", self.db)
        user.set_database(self.db)
        
        # Create game
        game = Game(id="game1", questions=Question.get_default_questions()[:3])
        
        # Play game
        user.play_game(game)
        
        # Answer all questions correctly
        for _ in range(3):
            q = game.current_question
            game.submit_answer(q.correct_answer_index)
        
        # Verify game over
        self.assertTrue(game.is_game_over)
        self.assertEqual(game.score, 30)
        
        # Save score
        self.db.save_score(user.id, game.score, game.current_question_index, len(game.questions))
        user.update_high_score(game.score)
        self.db.update_user_games_played(user.id, user.games_played)
        
        # Verify persistence
        loaded_user = self.db.get_user("player1")
        self.assertEqual(loaded_user.high_score, 30)
        self.assertEqual(loaded_user.games_played, 1)
        
        scores = self.db.get_user_scores(user.id)
        self.assertEqual(len(scores), 1)
        self.assertEqual(scores[0]["score"], 30)
    
    def test_admin_manages_questions_used_in_game(self):
        """Test admin question management affects game questions."""
        admin = Admin.create_admin("admin", "admin123", self.db)
        
        # Add custom questions
        custom_questions = [
            Question(id="c1", prompt="Custom 1?", options=["A","B","C","D"], correct_answer_index=0),
            Question(id="c2", prompt="Custom 2?", options=["A","B","C","D"], correct_answer_index=1),
        ]
        admin.update_questions(custom_questions)
        
        # Create game with admin's questions
        game = Game(id="game1", questions=admin.get_all_questions())
        
        self.assertEqual(len(game.questions), 2)
        self.assertEqual(game.questions[0].id, "c1")
        self.assertEqual(game.questions[1].id, "c2")


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions."""
    
    def test_empty_questions_list(self):
        """Test game with empty questions list."""
        game = Game(id="empty", questions=[])
        self.assertTrue(game.is_game_over)  # Should immediately be game over
        self.assertIsNone(game.current_question)
    
    def test_question_with_empty_options(self):
        """Test question with empty options list."""
        q = Question(id="empty_opt", prompt="Test", options=[], correct_answer_index=0)
        self.assertEqual(q.get_correct_answer(), "")
        self.assertFalse(q.check_answer(0))
    
    def test_invalid_answer_index(self):
        """Test answer index out of bounds."""
        q = Question(id="test", prompt="Test", options=["A", "B"], correct_answer_index=0)
        # Should not crash, just return False
        self.assertFalse(q.check_answer(5))
        self.assertFalse(q.check_answer(-1))
    
    def test_database_constraints(self):
        """Test database unique constraints."""
        temp_dir = tempfile.mkdtemp()
        db_path = os.path.join(temp_dir, "test.db")
        db = Database(db_path)
        
        # Try to add duplicate user
        user1 = User(id="u1", username="same", password_hash="p1")
        user2 = User(id="u2", username="same", password_hash="p2")
        
        db.save_user(user1)
        result = db.save_user(user2)
        self.assertFalse(result)
        
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    unittest.main()