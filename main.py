"""Main entry point for the WHU Simplified Claude-Code Agent (Windows Desktop App + CLI)."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from agent_core.agent import CodeAgent
from agent_core.config import AgentConfig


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
    parser.add_argument("--api-key", default="", help="DeepSeek (or compatible) API key.")
    parser.add_argument("--base-url", default="https://api.deepseek.com", help="API base URL.")
    parser.add_argument("--model", default="deepseek-chat", help="Model name.")
    parser.add_argument("--budget", type=float, default=0.95, help="Hard USD budget cap.")
    parser.add_argument("--doc", default="sample_inputs/Architecture_Documentation.md", help="Architecture Documentation path.")
    parser.add_argument("--view", default="sample_inputs/Architecture_View.md", help="Architecture Views path.")
    parser.add_argument("--out", default="generated_space_fractions", help="Output directory.")
    args = parser.parse_args()

    if args.cli:
        return run_cli(args)

    from ui.gui import launch_gui

    launch_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
