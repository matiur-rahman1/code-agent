# Space Fractions Code Agent (Simplified Claude-Code Implementation)

A standalone **Windows Desktop Code Agent (`.exe`)** inspired by open-source Claude Code mechanisms (`claw-code`, `how-claude-code-works`, `claude-code`), powered by the **DeepSeek official API** (with a hard `< $1.00` token-budget guard).

Given `Architecture_Documentation.md` and `Architecture_View.md` (11 PlantUML UML views), the agent:
1. **Preprocesses** both architectural documents into a compact, structured JSON specification (`preprocessed_architecture.json`).
2. **Runs an autonomous multi-turn tool-use loop** (`list_dir`, `read_file`, `write_file`, `edit_file`, `run_command`, `task_complete`) strictly sandboxed to the user-assigned output directory.
3. **Generates a runnable Desktop Application Game with native UI** (*Space Fractions* — **desktop app, not web-based**), including full source code (`game/`, `user/`, `admin/`, `storage/`, `ui/`, `main.py`), `requirements.txt`, `Dockerfile`, `README.md`, and automated `unittest` test cases.
4. **Self-verifies and repairs** by running `python -m unittest discover -s tests -v` via `run_command` before completing.

---

## Architecture Overview

```text
Architecture_Documentation.md + Architecture_View.md (11 PlantUML UML diagrams)
                         │
                         ▼
         [1] Structured JSON Preprocessor (agent_core/preprocessor.py)
                         │
                         ▼
         [2] Claude-Code Tool-Use Loop (agent_core/agent.py)
             ├── DeepSeek Official API Client + Live Token/Cost Guard (< $1.00)
             └── Sandboxed Workspace Tools:
                 • list_dir / read_file / write_file / edit_file
                 • run_command (runs unittest verification)
                 • task_complete
                         │
                         ▼
         [3] Generated Output Directory (Space Fractions Desktop App)
             ├── main.py (Desktop GUI Entrypoint)
             ├── game/   (Game, Question, Playing/Paused/GameOver state machine)
             ├── user/   (User profile & scoring)
             ├── admin/  (Admin Question Manager CRUD)
             ├── storage/(SQLite persistence)
             ├── ui/     (Space-themed Tkinter Desktop UI)
             ├── tests/  (Automated unittest suite)
             ├── requirements.txt, Dockerfile, README.md
             └── preprocessed_architecture.json
```

---

## Research Mapping: Open-Source Claude Code Mechanisms

