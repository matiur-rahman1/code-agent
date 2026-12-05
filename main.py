"""Main entry point for the WHU Simplified Claude-Code Agent (Windows Desktop App + CLI).

Also provides built-in `--run-tests` and `--launch-app` modes so the frozen
Windows `.exe` can run generated unit tests and launch the generated Tkinter
desktop game WITHOUT requiring a pre-installed Python runtime on target machines.
"""

from __future__ import annotations

import argparse
import os
import runpy
import sys
import unittest
from pathlib import Path

# Pre-import standard-library modules used by generated desktop apps & test suites
# so PyInstaller bundles them inside the standalone .exe (true zero-Python target runtime!).
import abc  # noqa: F401
import contextlib  # noqa: F401
import csv  # noqa: F401
import dataclasses  # noqa: F401
import datetime  # noqa: F401
import fractions  # noqa: F401
import hashlib  # noqa: F401
import logging  # noqa: F401
import math  # noqa: F401
import random  # noqa: F401
import shutil  # noqa: F401
import sqlite3  # noqa: F401
import tempfile  # noqa: F401
import uuid  # noqa: F401

from agent_core.agent import CodeAgent
from agent_core.config import AgentConfig


def _run_bundled_tests(workspace_dir: str) -> int:
    """Execute unittest discovery inside workspace_dir using the bundled runtime."""
    try:
        ws = Path(workspace_dir).resolve()
        os.chdir(str(ws))
        tests_dir = ws / "tests"
        if not tests_dir.is_dir():
            print(f"No tests directory found at {tests_dir}")
            return 1
        # Add both workspace root and tests dir so discovery works even without tests/__init__.py
        for p in (str(tests_dir), str(ws)):
            if p not in sys.path:
                sys.path.insert(0, p)
        # Clear any cached agent modules that could collide with generated project packages
        for mod in list(sys.modules.keys()):
            if mod in ("ui", "game", "user", "admin", "storage", "tests") or mod.startswith(
                ("ui.", "game.", "user.", "admin.", "storage.", "tests.")
            ):
                del sys.modules[mod]
        suite = unittest.defaultTestLoader.discover(start_dir=str(tests_dir), pattern="test*.py")
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return 0 if result.wasSuccessful() else 1
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"Bundled test runner error: {exc}", file=sys.stderr)
        return 1


def _launch_bundled_app(script_path: str) -> int:
    """Launch a generated Python Tkinter desktop app using the bundled runtime."""
    script = Path(script_path).resolve()
    if not script.is_file():
        print(f"Entrypoint not found: {script}", file=sys.stderr)
        return 1
    ws = script.parent
    os.chdir(str(ws))
    # Remove any cached 'ui' / 'game' / 'user' / 'admin' / 'storage' modules from the agent itself
    for mod in list(sys.modules.keys()):
        if mod in ("ui", "game", "user", "admin", "storage") or mod.startswith(("ui.", "game.", "user.", "admin.", "storage.")):
            del sys.modules[mod]
    if str(ws) not in sys.path:
        sys.path.insert(0, str(ws))
    runpy.run_path(str(script), run_name="__main__")
    return 0


def run_cli(args: argparse.Namespace) -> int:
    api_key = args.api_key or os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        print("Error: provide --api-key or set DEEPSEEK_API_KEY.", file=sys.stderr)
        return 2

    cfg = AgentConfig(
        api_key=api_key,
        base_url=args.base_url,
        model=args.model,
        max_budget_usd=args.budget,
    )
    agent = CodeAgent(config=cfg, on_log=print)
    res = agent.run(Path(args.doc), Path(args.view), Path(args.out))
    print(f"\nCompleted: success={res.success} files={len(res.files_written)} cost=${res.usage.estimated_cost_usd:.4f}")
    return 0 if res.success else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="WHU Code Agent — Architecture to Desktop App")
    parser.add_argument("--cli", action="store_true", help="Run in headless CLI mode instead of Desktop GUI.")
    parser.add_argument("--run-tests", default="", help="Run unittest discovery inside a generated workspace using bundled Python.")
    parser.add_argument("--launch-app", default="", help="Launch a generated Python desktop app script using bundled Python.")
    parser.add_argument("--api-key", default="", help="DeepSeek (or compatible) API key.")
    parser.add_argument("--base-url", default="https://api.deepseek.com", help="API base URL.")
    parser.add_argument("--model", default="deepseek-chat", help="Model name.")
    parser.add_argument("--budget", type=float, default=0.95, help="Hard USD budget cap.")
    parser.add_argument("--doc", default="sample_inputs/Architecture_Documentation.md", help="Architecture Documentation path.")
    parser.add_argument("--view", default="sample_inputs/Architecture_View.md", help="Architecture Views path.")
    parser.add_argument("--out", default="generated_space_fractions", help="Output directory.")
    args = parser.parse_args()

    if args.run_tests:
        return _run_bundled_tests(args.run_tests)
    if args.launch_app:
        return _launch_bundled_app(args.launch_app)
    if args.cli:
        return run_cli(args)

    from ui.gui import launch_gui

    launch_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
