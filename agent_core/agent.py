"""Autonomous Claude-Code-style agent loop (Preprocess -> Plan -> Tool-Use -> Verify -> Repair)."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .config import AgentConfig
from .llm_client import DeepSeekClient, TokenUsage
from .preprocessor import preprocess_architecture_inputs, save_preprocessed_spec
from .prompts import SYSTEM_PROMPT, build_initial_user_prompt
from .tools import TOOL_SCHEMAS, WorkspaceTools


LogCallback = Callable[[str], None]
ProgressCallback = Callable[[int, int, TokenUsage], None]


@dataclass
class AgentRunResult:
    success: bool
    summary: str
    entrypoint: Optional[str]
    files_written: List[str] = field(default_factory=list)
    spec_path: Optional[Path] = None
    usage: TokenUsage = field(default_factory=TokenUsage)
    turns_used: int = 0


class CodeAgent:
    """Simplified Claude-Code-style autonomous coding agent."""

    def __init__(
        self,
        config: AgentConfig,
        llm_client: Optional[DeepSeekClient] = None,
        on_log: Optional[LogCallback] = None,
        on_progress: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> None:
        self.config = config
        self.client = llm_client or DeepSeekClient(config)
        self.on_log = on_log or (lambda msg: None)
        self.on_progress = on_progress or (lambda turn, max_t, usage: None)
        self.cancel_event = cancel_event or threading.Event()

    def _log(self, msg: str) -> None:
        self.on_log(msg)

    @staticmethod
    def _compact_messages(messages: List[Dict[str, Any]], keep_recent: int = 12) -> None:
        """Claude-Code-style lightweight context compaction.

        Keeps the system prompt, initial architecture spec, and the most recent
        turns intact while trimming verbose older tool outputs to keep token
        costs strictly under $1.00.
        """
        if len(messages) <= keep_recent + 2:
            return
        for msg in messages[2 : len(messages) - keep_recent]:
            if msg.get("role") == "tool" and isinstance(msg.get("content"), str) and len(msg["content"]) > 300:
                msg["content"] = msg["content"][:240] + "\n... [compacted earlier tool output]"

    def run(
        self,
        arch_doc_path: Path,
        arch_view_path: Path,
        output_dir: Path,
    ) -> AgentRunResult:
        output_dir = output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

        self._log("[1/4] Preprocessing Architecture_Documentation.md & Architecture_View.md -> structured JSON...")
        spec = preprocess_architecture_inputs(arch_doc_path, arch_view_path)
        spec_path = save_preprocessed_spec(spec, output_dir / "preprocessed_architecture.json")
        self._log(
            f"      Parsed {spec['domain_model_summary']['diagram_count']} PlantUML diagrams, "
            f"{len(spec['domain_model_summary']['classes'])} classes, "
            f"{len(spec['domain_model_summary']['states'])} states -> {spec_path.name}"
        )

        tools = WorkspaceTools(output_dir)
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_initial_user_prompt(spec)},
        ]

        self._log(
            f"[2/4] Starting autonomous Claude-Code tool-use loop "
            f"(model={self.config.model}, budget_cap=${self.config.max_budget_usd:.2f})..."
        )

        for turn in range(1, self.config.max_turns + 1):
            if self.cancel_event.is_set():
                self._log("[CANCELLED] Run stopped by user.")
                return AgentRunResult(
                    success=False,
                    summary="Cancelled by user.",
                    entrypoint=tools.entrypoint,
                    files_written=tools.files_written,
                    spec_path=spec_path,
                    usage=self.client.usage,
                    turns_used=turn - 1,
                )

            self._log(f"\n--- Turn {turn}/{self.config.max_turns} ---")
            self._compact_messages(messages)
            response = self.client.chat(messages=messages, tools=TOOL_SCHEMAS)
            self.on_progress(turn, self.config.max_turns, self.client.usage)

            choices = response.get("choices") or []
            if not choices:
                raise RuntimeError("LLM returned empty choices array.")

            message = choices[0].get("message") or {}
            content = (message.get("content") or "").strip()
            tool_calls = message.get("tool_calls") or []

            if content:
                self._log(f"[Agent Thought] {content[:600]}")

            assistant_msg: Dict[str, Any] = {"role": "assistant", "content": content}
            if tool_calls:
                assistant_msg["tool_calls"] = tool_calls
            messages.append(assistant_msg)

            if not tool_calls:
                if tools.completed_summary is not None:
                    break
                # Nudge agent to either run tests or invoke task_complete
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Continue using the tools to finish generating any missing files, "
                            "run `python -m unittest discover -s tests -v`, and call `task_complete`."
                        ),
                    }
                )
                continue

            for tc in tool_calls:
                tc_id = tc.get("id", f"call_{turn}")
                fn = tc.get("function") or {}
                fn_name = fn.get("name", "")
                fn_args = fn.get("arguments", "{}")

                preview_args = fn_args if len(fn_args) < 160 else fn_args[:160] + "..."
                self._log(f"  [Tool] {fn_name}({preview_args})")
                result_text = tools.dispatch(fn_name, fn_args)
                preview_res = result_text if len(result_text) < 260 else result_text[:260] + "..."
                self._log(f"  [Result] {preview_res}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc_id,
                        "content": result_text,
                    }
                )

            if tools.completed_summary is not None:
                self._log("\n[4/4] Agent called task_complete successfully!")
                return AgentRunResult(
                    success=True,
                    summary=tools.completed_summary,
                    entrypoint=tools.entrypoint or "main.py",
                    files_written=tools.files_written,
                    spec_path=spec_path,
                    usage=self.client.usage,
                    turns_used=turn,
                )

        return AgentRunResult(
            success=tools.completed_summary is not None,
            summary=tools.completed_summary
            or f"Reached max turns ({self.config.max_turns}). Generated {len(tools.files_written)} files.",
            entrypoint=tools.entrypoint or "main.py",
            files_written=tools.files_written,
            spec_path=spec_path,
            usage=self.client.usage,
            turns_used=self.config.max_turns,
        )
