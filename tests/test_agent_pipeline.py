"""Unit and end-to-end pipeline tests for the WHU Simplified Claude-Code Agent."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent_core.agent import CodeAgent
from agent_core.config import AgentConfig
from agent_core.llm_client import DeepSeekClient, LLMError, TokenUsage
from agent_core.preprocessor import preprocess_architecture_inputs
from agent_core.tools import WorkspaceTools


ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DOC = ROOT / "sample_inputs" / "Architecture_Documentation.md"
SAMPLE_VIEW = ROOT / "sample_inputs" / "Architecture_View.md"


class MockLLMClient(DeepSeekClient):
    """Deterministic mock LLM client for zero-cost end-to-end tool-loop testing."""

    def __init__(self, config: AgentConfig) -> None:
        super().__init__(config)
        self.step = 0

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        self.step += 1
        self.usage.add(600, 250, self.config.input_per_1m_usd, self.config.output_per_1m_usd)

        if self.step == 1:
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Writing sample desktop app entrypoint and unit test.",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "write_file",
                                        "arguments": json.dumps(
                                            {
                                                "path": "main.py",
                                                "content": "def add_fractions(a, b):\n    return a + b\n",
                                            }
                                        ),
                                    },
                                },
                                {
                                    "id": "call_2",
                                    "type": "function",
                                    "function": {
                                        "name": "write_file",
                                        "arguments": json.dumps(
                                            {
                                                "path": "tests/test_sample.py",
                                                "content": (
                                                    "import unittest\n"
                                                    "from main import add_fractions\n\n"
                                                    "class TestSample(unittest.TestCase):\n"
                                                    "    def test_add(self):\n"
                                                    "        self.assertEqual(add_fractions(1, 2), 3)\n"
                                                ),
                                            }
                                        ),
                                    },
                                },
                            ],
                        }
                    }
                ]
            }

        if self.step == 2:
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Running unit tests to verify generated code.",
                            "tool_calls": [
                                {
                                    "id": "call_3",
                                    "type": "function",
                                    "function": {
                                        "name": "run_command",
                                        "arguments": json.dumps(
                                            {"command": "python -m unittest discover -s tests -v"}
                                        ),
                                    },
                                }
                            ],
                        }
                    }
                ]
            }

        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "All tests passed. Finishing task.",
                        "tool_calls": [
                            {
                                "id": "call_4",
                                "type": "function",
                                "function": {
                                    "name": "task_complete",
                                    "arguments": json.dumps(
                                        {
                                            "summary": "Generated project and verified all tests pass.",
                                            "entrypoint": "main.py",
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                }
            ]
        }


class TestWHUCodeAgent(unittest.TestCase):
    def test_preprocessor_extracts_all_uml_views_and_entities(self) -> None:
        spec = preprocess_architecture_inputs(SAMPLE_DOC, SAMPLE_VIEW)
        dm = spec["domain_model_summary"]
        self.assertGreaterEqual(dm["diagram_count"], 11)
        for cls in ("Game", "Question", "User", "Admin"):
            self.assertIn(cls, dm["classes"])
        for st in ("Playing", "Paused", "GameOver"):
            self.assertIn(st, dm["states"])
        self.assertTrue(spec["requirements_and_risk_tables"])

    def test_workspace_tools_sandbox_and_crud(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tools = WorkspaceTools(Path(td))
            res = tools.write_file("pkg/hello.py", "print('hello')\n")
            self.assertTrue(res.startswith("OK:"))
            self.assertIn("hello", tools.read_file("pkg/hello.py"))

            edit_res = tools.edit_file("pkg/hello.py", "hello", "world")
            self.assertTrue(edit_res.startswith("OK:"))
            self.assertIn("world", tools.read_file("pkg/hello.py"))

            # Path traversal must be rejected
            with self.assertRaises(ValueError):
                tools._safe_path("../../outside.txt")

    def test_budget_guard_triggers_before_exceeding_cap(self) -> None:
        cfg = AgentConfig(api_key="test-key", max_budget_usd=0.01)
        client = DeepSeekClient(cfg)
        client.usage = TokenUsage(prompt_tokens=100_000, completion_tokens=50_000, total_tokens=150_000, estimated_cost_usd=0.02)
        with self.assertRaises(LLMError):
            client.chat(messages=[{"role": "user", "content": "hi"}])

    def test_end_to_end_agent_loop_with_mock_llm(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = AgentConfig(api_key="mock-key", max_budget_usd=0.95)
            mock_client = MockLLMClient(cfg)
            logs: List[str] = []
            agent = CodeAgent(config=cfg, llm_client=mock_client, on_log=logs.append)
            result = agent.run(SAMPLE_DOC, SAMPLE_VIEW, Path(td))

            self.assertTrue(result.success)
            self.assertEqual(result.entrypoint, "main.py")
            self.assertIn("main.py", result.files_written)
            self.assertIn("tests/test_sample.py", result.files_written)
            self.assertTrue((Path(td) / "preprocessed_architecture.json").is_file())
            self.assertLess(result.usage.estimated_cost_usd, 1.0)


if __name__ == "__main__":
    unittest.main()
