"""
Main Window - Polished Space-themed Desktop GUI with multiple scenes.
Scenes: Intro Animation, Main Menu, Play Game, Pause Overlay, Game Over, Admin Question Manager.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
from typing import Optional, Callable
from game import Game, Question, Playing, Paused, GameOver
from user import User, GuestUser
from admin import Admin
from storage import Database


class SpaceTheme:
    """Space-themed color palette and styling constants."""
    BG_DARK = "#0a0a2e"
    BG_MEDIUM = "#1a1a4e"
    BG_LIGHT = "#2a2a6e"
    ACCENT_BLUE = "#00d4ff"
    ACCENT_PURPLE = "#a855f7"
    ACCENT_GREEN = "#22c55e"
    ACCENT_RED = "#ef4444"
    ACCENT_GOLD = "#fbbf24"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#94a3b8"
    TEXT_MUTED = "#64748b"
    BORDER = "#3b82f6"
    
    @classmethod
    def configure_style(cls):
        """Configure ttk styles for space theme."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure styles
        style.configure('Space.TFrame', background=cls.BG_DARK)
        style.configure('Space.TLabel', background=cls.BG_DARK, foreground=cls.TEXT_PRIMARY, font=('Segoe UI', 10))
        style.configure('Space.TButton', 
                       background=cls.BG_MEDIUM, foreground=cls.TEXT_PRIMARY,
                       borderwidth=1, focusthickness=3, focuscolor=cls.ACCENT_BLUE,
                       font=('Segoe UI', 10, 'bold'), padding=10)
        style.map('Space.TButton',
                 background=[('active', cls.BG_LIGHT), ('pressed', cls.ACCENT_BLUE)],
                 foreground=[('active', cls.TEXT_PRIMARY), ('pressed', cls.TEXT_PRIMARY)])
        
        style.configure('Accent.TButton',
                       background=cls.ACCENT_BLUE, foreground=cls.BG_DARK,
                       font=('Segoe UI', 11, 'bold'), padding=12)
        style.map('Accent.TButton',
                 background=[('active', '#0ea5e9'), ('pressed', '#0284c7')])
        
        style.configure('Danger.TButton',
                       background=cls.ACCENT_RED, foreground=cls.TEXT_PRIMARY,
                       font=('Segoe UI', 10, 'bold'), padding=10)
        style.map('Danger.TButton',
                 background=[('active', '#dc2626'), ('pressed', '#b91c1c')])
        
        style.configure('Success.TButton',
                       background=cls.ACCENT_GREEN, foreground=cls.TEXT_PRIMARY,
                       font=('Segoe UI', 10, 'bold'), padding=10)
        style.map('Success.TButton',
                 background=[('active', '#16a34a'), ('pressed', '#15803d')])
        
        style.configure('Space.TEntry', fieldbackground=cls.BG_MEDIUM, foreground=cls.TEXT_PRIMARY,
                       bordercolor=cls.BORDER, lightcolor=cls.BORDER, darkcolor=cls.BORDER)
        style.configure('Space.TCombobox', fieldbackground=cls.BG_MEDIUM, foreground=cls.TEXT_PRIMARY)
        style.configure('Space.Treeview', background=cls.BG_MEDIUM, foreground=cls.TEXT_PRIMARY,
                       fieldbackground=cls.BG_MEDIUM, borderwidth=0)
        style.configure('Space.Treeview.Heading', background=cls.BG_LIGHT, foreground=cls.TEXT_PRIMARY,
                       font=('Segoe UI', 10, 'bold'))
        style.map('Space.Treeview', background=[('selected', cls.ACCENT_BLUE)])


class AnimatedBackground(tk.Canvas):
    """Animated parallax twinkling starfield background for space theme."""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, highlightthickness=0, **kwargs)
        self.stars = []
        self.width = 1400
        self.height = 900
        self.configure(width=self.width, height=self.height, bg=SpaceTheme.BG_DARK)
        self._create_stars()
        self._animate()
    
    def _create_stars(self):
        import random
        palette = ["#FFFFFF", "#E2E8F0", "#38BDF8", "#818CF8", "#FDE68A", "#93C5FD"]
        for _ in range(160):
            x = random.randint(0, self.width)
            y = random.randint(0, self.height)
            size = random.choice([1, 1, 2, 2, 3])
            speed = random.uniform(0.25, 1.35)
            color = random.choice(palette)
            star = self.create_oval(x, y, x + size, y + size, fill=color, outline=color)
            self.stars.append({
                'id': star, 'x': x, 'y': y, 'speed': speed, 'size': size,
                'color': color, 'phase': random.randint(0, 20)
            })
    
    def _animate(self):
        import random
        for star in self.stars:
            star['y'] += star['speed']
            star['phase'] = (star['phase'] + 1) % 24
            if star['y'] > self.height:
                star['y'] = 0
                star['x'] = random.randint(0, self.width)
            self.coords(star['id'], star['x'], star['y'],
                        star['x'] + star['size'], star['y'] + star['size'])
            if star['phase'] == 0:
                self.itemconfig(star['id'], fill="#475569")
            elif star['phase'] == 4:
                self.itemconfig(star['id'], fill=star['color'])
        self.after(45, self._animate)


