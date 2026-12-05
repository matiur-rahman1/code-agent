"""Claude-Code-inspired sandboxed tool suite for the Code Agent.

Every file operation is strictly confined inside `workspace_dir` to prevent
accidental path traversal outside the user-assigned output directory.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List files and subdirectories inside a relative path of the output workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative directory path (use '.' for workspace root).",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the UTF-8 contents of a file inside the output workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside the workspace.",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a UTF-8 file inside the output workspace. Parent directories are created automatically.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative file path inside the workspace.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Complete file contents to write.",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace an exact target snippet inside an existing file with new text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative file path."},
                    "target": {"type": "string", "description": "Exact text to replace."},
                    "replacement": {"type": "string", "description": "Replacement text."},
                },
                "required": ["path", "target", "replacement"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell/Python command inside the output workspace (e.g., to run unittest/pytest or verify syntax). Timeout is 30 seconds.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Command to execute (use 'python -m unittest discover -s tests' for tests).",
                    }
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "task_complete",
            "description": "Call this tool once all required project files, desktop UI, README, requirements.txt, Dockerfile, and passing tests have been generated and verified.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "Concise summary of generated files, architecture mapping, and test results.",
                    },
                    "entrypoint": {
                        "type": "string",
                        "description": "Relative path to the main desktop application entry file (e.g., 'main.py').",
                    },
                },
                "required": ["summary", "entrypoint"],
            },
        },
    },
]


class WorkspaceTools:
    """Executes tool calls inside a sandboxed output directory."""

    def __init__(self, workspace_dir: Path) -> None:
        self.workspace_dir = workspace_dir.resolve()
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.files_written: List[str] = []
        self.completed_summary: str | None = None
        self.entrypoint: str | None = None

    def _safe_path(self, rel_path: str) -> Path:
        cleaned = (rel_path or ".").replace("\\", "/").lstrip("/")
        target = (self.workspace_dir / cleaned).resolve()
        if target != self.workspace_dir and self.workspace_dir not in target.parents:
            raise ValueError(f"Security error: path '{rel_path}' escapes workspace.")
        return target

    def list_dir(self, path: str = ".") -> str:
        target = self._safe_path(path)
        if not target.exists():
            return f"Directory not found: {path}"
        entries = []
        for item in sorted(target.iterdir()):
            kind = "DIR " if item.is_dir() else "FILE"
            size = item.stat().st_size if item.is_file() else 0
            entries.append(f"{kind} {item.name} ({size} B)")
        return "\n".join(entries) if entries else "(empty directory)"

    def read_file(self, path: str) -> str:
        target = self._safe_path(path)
        if not target.is_file():
            return f"Error: file not found: {path}"
        text = target.read_text(encoding="utf-8", errors="replace")
        if len(text) > 12000:
            return text[:12000] + "\n... [truncated]"
        return text

    def write_file(self, path: str, content: str) -> str:
        target = self._safe_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        rel = str(target.relative_to(self.workspace_dir)).replace("\\", "/")
        if rel not in self.files_written:
            self.files_written.append(rel)
        return f"OK: wrote {rel} ({len(content)} chars)"

    def edit_file(self, path: str, target: str, replacement: str) -> str:
        fp = self._safe_path(path)
        if not fp.is_file():
            return f"Error: file not found: {path}"
        content = fp.read_text(encoding="utf-8", errors="replace")
        if target not in content:
            return f"Error: target snippet not found in {path}"
        updated = content.replace(target, replacement, 1)
        fp.write_text(updated, encoding="utf-8")
        return f"OK: updated {path}"

    def run_command(self, command: str) -> str:
        # Block destructive shell operations
        lowered = command.lower()
        for blocked in ("rm -rf /", "format ", "del /s /q c:", "shutdown"):
            if blocked in lowered:
                return f"Blocked unsafe command: {command}"

        # In frozen Windows .exe mode, execute unittest via our OWN bundled runtime
        # so target machines require ZERO pre-installed Python!
        cmd = command
        if getattr(sys, "frozen", False) and "unittest" in lowered:
            cmd = f'"{sys.executable}" --run-tests "{self.workspace_dir}"'
        elif not getattr(sys, "frozen", False) and cmd.startswith("python "):
            cmd = f'"{sys.executable}" ' + cmd[len("python ") :]

        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=str(self.workspace_dir),
                capture_output=True,
                text=True,
                timeout=30,
            )
            out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
            out = out.strip()
            if len(out) > 4000:
                out = out[:4000] + "\n... [truncated]"
            return f"EXIT_CODE={proc.returncode}\n{out}"
        except subprocess.TimeoutExpired:
            return "ERROR: command timed out after 30s"
        except Exception as e:
            return f"ERROR: {e}"

    def task_complete(self, summary: str, entrypoint: str = "main.py") -> str:
        self.completed_summary = summary
        self.entrypoint = entrypoint
        return f"TASK_COMPLETED: entrypoint={entrypoint}"

    def dispatch(self, name: str, arguments_json: str) -> str:
        handlers: Dict[str, Callable[..., str]] = {
            "list_dir": self.list_dir,
            "read_file": self.read_file,
            "write_file": self.write_file,
            "edit_file": self.edit_file,
            "run_command": self.run_command,
            "task_complete": self.task_complete,
        }
        if name not in handlers:
            return f"Error: unknown tool '{name}'"
        try:
            args = json.loads(arguments_json) if arguments_json else {}
            if not isinstance(args, dict):
                return f"Error: tool arguments must be a JSON object, got {type(args).__name__}"
            return handlers[name](**args)
        except Exception as e:
            return f"Tool execution error ({name}): {e}"