This project studies and implements the core engineering mechanisms of [`anthropics/claude-code`](https://github.com/anthropics/claude-code), [`how-claude-code-works`](https://github.com/Windy3f3f3f3f/how-claude-code-works), and [`claw-code`](https://github.com/ultraworkers/claw-code) in a lightweight, zero-dependency Python architecture:

| Claude Code Mechanism | Reference Concept | Our Implementation |
|---|---|---|
| **Agentic Tool-Use Loop (ReAct)** | Iterative `model -> tool_call -> tool_result -> model` loop until explicit completion | `agent_core/agent.py` (`CodeAgent.run`) with `TOOL_SCHEMAS` and `task_complete` termination |
| **Structured Input Preprocessing** | Compact structured context injection to reduce prompt bloat and cost | `agent_core/preprocessor.py` — parses `Architecture_Documentation.md` + 13 PlantUML views into `preprocessed_architecture.json` |
| **Sandboxed Workspace Tools** | Constrained file/shell tools preventing unsafe escapes outside the project root | `agent_core/tools.py` (`WorkspaceTools`: `list_dir`, `read_file`, `write_file`, `edit_file`, `run_command`) with strict `_safe_path` traversal guards |
| **Context Window Compaction** | Trimming older verbose tool outputs while preserving system prompt & recent turns | `agent_core/agent.py` (`CodeAgent._compact_messages`) keeps token cost strictly `< $1.00` |
| **Test-Driven Self-Repair** | Running automated tests via shell tool and iteratively patching failures | `run_command("python -m unittest discover -s tests -v")` + `edit_file` self-repair loop |
| **Cost & Budget Guardrails** | Real-time token accounting with hard spend ceiling | `agent_core/llm_client.py` (`TokenUsage`) + `$0.95` hard cap in `AgentConfig` |
| **True Zero-Python `.exe` Execution** | Self-contained target-machine execution with no Python runtime dependency | `main.py` (`--run-tests` & `--launch-app`) executes generated tests and launches the Tkinter Desktop UI using the `.exe`'s own bundled Python runtime |

---

## Real Application Screenshots

### 1. Code Agent Windows Desktop GUI (`SpaceFractionsCodeAgent.exe`)
![Code Agent Desktop GUI](docs/screenshots/01_code_agent_gui.png)

### 2. Generated *Space Fractions* Desktop Game — Mission Control Menu
![Space Fractions Main Menu](docs/screenshots/02_space_fractions_menu.png)

### 3. Generated *Space Fractions* Desktop Game — Live Fraction Quiz UI
![Space Fractions Gameplay](docs/screenshots/03_space_fractions_gameplay.png)

### 4. Generated *Space Fractions* Desktop Game — Admin Question Manager
![Space Fractions Admin Panel](docs/screenshots/04_space_fractions_admin.png)

---

## Verified Test Results

- **Code Agent Core Pipeline Tests (`tests/test_agent_pipeline.py`):** `4/4 PASSED` (`0.55s`)
- **Generated Space Fractions App Tests (`generated_space_fractions/tests/test_space_fractions.py`):** `59/59 PASSED` (`1.82s`) — covering Game State Machine (`Playing -> Paused -> Playing -> GameOver`), Fraction Validation, User Auth & Leaderboard, Admin CRUD, and SQLite Persistence.
- **Estimated DeepSeek Equivalent Token Cost:** `$0.2123` (strictly under the `$1.00` budget requirement).

---

## Quick Start (Double-Click Windows `.exe` — No Python Required)

1. Download or locate `dist/SpaceFractionsCodeAgent.exe`.
2. **Double-click** `SpaceFractionsCodeAgent.exe` to open the Desktop GUI.
3. Enter your **DeepSeek Official API Key** (default endpoint `https://api.deepseek.com`, model `deepseek-chat`, hard budget cap `$0.95`).
   - *Zero-cost testing option:* You may also switch the **API Preset** dropdown to an OpenAI-compatible free-tier DeepSeek endpoint (e.g., `OpenRouter Free (deepseek-chat:free)`).
4. Verify the pre-filled `Architecture_Documentation.md` and `Architecture_View.md` paths (or click **Browse...**) and choose your **Output Directory**.
5. Click **Run Code Agent** and watch the live execution trace, token counter, and USD cost meter.
6. Once complete, click **Launch Generated Game** to play the generated *Space Fractions* desktop game!

---

## Running from Source & Testing

Zero third-party runtime packages are required (Python 3.10+ standard library only):

```bash
# Launch Desktop GUI
python main.py

# Run unit & mock-LLM end-to-end tests
python -m unittest discover -s tests -v

# Headless CLI mode (optional)
python main.py --cli --api-key YOUR_DEEPSEEK_KEY --out ./generated_space_fractions
```

### Building the Standalone Windows `.exe`

```bash
pip install pyinstaller
build_exe.bat
# Output: dist/SpaceFractionsCodeAgent.exe
```

---

## Project Structure

```text
whu-code-agent/
├── main.py                      # GUI & CLI entrypoint
├── agent_core/
│   ├── config.py                # Model presets & < $1.00 cost guard
│   ├── preprocessor.py          # Markdown + 11 PlantUML -> structured JSON
│   ├── llm_client.py            # Zero-dependency DeepSeek/OpenAI tool-calling client
│   ├── tools.py                 # Sandboxed filesystem + shell execution tools
│   ├── prompts.py               # Architecture-to-Desktop-UI system & user prompts
│   └── agent.py                 # Autonomous Claude-Code loop
├── ui/
│   └── gui.py                   # Modern Tkinter Desktop GUI
├── sample_inputs/
│   ├── Architecture_Documentation.md
│   └── Architecture_View.md
├── tests/
│   └── test_agent_pipeline.py   # Preprocessor, sandbox, budget guard & e2e loop tests
├── build_exe.bat                # One-click PyInstaller .exe build script
├── requirements.txt
└── README.md
```