class IntroScene(tk.Frame):
    """Intro animation scene with space banner and loading animation."""
    
    def __init__(self, parent, on_complete: Callable):
        super().__init__(parent, bg=SpaceTheme.BG_DARK)
        self.on_complete = on_complete
        self.progress = 0
        self._setup_ui()
        self._animate_intro()
    
    def _setup_ui(self):
        # Animated background
        self.bg_canvas = AnimatedBackground(self)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Content frame
        content = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        content.place(relx=0.5, rely=0.5, anchor='center')
        
        # Title with glow effect
        self.title_label = tk.Label(content, text="SPACE FRACTIONS", 
                                   font=('Segoe UI', 48, 'bold'),
                                   fg=SpaceTheme.ACCENT_BLUE, bg=SpaceTheme.BG_DARK)
        self.title_label.pack(pady=20)
        
        # Subtitle
        tk.Label(content, text="Master the Art of Fractions", 
                font=('Segoe UI', 18), fg=SpaceTheme.ACCENT_PURPLE, bg=SpaceTheme.BG_DARK).pack(pady=10)
        
        # Progress bar
        self.progress_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        self.progress_frame.pack(pady=40, padx=100, fill='x')
        
        self.progress_bar = tk.Canvas(self.progress_frame, height=8, bg=SpaceTheme.BG_MEDIUM, highlightthickness=0)
        self.progress_bar.pack(fill='x')
        self.progress_fill = self.progress_bar.create_rectangle(0, 0, 0, 8, fill=SpaceTheme.ACCENT_BLUE, outline='')
        
        self.loading_label = tk.Label(content, text="Initializing...", 
                                     font=('Segoe UI', 12), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_DARK)
        self.loading_label.pack(pady=10)
        
        # Version info
        tk.Label(content, text="v1.0.0  |  Educational Game for Grade 6", 
                font=('Segoe UI', 10), fg=SpaceTheme.TEXT_MUTED, bg=SpaceTheme.BG_DARK).pack(pady=20)
    
    def _animate_intro(self):
        """Animate the loading progress."""
        messages = [
            "Initializing starfield...",
            "Loading fraction database...",
            "Calibrating space engines...",
            "Preparing mission control...",
            "Ready for launch!"
        ]
        
        def update_progress():
            if self.progress < 100:
                self.progress += 2
                bar_width = int((self.progress / 100) * 400)
                self.progress_bar.coords(self.progress_fill, 0, 0, bar_width, 8)
                
                msg_index = min(self.progress // 20, len(messages) - 1)
                self.loading_label.config(text=messages[msg_index])
                
                self.after(80, update_progress)
            else:
                self.after(500, self.on_complete)
        
        update_progress()


class MainMenuScene(tk.Frame):
    """Main menu scene with navigation buttons."""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg=SpaceTheme.BG_DARK)
        self.app = app
        self._setup_ui()
    
    def _setup_ui(self):
        # Animated background
        self.bg_canvas = AnimatedBackground(self)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Content frame
        content = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        content.place(relx=0.5, rely=0.5, anchor='center')
        
        # Title
        tk.Label(content, text="MISSION CONTROL", 
                font=('Segoe UI', 36, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=30)
        
        # User info
        user_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        user_frame.pack(pady=10)
        self.user_label = tk.Label(user_frame, text="", 
                                  font=('Segoe UI', 12), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_DARK)
        self.user_label.pack()
        
        # Buttons
        btn_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        btn_frame.pack(pady=30)
        
        buttons = [
            ("🚀  START MISSION", self.app.start_game, 'Accent.TButton'),
            ("📊  VIEW SCORES", self.app.show_scores, 'Space.TButton'),
            ("❓  HELP", self.app.show_help, 'Space.TButton'),
            ("🔧  ADMIN PANEL", self.app.show_admin, 'Space.TButton'),
            ("🚪  EXIT", self.app.quit_app, 'Danger.TButton'),
        ]
        
        for text, command, style in buttons:
            btn = ttk.Button(btn_frame, text=text, command=command, style=style, width=25)
            btn.pack(pady=8, padx=20, fill='x')
        
        # Version
        tk.Label(content, text="Space Fractions v1.0.0", 
                font=('Segoe UI', 9), fg=SpaceTheme.TEXT_MUTED, bg=SpaceTheme.BG_DARK).pack(pady=20)
    
    def update_user_display(self, user: User):
        """Update the displayed user info."""
        if isinstance(user, GuestUser):
            self.user_label.config(text="👤 Playing as Guest")
        else:
            self.user_label.config(text=f"👤 Commander {user.username}  |  High Score: {user.high_score}")


class PlayGameScene(tk.Frame):
    """Play game scene with fraction questions, timer, and score."""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg=SpaceTheme.BG_DARK)
        self.app = app
        self.game: Optional[Game] = None
        self.user: Optional[User] = None
        self.timer_job = None
        self._setup_ui()
    
    def _setup_ui(self):
        # Animated background
        self.bg_canvas = AnimatedBackground(self)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Top bar - score and timer
        top_bar = tk.Frame(self, bg=SpaceTheme.BG_MEDIUM, height=80)
        top_bar.pack(fill='x', padx=20, pady=20)
        top_bar.pack_propagate(False)
        
        # Score
        self.score_label = tk.Label(top_bar, text="SCORE: 0", 
                                   font=('Segoe UI', 20, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_MEDIUM)
        self.score_label.pack(side='left', padx=30, pady=10)
        
        # Progress
        self.progress_label = tk.Label(top_bar, text="Question 1/10", 
                                      font=('Segoe UI', 14), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_MEDIUM)
        self.progress_label.pack(side='left', padx=30, pady=10)
        
        # Timer
        self.timer_label = tk.Label(top_bar, text="⏱  60s", 
                                   font=('Segoe UI', 20, 'bold'), fg=SpaceTheme.ACCENT_GREEN, bg=SpaceTheme.BG_MEDIUM)
        self.timer_label.pack(side='right', padx=30, pady=10)
        
        # Pause button
        self.pause_btn = ttk.Button(top_bar, text="⏸ PAUSE", command=self.toggle_pause, style='Space.TButton')
        self.pause_btn.pack(side='right', padx=20, pady=10)
        
        # Question area
        question_frame = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        question_frame.pack(expand=True, fill='both', padx=50, pady=20)
        
        # Question prompt
        self.question_label = tk.Label(question_frame, text="", 
                                      font=('Segoe UI', 24), fg=SpaceTheme.TEXT_PRIMARY, bg=SpaceTheme.BG_DARK,
                                      wraplength=700, justify='center')
        self.question_label.pack(pady=40)
        
        # Options frame
        self.options_frame = tk.Frame(question_frame, bg=SpaceTheme.BG_DARK)
        self.options_frame.pack(pady=20)
        
        self.option_buttons = []
        for i in range(4):
            btn = tk.Button(self.options_frame, text="", 
                           font=('Segoe UI', 16, 'bold'), width=20, height=2,
                           bg=SpaceTheme.BG_MEDIUM, fg=SpaceTheme.TEXT_PRIMARY,
                           activebackground=SpaceTheme.BG_LIGHT, activeforeground=SpaceTheme.TEXT_PRIMARY,
                           relief='flat', bd=2, highlightthickness=2,
                           highlightbackground=SpaceTheme.BORDER, highlightcolor=SpaceTheme.ACCENT_BLUE,
                           command=lambda idx=i: self.select_answer(idx))
            btn.grid(row=i//2, column=i%2, padx=15, pady=15, sticky='nsew')
            self.option_buttons.append(btn)
        
        # Feedback label
        self.feedback_label = tk.Label(question_frame, text="", 
                                      font=('Segoe UI', 14), bg=SpaceTheme.BG_DARK)
        self.feedback_label.pack(pady=20)
        
        # Bottom controls
        bottom_frame = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        bottom_frame.pack(fill='x', padx=50, pady=20)
        
        self.next_btn = ttk.Button(bottom_frame, text="NEXT QUESTION →", command=self.next_question, 
                                  style='Accent.TButton', state='disabled')
        self.next_btn.pack(side='right', padx=10)
        
        ttk.Button(bottom_frame, text="← MAIN MENU", command=self.return_to_menu, 
                  style='Space.TButton').pack(side='left', padx=10)
    
    def start_game(self, game: Game, user: User):
        """Initialize and start a new game."""
        self.game = game
        self.user = user
        self.game.play()
        self.update_display()
        self.start_timer()
    
    def start_timer(self):
        """Start the game timer."""
        def tick():
            if self.game and self.game.is_playing:
                time_up = self.game.tick_timer()
                self.update_timer()
                if time_up:
                    self.end_game()
                else:
                    self.timer_job = self.after(1000, tick)
        
        self.timer_job = self.after(1000, tick)
    
    def update_timer(self):
        """Update timer display."""
        if self.game:
            time_left = max(0, self.game.time_remaining)
            color = SpaceTheme.ACCENT_RED if time_left <= 10 else SpaceTheme.ACCENT_GREEN
            self.timer_label.config(text=f"⏱  {time_left}s", fg=color)
    
    def update_display(self):
        """Update question display."""
        if not self.game:
            return
        
        q = self.game.current_question
        if q:
            self.question_label.config(text=q.prompt)
            self.progress_label.config(text=f"Question {self.game.current_question_index + 1}/{len(self.game.questions)}")
            
            for i, (btn, option) in enumerate(zip(self.option_buttons, q.options)):
                btn.config(text=option, state='normal', bg=SpaceTheme.BG_MEDIUM)
            
            self.feedback_label.config(text="")
            self.next_btn.config(state='disabled')
            self.score_label.config(text=f"SCORE: {self.game.score}")
        else:
            self.end_game()
    
    def select_answer(self, index: int):
        """Handle answer selection."""
        if not self.game or not self.game.is_playing:
            return
        
        q = self.game.current_question
        if not q:
            return
        
        is_correct = self.game.submit_answer(index)
        
        # Visual feedback
        for i, btn in enumerate(self.option_buttons):
            btn.config(state='disabled')
            if i == q.correct_answer_index:
                btn.config(bg=SpaceTheme.ACCENT_GREEN)
            elif i == index and not is_correct:
                btn.config(bg=SpaceTheme.ACCENT_RED)
        
        if is_correct:
            self.feedback_label.config(text="✓ Correct! " + q.explanation, fg=SpaceTheme.ACCENT_GREEN)
        else:
            self.feedback_label.config(text="✗ Incorrect. " + q.explanation, fg=SpaceTheme.ACCENT_RED)
        
        self.score_label.config(text=f"SCORE: {self.game.score}")
        self.next_btn.config(state='normal')
        
        if self.game.is_game_over:
            self.after(1500, self.end_game)
    
    def next_question(self):
        """Move to next question."""
        if self.game and not self.game.is_game_over:
            self.update_display()
    
    def toggle_pause(self):
        """Toggle pause state."""
        if not self.game:
            return
        
        if self.game.is_playing:
            self.game.pause()
            self.pause_btn.config(text="▶ RESUME")
            if self.timer_job:
                self.after_cancel(self.timer_job)
                self.timer_job = None
            self.feedback_label.config(text="⏸ Game Paused", fg=SpaceTheme.ACCENT_GOLD)
            for btn in self.option_buttons:
                btn.config(state='disabled')
        elif self.game.is_paused:
            self.game.resume()
            self.pause_btn.config(text="⏸ PAUSE")
            self.feedback_label.config(text="")
            self.start_timer()
            self.update_display()
    
    def end_game(self):
        """End the game and show results."""
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        
        if self.game:
            self.game.game_over()
            # Save score
            if self.user and not isinstance(self.user, GuestUser):
                self.app.db.save_score(
                    self.user.id, self.game.score, 
                    self.game.current_question_index, len(self.game.questions)
                )
                self.user.update_high_score(self.game.score)
                self.app.db.update_user_games_played(self.user.id, self.user.games_played)
        
        self.app.show_game_over(self.game.score if self.game else 0, 
                               len(self.game.questions) if self.game else 0,
                               self.game.current_question_index if self.game else 0)
    
    def return_to_menu(self):
        """Return to main menu."""
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.app.show_main_menu()


class GameOverScene(tk.Frame):
    """Game over scene with score feedback and leaderboard."""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg=SpaceTheme.BG_DARK)
        self.app = app
        self._setup_ui()
    
    def _setup_ui(self):
        # Animated background
        self.bg_canvas = AnimatedBackground(self)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Content
        content = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        content.place(relx=0.5, rely=0.5, anchor='center')
        
        # Title
        self.title_label = tk.Label(content, text="MISSION COMPLETE", 
                                   font=('Segoe UI', 36, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK)
        self.title_label.pack(pady=20)
        
        # Score display
        self.score_frame = tk.Frame(content, bg=SpaceTheme.BG_MEDIUM, padx=40, pady=30)
        self.score_frame.pack(pady=20)
        
        self.final_score_label = tk.Label(self.score_frame, text="", 
                                         font=('Segoe UI', 48, 'bold'), fg=SpaceTheme.ACCENT_GREEN, bg=SpaceTheme.BG_MEDIUM)
        self.final_score_label.pack()
        
        self.detail_label = tk.Label(self.score_frame, text="", 
                                    font=('Segoe UI', 14), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_MEDIUM)
        self.detail_label.pack(pady=10)
        
        # Feedback message
        self.feedback_label = tk.Label(content, text="", 
                                      font=('Segoe UI', 16), fg=SpaceTheme.TEXT_PRIMARY, bg=SpaceTheme.BG_DARK,
                                      wraplength=500, justify='center')
        self.feedback_label.pack(pady=20)
        
        # Leaderboard
        lb_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        lb_frame.pack(pady=20, fill='x')
        
        tk.Label(lb_frame, text="🏆 GALACTIC LEADERBOARD", 
                font=('Segoe UI', 16, 'bold'), fg=SpaceTheme.ACCENT_PURPLE, bg=SpaceTheme.BG_DARK).pack(pady=10)
        
        # Treeview for leaderboard
        columns = ('rank', 'name', 'score', 'accuracy')
        self.tree = ttk.Treeview(lb_frame, columns=columns, show='headings', height=5, style='Space.Treeview')
        self.tree.heading('rank', text='#')
        self.tree.heading('name', text='Commander')
        self.tree.heading('score', text='Score')
        self.tree.heading('accuracy', text='Accuracy')
        self.tree.column('rank', width=40, anchor='center')
        self.tree.column('name', width=150, anchor='center')
        self.tree.column('score', width=100, anchor='center')
        self.tree.column('accuracy', width=100, anchor='center')
        self.tree.pack(pady=10)
        
        # Buttons
        btn_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        btn_frame.pack(pady=30)
        
        ttk.Button(btn_frame, text="🔄 PLAY AGAIN", command=self.app.start_game, style='Accent.TButton').pack(side='left', padx=10)
        ttk.Button(btn_frame, text="🏠 MAIN MENU", command=self.app.show_main_menu, style='Space.TButton').pack(side='left', padx=10)
    
    def show_results(self, score: int, total_questions: int, answered: int):
        """Display game results."""
        self.final_score_label.config(text=f"{score}")
        accuracy = (answered / total_questions * 100) if total_questions > 0 else 0
        self.detail_label.config(text=f"Questions Answered: {answered}/{total_questions}  |  Accuracy: {accuracy:.0f}%")
        
        # Feedback based on performance
        if score >= 80:
            self.feedback_label.config(text="🌟 OUTSTANDING! You're a Fraction Master!", fg=SpaceTheme.ACCENT_GOLD)
        elif score >= 50:
            self.feedback_label.config(text="🚀 GREAT JOB! Keep exploring the fraction galaxy!", fg=SpaceTheme.ACCENT_GREEN)
        elif score >= 20:
            self.feedback_label.config(text="⭐ GOOD EFFORT! Practice makes perfect!", fg=SpaceTheme.ACCENT_BLUE)
        else:
            self.feedback_label.config(text="💫 KEEP TRAINING! Every astronaut starts somewhere!", fg=SpaceTheme.ACCENT_PURPLE)
        
        # Load leaderboard
        self.load_leaderboard()
    
    def load_leaderboard(self):
        """Load and display leaderboard."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        leaderboard = self.app.db.get_leaderboard(10)
        for i, entry in enumerate(leaderboard, 1):
            accuracy = (entry['questions_answered'] / entry['total_questions'] * 100) if entry['total_questions'] > 0 else 0
            self.tree.insert('', 'end', values=(i, entry['username'], entry['score'], f"{accuracy:.0f}%"))


class AdminScene(tk.Frame):
    """Admin question manager scene with CRUD operations."""
    
    def __init__(self, parent, app):
        super().__init__(parent, bg=SpaceTheme.BG_DARK)
        self.app = app
        self.admin: Optional[Admin] = None
        self.selected_question_id: Optional[str] = None
        self._setup_ui()
    
    def _setup_ui(self):
        # Background
        self.bg_canvas = AnimatedBackground(self)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Header
        header = tk.Frame(self, bg=SpaceTheme.BG_MEDIUM, height=80)
        header.pack(fill='x', padx=20, pady=20)
        header.pack_propagate(False)
        
        tk.Label(header, text="🔧 ADMIN PANEL - QUESTION MANAGER", 
                font=('Segoe UI', 24, 'bold'), fg=SpaceTheme.ACCENT_PURPLE, bg=SpaceTheme.BG_MEDIUM).pack(side='left', padx=30, pady=10)
        
        ttk.Button(header, text="← MAIN MENU", command=self.app.show_main_menu, style='Space.TButton').pack(side='right', padx=20, pady=10)
        
        # Main content area
        content = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        content.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Left panel - Question list
        left_frame = tk.Frame(content, bg=SpaceTheme.BG_DARK)
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        tk.Label(left_frame, text="📋 QUESTION DATABASE", 
                font=('Segoe UI', 14, 'bold'), fg=SpaceTheme.ACCENT_BLUE, bg=SpaceTheme.BG_DARK).pack(anchor='w', pady=(0, 10))
        
        # Treeview for questions
        columns = ('id', 'prompt', 'answer')
        self.tree = ttk.Treeview(left_frame, columns=columns, show='headings', height=15, style='Space.Treeview')
        self.tree.heading('id', text='ID')
        self.tree.heading('prompt', text='Question')
        self.tree.heading('answer', text='Correct Answer')
        self.tree.column('id', width=55, anchor='center')
        self.tree.column('prompt', width=310, anchor='w')
        self.tree.column('answer', width=105, anchor='center')
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_question_select)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(left_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        
        # List buttons
        list_btn_frame = tk.Frame(left_frame, bg=SpaceTheme.BG_DARK)
        list_btn_frame.pack(fill='x', pady=10)
        
        ttk.Button(list_btn_frame, text="➕ ADD NEW", command=self.add_question, style='Success.TButton').pack(side='left', padx=5)
        ttk.Button(list_btn_frame, text="✏️ EDIT", command=self.edit_question, style='Space.TButton').pack(side='left', padx=5)
        ttk.Button(list_btn_frame, text="🗑️ DELETE", command=self.delete_question, style='Danger.TButton').pack(side='left', padx=5)
        ttk.Button(list_btn_frame, text="🔄 REFRESH", command=self.load_questions, style='Space.TButton').pack(side='right', padx=5)
        
        # Right panel - Question editor
        right_frame = tk.Frame(content, bg=SpaceTheme.BG_MEDIUM, padx=16, pady=16)
        right_frame.pack(side='right', fill='y', padx=(10, 0))
        right_frame.configure(width=430)
        right_frame.pack_propagate(False)
        
        tk.Label(right_frame, text="✏️ QUESTION EDITOR", 
                font=('Segoe UI', 13, 'bold'), fg=SpaceTheme.ACCENT_PURPLE, bg=SpaceTheme.BG_MEDIUM).pack(anchor='w', pady=(0, 14))
        
        # Form fields
        self.form_vars = {}
        fields = [
            ('id', 'Question ID', True),
            ('prompt', 'Question Prompt', False),
            ('option_0', 'Option A', False),
            ('option_1', 'Option B', False),
            ('option_2', 'Option C', False),
            ('option_3', 'Option D', False),
            ('correct_index', 'Correct (0-3)', False),
            ('explanation', 'Explanation', False),
        ]
        
        for field_id, label, readonly in fields:
            frame = tk.Frame(right_frame, bg=SpaceTheme.BG_MEDIUM)
            frame.pack(fill='x', pady=4)
            tk.Label(frame, text=label, font=('Segoe UI', 9), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_MEDIUM, width=15, anchor='w').pack(side='left')
            if field_id == 'explanation':
                entry = tk.Text(frame, height=3, width=26, bg=SpaceTheme.BG_LIGHT, fg=SpaceTheme.TEXT_PRIMARY, 
                               insertbackground=SpaceTheme.TEXT_PRIMARY, relief='flat', font=('Segoe UI', 9))
                entry.pack(side='left', fill='x', expand=True)
                self.form_vars[field_id] = entry
            else:
                var = tk.StringVar()
                entry = ttk.Entry(frame, textvariable=var, style='Space.TEntry', width=26)
                entry.pack(side='left', fill='x', expand=True)
                self.form_vars[field_id] = var
            if readonly:
                entry.config(state='readonly')
        
        # Save button
        ttk.Button(right_frame, text="💾 SAVE QUESTION", command=self.save_question, style='Accent.TButton').pack(fill='x', pady=(14, 8))
        
        # Clear form button
        ttk.Button(right_frame, text="🧹 CLEAR FORM", command=self.clear_form, style='Space.TButton').pack(fill='x')
        self.load_questions()
    
    def set_admin(self, admin: Admin):
        """Set the admin user and load questions."""
        self.admin = admin
        self.load_questions()
    
    def load_questions(self):
        """Load questions from database into treeview."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        questions = self.admin.get_all_questions() if self.admin else self.app.db.get_all_questions()
        for q in questions:
            correct_answer = q.options[q.correct_answer_index] if q.options else ""
            self.tree.insert('', 'end', values=(q.id, q.prompt[:52] + "..." if len(q.prompt) > 52 else q.prompt, correct_answer))
    
    def on_question_select(self, event):
        """Handle question selection in treeview."""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            question_id = item['values'][0]
            self.load_question_to_form(question_id)
    
    def load_question_to_form(self, question_id: str):
        """Load question data into form."""
        if not self.admin:
            return
        question = self.admin.get_question(question_id)
        if question:
            self.selected_question_id = question.id
            self.form_vars['id'].set(question.id)
            self.form_vars['prompt'].set(question.prompt)
            for i in range(4):
                self.form_vars[f'option_{i}'].set(question.options[i] if i < len(question.options) else "")
            self.form_vars['correct_index'].set(str(question.correct_answer_index))
            self.form_vars['explanation'].delete('1.0', 'end')
            self.form_vars['explanation'].insert('1.0', question.explanation)
    
    def clear_form(self):
        """Clear the form."""
        self.selected_question_id = None
        for var in self.form_vars.values():
            if isinstance(var, tk.StringVar):
                var.set("")
            elif isinstance(var, tk.Text):
                var.delete('1.0', 'end')
        self.form_vars['id'].set("")  # ID will be auto-generated
    
    def add_question(self):
        """Prepare form for adding new question."""
        self.clear_form()
        import uuid
        self.form_vars['id'].set(str(uuid.uuid4())[:8])
        self.form_vars['prompt'].set("New fraction question?")
        for i in range(4):
            self.form_vars[f'option_{i}'].set(f"Option {chr(65+i)}")
        self.form_vars['correct_index'].set("0")
    
    def edit_question(self):
        """Edit selected question (just loads it to form)."""
        if not self.selected_question_id:
            messagebox.showwarning("No Selection", "Please select a question to edit.")
            return
        # Already loaded on select
    
    def delete_question(self):
        """Delete selected question."""
        if not self.selected_question_id:
            messagebox.showwarning("No Selection", "Please select a question to delete.")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Delete question {self.selected_question_id}?"):
            if self.admin and self.admin.remove_question(self.selected_question_id):
                self.load_questions()
                self.clear_form()
                messagebox.showinfo("Success", "Question deleted.")
            else:
                messagebox.showerror("Error", "Failed to delete question.")
    
    def save_question(self):
        """Save question from form."""
        try:
            question_id = self.form_vars['id'].get().strip()
            prompt = self.form_vars['prompt'].get().strip()
            options = [self.form_vars[f'option_{i}'].get().strip() for i in range(4)]
            correct_index = int(self.form_vars['correct_index'].get())
            explanation = self.form_vars['explanation'].get('1.0', 'end-1c').strip()
            
            if not all([question_id, prompt]) or not all(options):
                messagebox.showerror("Error", "All fields are required.")
                return
            
            if not 0 <= correct_index <= 3:
                messagebox.showerror("Error", "Correct answer must be 0-3.")
                return
            
            question = Question(
                id=question_id,
                prompt=prompt,
                options=options,
                correct_answer_index=correct_index,
                explanation=explanation
            )
            
            if self.admin:
                if self.selected_question_id and self.selected_question_id == question_id:
                    # Update existing
                    if self.admin.update_question(question):
                        messagebox.showinfo("Success", "Question updated.")
                    else:
                        messagebox.showerror("Error", "Failed to update question.")
                else:
                    # Add new
                    if self.admin.add_question(question):
                        messagebox.showinfo("Success", "Question added.")
                    else:
                        messagebox.showerror("Error", "Failed to add question (ID may exist).")
                
                self.load_questions()
                self.clear_form()
        except ValueError:
            messagebox.showerror("Error", "Correct answer must be a number 0-3.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")


class HelpDialog(tk.Toplevel):
    """Help dialog with game instructions."""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Space Fractions - Help")
        self.geometry("600x500")
        self.configure(bg=SpaceTheme.BG_DARK)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self._setup_ui()
    
    def _setup_ui(self):
        # Title
        tk.Label(self, text="🚀 SPACE FRACTIONS - MISSION GUIDE", 
                font=('Segoe UI', 18, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=20)
        
        # Content
        content = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        content.pack(fill='both', expand=True, padx=30, pady=10)
        
        help_text = """
OBJECTIVE:
Master fraction operations to navigate through the galaxy!
Answer 10 fraction questions correctly to complete your mission.

GAMEPLAY:
• Each question has 4 multiple-choice options
• Click an option to select your answer
• Correct answers earn 10 points
• You have 60 seconds to complete all questions
• Use PAUSE/RESUME if you need a break

FRACTION TOPICS COVERED:
• Addition & Subtraction of Fractions
• Equivalent Fractions
• Comparing Fractions
• Simplifying Fractions
• Multiplication of Fractions
• Converting Decimals to Fractions
• Word Problems

CONTROLS:
• Click options to answer
• PAUSE/RESUME button to pause timer
• NEXT QUESTION to continue after answering
• MAIN MENU to return anytime

SCORING:
• +10 points per correct answer
• Maximum score: 100 points
• High scores saved to leaderboard
• Accuracy percentage tracked

ADMIN PANEL:
• Access with admin/admin123
• Add, edit, delete fraction questions
• Changes persist in database

TIPS:
• Find common denominators for addition/subtraction
• Simplify fractions to lowest terms
• Cross-multiply to compare fractions
• Practice makes perfect!
        """
        
        text_widget = tk.Text(content, bg=SpaceTheme.BG_MEDIUM, fg=SpaceTheme.TEXT_PRIMARY,
                             font=('Segoe UI', 11), wrap='word', relief='flat', padx=20, pady=20)
        text_widget.pack(fill='both', expand=True)
        text_widget.insert('1.0', help_text)
        text_widget.config(state='disabled')
        
        # Close button
        ttk.Button(self, text="GOT IT!", command=self.destroy, style='Accent.TButton').pack(pady=20)


class LoginDialog(tk.Toplevel):
    """Login dialog for user/admin authentication."""
    
    def __init__(self, parent, title: str, on_success: Callable[[User], None], is_admin: bool = False):
        super().__init__(parent)
        self.title(title)
        self.geometry("400x350")
        self.configure(bg=SpaceTheme.BG_DARK)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.on_success = on_success
        self.is_admin = is_admin
        self.db = Database()
        self._setup_ui()
    
    def _setup_ui(self):
        tk.Label(self, text="🔐 " + ("ADMIN LOGIN" if self.is_admin else "COMMANDER LOGIN"), 
                font=('Segoe UI', 18, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=20)
        
        form = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        form.pack(padx=40, pady=10)
        
        # Username
        tk.Label(form, text="Username:", font=('Segoe UI', 11), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_DARK).grid(row=0, column=0, sticky='w', pady=10)
        self.username_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.username_var, style='Space.TEntry', width=25).grid(row=0, column=1, pady=10)
        
        # Password
        tk.Label(form, text="Password:", font=('Segoe UI', 11), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_DARK).grid(row=1, column=0, sticky='w', pady=10)
        self.password_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.password_var, style='Space.TEntry', width=25, show='●').grid(row=1, column=1, pady=10)
        
        # Buttons
        btn_frame = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="LOGIN", command=self.attempt_login, style='Accent.TButton').pack(side='left', padx=10)
        ttk.Button(btn_frame, text="CANCEL", command=self.destroy, style='Space.TButton').pack(side='left', padx=10)
        
        # Guest option for user login
        if not self.is_admin:
            ttk.Button(self, text="PLAY AS GUEST", command=self.play_as_guest, style='Space.TButton').pack(pady=10)
        
        # Default credentials hint
        hint = "Default Admin: admin / admin123" if self.is_admin else "Create account or play as Guest"
        tk.Label(self, text=hint, font=('Segoe UI', 9), fg=SpaceTheme.TEXT_MUTED, bg=SpaceTheme.BG_DARK).pack(pady=5)
    
    def attempt_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password.")
            return
        
        if self.is_admin:
            admin = self.db.get_admin(username)
            if admin and admin.authenticate(password):
                self.on_success(admin)
                self.destroy()
            else:
                messagebox.showerror("Error", "Invalid admin credentials.")
        else:
            user = self.db.get_user(username)
            if user and user.authenticate(password):
                user.set_database(self.db)
                self.on_success(user)
                self.destroy()
            else:
                messagebox.showerror("Error", "Invalid credentials. Try Guest or create account.")
    
    def play_as_guest(self):
        guest = GuestUser()
        guest.set_database(self.db)
        self.on_success(guest)
        self.destroy()


class RegisterDialog(tk.Toplevel):
    """User registration dialog."""
    
    def __init__(self, parent, on_success: Callable[[User], None]):
        super().__init__(parent)
        self.title("Create Commander Profile")
        self.geometry("400x400")
        self.configure(bg=SpaceTheme.BG_DARK)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.on_success = on_success
        self.db = Database()
        self._setup_ui()
    
    def _setup_ui(self):
        tk.Label(self, text="👤 CREATE COMMANDER PROFILE", 
                font=('Segoe UI', 18, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=20)
        
        form = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        form.pack(padx=40, pady=10)
        
        fields = [
            ('username', 'Username'),
            ('email', 'Email (optional)'),
            ('password', 'Password'),
            ('confirm', 'Confirm Password'),
        ]
        
        self.vars = {}
        for i, (field_id, label) in enumerate(fields):
            tk.Label(form, text=label + ":", font=('Segoe UI', 11), fg=SpaceTheme.TEXT_SECONDARY, bg=SpaceTheme.BG_DARK).grid(row=i, column=0, sticky='w', pady=10)
            var = tk.StringVar()
            show = '●' if 'password' in field_id else ''
            ttk.Entry(form, textvariable=var, style='Space.TEntry', width=25, show=show).grid(row=i, column=1, pady=10)
            self.vars[field_id] = var
        
        btn_frame = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="REGISTER", command=self.register, style='Success.TButton').pack(side='left', padx=10)
        ttk.Button(btn_frame, text="CANCEL", command=self.destroy, style='Space.TButton').pack(side='left', padx=10)
    
    def register(self):
        username = self.vars['username'].get().strip()
        email = self.vars['email'].get().strip()
        password = self.vars['password'].get()
        confirm = self.vars['confirm'].get()
        
        if not username or not password:
            messagebox.showerror("Error", "Username and password are required.")
            return
        
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match.")
            return
        
        if self.db.get_user(username):
            messagebox.showerror("Error", "Username already exists.")
            return
        
        user = User.create_user(username, password, email, self.db)
        if user:
            self.on_success(user)
            self.destroy()
        else:
            messagebox.showerror("Error", "Registration failed.")


class ScoresDialog(tk.Toplevel):
    """Scores and leaderboard dialog."""
    
    def __init__(self, parent, db: Database, current_user: Optional[User] = None):
        super().__init__(parent)
        self.title("Galactic Leaderboard")
        self.geometry("700x500")
        self.configure(bg=SpaceTheme.BG_DARK)
        self.db = db
        self.current_user = current_user
        self._setup_ui()
    
    def _setup_ui(self):
        tk.Label(self, text="🏆 GALACTIC LEADERBOARD", 
                font=('Segoe UI', 20, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=20)
        
        # Notebook for tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Global leaderboard tab
        global_frame = tk.Frame(notebook, bg=SpaceTheme.BG_DARK)
        notebook.add(global_frame, text="🌍 Global")
        
        columns = ('rank', 'name', 'score', 'answered', 'total', 'accuracy', 'date')
        self.global_tree = ttk.Treeview(global_frame, columns=columns, show='headings', style='Space.Treeview')
        for col in columns:
            self.global_tree.heading(col, text=col.capitalize())
        self.global_tree.column('rank', width=50, anchor='center')
        self.global_tree.column('name', width=150, anchor='center')
        self.global_tree.column('score', width=80, anchor='center')
        self.global_tree.column('answered', width=80, anchor='center')
        self.global_tree.column('total', width=80, anchor='center')
        self.global_tree.column('accuracy', width=80, anchor='center')
        self.global_tree.column('date', width=150, anchor='center')
        self.global_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        # User history tab (if logged in)
        if self.current_user and not isinstance(self.current_user, GuestUser):
            user_frame = tk.Frame(notebook, bg=SpaceTheme.BG_DARK)
            notebook.add(user_frame, text="📜 My History")
            
            self.user_tree = ttk.Treeview(user_frame, columns=columns[1:], show='headings', style='Space.Treeview')
            for col in columns[1:]:
                self.user_tree.heading(col, text=col.capitalize())
            self.user_tree.column('name', width=150, anchor='center')
            self.user_tree.column('score', width=80, anchor='center')
            self.user_tree.column('answered', width=80, anchor='center')
            self.user_tree.column('total', width=80, anchor='center')
            self.user_tree.column('accuracy', width=80, anchor='center')
            self.user_tree.column('date', width=150, anchor='center')
            self.user_tree.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Close button
        ttk.Button(self, text="CLOSE", command=self.destroy, style='Space.TButton').pack(pady=10)
        
        self.load_data()
    
    def load_data(self):
        # Global leaderboard
        for item in self.global_tree.get_children():
            self.global_tree.delete(item)
        
        leaderboard = self.db.get_leaderboard(20)
        for i, entry in enumerate(leaderboard, 1):
            accuracy = (entry['questions_answered'] / entry['total_questions'] * 100) if entry['total_questions'] > 0 else 0
            self.global_tree.insert('', 'end', values=(
                i, entry['username'], entry['score'], 
                entry['questions_answered'], entry['total_questions'],
                f"{accuracy:.0f}%", entry['timestamp']
            ))
        
        # User history
        if self.current_user and not isinstance(self.current_user, GuestUser) and hasattr(self, 'user_tree'):
            for item in self.user_tree.get_children():
                self.user_tree.delete(item)
            
            scores = self.db.get_user_scores(self.current_user.id, 20)
            for entry in scores:
                accuracy = (entry['questions_answered'] / entry['total_questions'] * 100) if entry['total_questions'] > 0 else 0
                self.user_tree.insert('', 'end', values=(
                    self.current_user.username, entry['score'],
                    entry['questions_answered'], entry['total_questions'],
                    f"{accuracy:.0f}%", entry['timestamp']
                ))


class MainWindow(tk.Tk):
    """Main application window with scene management."""
    
    def __init__(self):
        super().__init__()
        self.title("Space Fractions - Educational Game")
        self.geometry("900x700")
        self.minsize(800, 600)
        self.configure(bg=SpaceTheme.BG_DARK)
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 450
        y = (self.winfo_screenheight() // 2) - 350
        self.geometry(f"+{x}+{y}")
        
        # Initialize theme
        SpaceTheme.configure_style()
        
        # Database
        self.db = Database()
        
        # Current user
        self.current_user: Optional[User] = None
        
        # Scene container
        self.container = tk.Frame(self, bg=SpaceTheme.BG_DARK)
        self.container.pack(fill='both', expand=True)
        
        # Scenes
        self.scenes = {}
        self.current_scene = None
        
        # Initialize scenes
        self._init_scenes()
        
        # Show intro
        self.show_intro()
    
    def _init_scenes(self):
        """Initialize all scenes."""
        self.scenes['intro'] = IntroScene(self.container, self.show_main_menu)
        self.scenes['menu'] = MainMenuScene(self.container, self)
        self.scenes['play'] = PlayGameScene(self.container, self)
        self.scenes['gameover'] = GameOverScene(self.container, self)
        self.scenes['admin'] = AdminScene(self.container, self)
    
    def show_scene(self, scene_name: str):
        """Switch to a scene."""
        if self.current_scene:
            self.current_scene.pack_forget()
        
        self.current_scene = self.scenes[scene_name]
        self.current_scene.pack(fill='both', expand=True)
    
    def show_intro(self):
        """Show intro animation."""
        self.show_scene('intro')
    
    def show_main_menu(self):
        """Show main menu."""
        if self.current_user:
            self.scenes['menu'].update_user_display(self.current_user)
        self.show_scene('menu')
    
    def start_game(self):
        """Start a new game."""
        if not self.current_user:
            self.prompt_login()
            return
        
        game = Game(id="game1", questions=Question.get_default_questions())
        self.scenes['play'].start_game(game, self.current_user)
        self.show_scene('play')
    
    def prompt_login(self):
        """Prompt user to login or register."""
        dialog = tk.Toplevel(self)
        dialog.title("Login Required")
        dialog.geometry("400x250")
        dialog.configure(bg=SpaceTheme.BG_DARK)
        dialog.transient(self)
        dialog.grab_set()
        
        tk.Label(dialog, text="🚀 LOGIN TO START MISSION", 
                font=('Segoe UI', 16, 'bold'), fg=SpaceTheme.ACCENT_GOLD, bg=SpaceTheme.BG_DARK).pack(pady=20)
        
        btn_frame = tk.Frame(dialog, bg=SpaceTheme.BG_DARK)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="LOGIN", command=lambda: [dialog.destroy(), self.show_login()], style='Accent.TButton').pack(side='left', padx=10)
        ttk.Button(btn_frame, text="REGISTER", command=lambda: [dialog.destroy(), self.show_register()], style='Space.TButton').pack(side='left', padx=10)
        ttk.Button(btn_frame, text="GUEST", command=lambda: [dialog.destroy(), self.play_as_guest()], style='Space.TButton').pack(side='left', padx=10)
    
    def show_login(self):
        """Show login dialog."""
        LoginDialog(self, "Commander Login", self.on_login_success)
    
    def show_register(self):
        """Show registration dialog."""
        RegisterDialog(self, self.on_login_success)
    
    def on_login_success(self, user: User):
        """Handle successful login."""
        self.current_user = user
        self.show_main_menu()
    
    def play_as_guest(self):
        """Play as guest user."""
        guest = GuestUser()
        guest.set_database(self.db)
        self.current_user = guest
        self.show_main_menu()
    
    def show_scores(self):
        """Show scores dialog."""
        ScoresDialog(self, self.db, self.current_user)
    
    def show_help(self):
        """Show help dialog."""
        HelpDialog(self)
    
    def show_admin(self):
        """Show admin login then admin panel."""
        LoginDialog(self, "Admin Login", self.on_admin_login, is_admin=True)
    
    def on_admin_login(self, admin: Admin):
        """Handle successful admin login."""
        admin.set_database(self.db)
        self.scenes['admin'].set_admin(admin)
        self.show_scene('admin')
    
    def show_game_over(self, score: int, total: int, answered: int):
        """Show game over scene."""
        self.scenes['gameover'].show_results(score, total, answered)
        self.show_scene('gameover')
    
    def quit_app(self):
        """Quit the application."""
        self.quit()


def main():
    """Entry point for the application."""
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()