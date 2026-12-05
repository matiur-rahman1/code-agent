# Space Fractions Desktop Application

A polished, space-themed educational desktop application for teaching fraction concepts to 6th-grade students. Built with Python's standard library (`tkinter` + `sqlite3`) - **zero third-party dependencies required**.

## 🚀 Features

- **Interactive Fraction Game**: 10 challenging fraction questions with multiple-choice answers
- **Space-Themed GUI**: Animated starfield background, polished UI with custom styling
- **Game State Machine**: Playing → Paused → GameOver with proper transitions
- **Timer & Scoring**: 60-second countdown, 10 points per correct answer
- **User Authentication**: Login/Register with SQLite persistence, Guest mode
- **Leaderboard**: Global high scores with accuracy tracking
- **Admin Panel**: Full CRUD question management (Create, Read, Update, Delete)
- **SQLite Persistence**: Questions, users, admins, and game scores saved locally
- **Comprehensive Test Suite**: Unit tests covering all domain logic

## 🏗️ Architecture

The application follows the **Development View** and **Component View** from the UML specification:

```
┌─────────────────────────────────────────────────────────────┐
│                      Space Fractions App                     │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│   game/     │   user/     │   admin/    │     storage/      │
├─────────────┼─────────────┼─────────────┼───────────────────┤
│ Game        │ User        │ Admin       │ Database          │
│ Question    │ GuestUser   │             │                   │
│ GameState   │             │             │                   │
│ Playing     │             │             │                   │
│ Paused      │             │             │                   │
│ GameOver    │             │             │                   │
└─────────────┴─────────────┴─────────────┴───────────────────┘
                              │
                              ▼
                       ┌─────────────┐
                       │    ui/      │
                       │ MainWindow  │
                       │ Scenes:     │
                       │ - Intro     │
                       │ - Menu      │
                       │ - Play      │
                       │ - GameOver  │
                       │ - Admin     │
                       └─────────────┘
```

### Package Mapping (from Package Diagram)

| Package | Module | Classes | UML Element |
|---------|--------|---------|-------------|
| `game` | `game.py` | `Game`, `GameState`, `Playing`, `Paused`, `GameOver` | GameComponent |
| `game` | `question.py` | `Question` | QuestionComponent |
| `user` | `user.py` | `User`, `GuestUser` | UserComponent |
| `admin` | `admin.py` | `Admin` | AdminComponent |
| `storage` | `database.py` | `Database` | QuestionContainer, UserContainer, AdminContainer |
| `ui` | `main_window.py` | `MainWindow`, Scenes | GameContainer (UI) |

### State Machine (from State Diagram)

```
[*] → Playing → Paused → Playing → GameOver
              ↑_________|
              |_________|
```

Transitions:
- `Playing → Paused`: `pause()`
- `Paused → Playing`: `resume()`
- `Playing → GameOver`: `gameOver()` (time up or all questions answered)

### Sequence Flows (from Sequence Diagrams)

**Play Game Flow:**
```
User → Game.play() → Question.getPrompt() → User (display)
User → Game.submitAnswer() → Question.checkAnswer() → User (result)
```

**Admin Update Flow:**
```
Admin → Question.update() → Admin (success)
```

## 📦 Installation & Running

### Prerequisites
- Python 3.8+ (standard library only)

### Run Locally
```bash
# Clone and run directly - no pip install needed!
python main.py
```

### Run with Docker
```bash
# Build image
docker build -t space-fractions .

# Run (requires X11 forwarding for GUI)
docker run -it --rm \
  -e DISPLAY=$DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  space-fractions

# Or run tests headless
docker run --rm space-fractions python -m unittest discover -s tests -v
```

### Run Tests
```bash
# Using built-in unittest (no pytest needed)
python -m unittest discover -s tests -v
```

## 🎮 How to Play

1. **Launch**: Run `python main.py` - watch the intro animation
2. **Login**: Create a commander profile, login, or play as Guest
3. **Main Menu**: Choose "START MISSION" to begin
4. **Gameplay**: 
   - Answer 10 fraction questions in 60 seconds
   - Click options to select answers
   - Use PAUSE/RESUME if needed
   - Earn 10 points per correct answer
5. **Results**: View score, accuracy, and leaderboard
6. **Admin**: Login as `admin` / `admin123` to manage questions

## 🧪 Test Coverage

The test suite (`tests/test_space_fractions.py`) covers:

| Test Category | Coverage |
|---------------|----------|
| Domain Logic | Question creation, answer validation, fraction math |
| State Machine | Playing→Paused→Playing→GameOver transitions |
| Fraction Validation | Answer checking, correct answer retrieval |
| Admin CRUD | Create, Read, Update, Delete questions |
| SQLite Persistence | Save/load questions, users, scores, leaderboard |
| User Auth | Login, registration, high score tracking |

Run tests:
```bash
python -m unittest discover -s tests -v
```

## 📁 Project Structure

```
space-fractions/
├── main.py                 # Entry point
├── requirements.txt        # Zero runtime deps documented
├── Dockerfile              # Container specification
├── README.md               # This file
├── game/
│   ├── __init__.py
│   ├── game.py             # Game, GameState, Playing, Paused, GameOver
│   └── question.py         # Question, default questions, generators
├── user/
│   ├── __init__.py
│   └── user.py             # User, GuestUser, authentication
├── admin/
│   ├── __init__.py
│   └── admin.py            # Admin, question CRUD
├── storage/
│   ├── __init__.py
│   └── database.py         # SQLite persistence (all entities)
├── ui/
│   ├── __init__.py
│   └── main_window.py      # MainWindow, all scenes (Intro, Menu, Play, GameOver, Admin)
└── tests/
    ├── __init__.py
    └── test_space_fractions.py  # Comprehensive test suite
```

## 🔧 Architecture Traceability

| Requirement | Component | Implementation |
|-------------|-----------|----------------|
| FR-1: Play Game | GameComponent | `game/game.py` - `Game.play()`, state machine |
| FR-2: View Score | UserComponent | `user/user.py` - `User.view_score()` |
| FR-3: Update Questions | AdminComponent | `admin/admin.py` - `Admin.update_questions()` CRUD |
| ASR-1: Data Durability | QuestionComponent | `storage/database.py` - SQLite persistence |
| NFR-1: Performance | GameComponent | Efficient state transitions, timer tick |
| State Diagram | Game | `Playing`, `Paused`, `GameOver` classes |
| Use Cases | All | `ui/main_window.py` scenes map to use cases |

## 🎨 UI Scenes (from Scenario View)

1. **Intro Scene** - Animated banner with loading progress
2. **Main Menu** - Mission control with navigation
3. **Play Game** - Question display, options, timer, score, pause
4. **Pause Overlay** - Inline pause/resume in play scene
5. **Game Over** - Score feedback, leaderboard, play again
6. **Admin Panel** - Question list + editor with full CRUD
7. **Help Dialog** - Game instructions
8. **Login/Register** - Authentication dialogs
9. **Scores Dialog** - Leaderboard tabs (Global/My History)

## 🛡️ Security Notes

- Passwords stored as plain text in this educational demo
- Production use should implement bcrypt/argon2 hashing
- SQLite database stored locally (`space_fractions.db`)
- Admin default credentials: `admin` / `admin123`

## 📄 License

Educational project - freely usable for learning purposes.

---

**Built with ❤️ using Python Standard Library Only**