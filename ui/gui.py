"""Modern Windows Desktop GUI for the Simplified Claude-Code Agent (Tkinter/TTK)."""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import Optional

from agent_core.agent import AgentRunResult, CodeAgent
from agent_core.config import MODEL_PRESETS, AgentConfig
from agent_core.llm_client import TokenUsage


def _resource_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


class CodeAgentApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Space Fractions Code Agent — DeepSeek Desktop Studio")
        self.geometry("980x740")
        self.minsize(860, 640)
        self.configure(bg="#0B1120")

        self._log_queue: queue.Queue[str] = queue.Queue()
        self._cancel_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._last_result: Optional[AgentRunResult] = None

        self._setup_styles()
        self._build_ui()
        self._prefill_sample_paths()
        self._poll_logs()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background="#0B1120")
        style.configure("Card.TFrame", background="#131C31", relief="flat")
        style.configure(
            "Title.TLabel",
            background="#0B1120",
            foreground="#F8FAFC",
            font=("Segoe UI", 16, "bold"),
        )
        style.configure(
            "Sub.TLabel",
            background="#0B1120",
            foreground="#94A3B8",
            font=("Segoe UI", 9),
        )
        style.configure(
            "CardTitle.TLabel",
            background="#131C31",
            foreground="#38BDF8",
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "Field.TLabel",
            background="#131C31",
            foreground="#E2E8F0",
            font=("Segoe UI", 9),
        )
        style.configure(
            "Stat.TLabel",
            background="#131C31",
            foreground="#34D399",
            font=("Consolas", 10, "bold"),
        )
        style.configure(
            "Success.TButton",
            background="#059669",
            foreground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            padding=(12, 6),
        )
        style.map("Success.TButton", background=[("active", "#047857"), ("disabled", "#334155")])
        style.configure(
            "Primary.TButton",
            background="#0284C7",
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 7),
        )
        style.map("Primary.TButton", background=[("active", "#0369A1"), ("disabled", "#334155")])
        style.configure(
            "Danger.TButton",
            background="#DC2626",
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 7),
        )
        style.map("Danger.TButton", background=[("active", "#B91C1C"), ("disabled", "#334155")])
        style.configure(
            "Secondary.TButton",
            background="#334155",
            foreground="#F8FAFC",
            font=("Segoe UI", 9),
            padding=(10, 6),
        )
        style.map("Secondary.TButton", background=[("active", "#475569")])

    def _build_ui(self) -> None:
        # Header
        hdr = ttk.Frame(self, padding=(16, 12, 16, 6))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="Claude-Code Style Architecture-to-App Agent", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            hdr,
            text="Preprocesses Architecture_Documentation.md & Architecture_View.md (11 UML views) -> Desktop UI App + Tests via DeepSeek API (< $1)",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        # Card 1: API Configuration
        api_card = ttk.Frame(self, style="Card.TFrame", padding=(14, 10))
        api_card.pack(fill="x", padx=16, pady=(6, 6))
        ttk.Label(api_card, text="1. DeepSeek / OpenAI-Compatible API Configuration", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=4, sticky="w", pady=(0, 8)
        )

        # Row 1: Preset + Budget
        ttk.Label(api_card, text="API Preset:", style="Field.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self.preset_var = tk.StringVar(value=MODEL_PRESETS[0].label)
        self.preset_cb = ttk.Combobox(
            api_card,
            textvariable=self.preset_var,
            values=[p.label for p in MODEL_PRESETS],
            state="readonly",
            width=34,
        )
        self.preset_cb.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=4)
        self.preset_cb.bind("<<ComboboxSelected>>", self._on_preset_change)

        ttk.Label(api_card, text="Budget Cap (USD):", style="Field.TLabel").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=4)
        self.budget_var = tk.StringVar(value="0.95")
        ttk.Entry(api_card, textvariable=self.budget_var, width=10).grid(row=1, column=3, sticky="w", pady=4)

        # Row 2: Base URL + Model
        ttk.Label(api_card, text="Base URL:", style="Field.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=4)
        self.base_url_var = tk.StringVar(value=MODEL_PRESETS[0].base_url)
        ttk.Entry(api_card, textvariable=self.base_url_var).grid(row=2, column=1, sticky="ew", padx=(0, 14), pady=4)

        ttk.Label(api_card, text="Model:", style="Field.TLabel").grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self.model_var = tk.StringVar(value=MODEL_PRESETS[0].model)
        ttk.Entry(api_card, textvariable=self.model_var, width=28).grid(row=2, column=3, sticky="ew", pady=4)

        # Row 3: API Key
        ttk.Label(api_card, text="API Key:", style="Field.TLabel").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=4)
        self.api_key_var = tk.StringVar(value=os.environ.get("DEEPSEEK_API_KEY", ""))
        self.api_key_entry = ttk.Entry(api_card, textvariable=self.api_key_var, show="*")
        self.api_key_entry.grid(row=3, column=1, columnspan=2, sticky="ew", padx=(0, 8), pady=4)
        self._show_key = False
        self.toggle_key_btn = ttk.Button(api_card, text="Show Key", style="Secondary.TButton", command=self._toggle_api_key)
        self.toggle_key_btn.grid(row=3, column=3, sticky="w", pady=4)

        api_card.columnconfigure(1, weight=3)
        api_card.columnconfigure(3, weight=2)

        # Card 2: Input & Output Files
        io_card = ttk.Frame(self, style="Card.TFrame", padding=(14, 10))
        io_card.pack(fill="x", padx=16, pady=(0, 6))
        ttk.Label(io_card, text="2. Architecture Inputs & Output Directory", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8)
        )

        self.doc_var = tk.StringVar()
        self.view_var = tk.StringVar()
        self.out_var = tk.StringVar(value=str((Path.cwd() / "generated_space_fractions").resolve()))

        self._add_path_row(io_card, 1, "Architecture Doc (.md):", self.doc_var, self._browse_doc)
        self._add_path_row(io_card, 2, "Architecture View (.md):", self.view_var, self._browse_view)
        self._add_path_row(io_card, 3, "Output Directory:", self.out_var, self._browse_out)
        io_card.columnconfigure(1, weight=1)

        # Action Bar + Dedicated Full-Width Telemetry Row (Zero Clipping!)
        bar = ttk.Frame(self, style="Card.TFrame", padding=(14, 10))
        bar.pack(fill="x", padx=16, pady=(0, 6))

        btn_row = ttk.Frame(bar, style="Card.TFrame")
        btn_row.pack(fill="x")

        self.run_btn = ttk.Button(btn_row, text="Run Code Agent", style="Primary.TButton", command=self._start_agent)
        self.run_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = ttk.Button(btn_row, text="Stop", style="Danger.TButton", command=self._stop_agent, state="disabled")
        self.stop_btn.pack(side="left", padx=(0, 10))

        self.launch_btn = ttk.Button(
            btn_row, text="Launch Generated Game", style="Success.TButton", command=self._launch_generated, state="disabled"
        )
        self.launch_btn.pack(side="left", padx=(0, 8))

        self.test_btn = ttk.Button(
            btn_row, text="Run Generated Tests", style="Secondary.TButton", command=self._run_generated_tests
        )
        self.test_btn.pack(side="left", padx=(0, 8))

        self.open_btn = ttk.Button(btn_row, text="Open Output Folder", style="Secondary.TButton", command=self._open_output_dir)
        self.open_btn.pack(side="left")

        stat_row = ttk.Frame(bar, style="Card.TFrame")
        stat_row.pack(fill="x", pady=(8, 0))
        self.stat_var = tk.StringVar(value="Turn: 0/40  |  Tokens: 0  |  Est. Cost: $0.0000 / $0.95 (DeepSeek Budget Guard)")
        ttk.Label(stat_row, textvariable=self.stat_var, style="Stat.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(stat_row, mode="determinate", length=200, maximum=100)
        self.progress.pack(side="right")

        # Live Console Output
        log_card = ttk.Frame(self, style="Card.TFrame", padding=(12, 10))
        log_card.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        ttk.Label(log_card, text="3. Live Agent Execution Trace (Preprocess -> Tool Calls -> Test -> Self-Repair)", style="CardTitle.TLabel").pack(
            anchor="w", pady=(0, 6)
        )
        self.console = scrolledtext.ScrolledText(
            log_card,
            bg="#020617",
            fg="#E2E8F0",
            insertbackground="#38BDF8",
            font=("Consolas", 9),
            wrap="word",
            relief="flat",
            borderwidth=0,
        )
        self.console.pack(fill="both", expand=True)
        self.console.configure(state="disabled")

    def _add_path_row(self, parent: ttk.Frame, row: int, label: str, var: tk.StringVar, cmd) -> None:
        ttk.Label(parent, text=label, style="Field.TLabel").grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=4)
        ttk.Button(parent, text="Browse...", style="Secondary.TButton", command=cmd).grid(row=row, column=2, pady=4)

    def _prefill_sample_paths(self) -> None:
        root = _resource_root()
        s_doc = root / "sample_inputs" / "Architecture_Documentation.md"
        s_view = root / "sample_inputs" / "Architecture_View.md"
        if s_doc.exists():
            self.doc_var.set(str(s_doc))
        if s_view.exists():
            self.view_var.set(str(s_view))

    def _on_preset_change(self, _event=None) -> None:
        selected = self.preset_var.get()
        for preset in MODEL_PRESETS:
            if preset.label == selected:
                self.base_url_var.set(preset.base_url)
                self.model_var.set(preset.model)
                break

    def _toggle_api_key(self) -> None:
        self._show_key = not self._show_key
        self.api_key_entry.configure(show="" if self._show_key else "*")
        self.toggle_key_btn.configure(text="Hide Key" if self._show_key else "Show Key")

    def _browse_doc(self) -> None:
        path = filedialog.askopenfilename(title="Select Architecture_Documentation.md", filetypes=[("Markdown", "*.md"), ("All Files", "*.*")])
        if path:
            self.doc_var.set(path)

    def _browse_view(self) -> None:
        path = filedialog.askopenfilename(title="Select Architecture_View.md", filetypes=[("Markdown", "*.md"), ("All Files", "*.*")])
        if path:
            self.view_var.set(path)

    def _browse_out(self) -> None:
        path = filedialog.askdirectory(title="Select Output Directory")
        if path:
            self.out_var.set(path)

    def _append_log(self, text: str) -> None:
        self._log_queue.put(text)

    def _poll_logs(self) -> None:
        try:
            while True:
                line = self._log_queue.get_nowait()
                self.console.configure(state="normal")
                self.console.insert("end", line + "\n")
                self.console.see("end")
                self.console.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self._poll_logs)

    def _start_agent(self) -> None:
        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("Missing API Key", "Please enter your DeepSeek (or compatible) API Key first.")
            return

        doc_p = Path(self.doc_var.get().strip())
        view_p = Path(self.view_var.get().strip())
        out_p = Path(self.out_var.get().strip())
        if not doc_p.is_file() or not view_p.is_file():
            messagebox.showerror("Missing Input Files", "Please select valid Architecture_Documentation.md and Architecture_View.md files.")
            return

        try:
            budget = float(self.budget_var.get().strip())
        except ValueError:
            budget = 0.95

        # Match pricing rates to selected preset
        in_rate, out_rate = 0.27, 1.10
        for p in MODEL_PRESETS:
            if p.label == self.preset_var.get():
                in_rate, out_rate = p.input_per_1m_usd, p.output_per_1m_usd
                break

        cfg = AgentConfig(
            api_key=api_key,
            base_url=self.base_url_var.get().strip(),
            model=self.model_var.get().strip(),
            max_budget_usd=budget,
            input_per_1m_usd=in_rate,
            output_per_1m_usd=out_rate,
        )

        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

        self._cancel_event.clear()
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.launch_btn.configure(state="disabled")

        def on_progress(turn: int, max_t: int, usage: TokenUsage) -> None:
            pct = min(100, int((turn / max(1, max_t)) * 100))
            self.after(
                0,
                lambda: (
                    self.stat_var.set(
                        f"Turn: {turn}/{max_t}  |  Tokens: {usage.total_tokens:,}  |  Est. Cost: ${usage.estimated_cost_usd:.4f} / ${budget:.2f}"
                    ),
                    self.progress.configure(value=pct),
                ),
            )

        def worker() -> None:
            try:
                agent = CodeAgent(
                    config=cfg,
                    on_log=self._append_log,
                    on_progress=on_progress,
                    cancel_event=self._cancel_event,
                )
                result = agent.run(doc_p, view_p, out_p)
                self._last_result = result
                self._append_log(
                    f"\n=== FINISHED (success={result.success}, files={len(result.files_written)}, "
                    f"tokens={result.usage.total_tokens:,}, cost=${result.usage.estimated_cost_usd:.4f}) ==="
                )
                self._append_log(result.summary)
                self.after(0, lambda: self._on_worker_done(result))
            except Exception as exc:
                self._append_log(f"\n[ERROR] {exc}")
                self.after(0, lambda: self._on_worker_error(str(exc)))

        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()

    def _stop_agent(self) -> None:
        self._cancel_event.set()
        self._append_log("[INFO] Cancellation requested...")

    def _on_worker_done(self, result: AgentRunResult) -> None:
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        if result.entrypoint:
            self.launch_btn.configure(state="normal")
        if result.success:
            messagebox.showinfo(
                "Generation Complete",
                f"Generated {len(result.files_written)} files!\n"
                f"Tokens: {result.usage.total_tokens:,}  |  Est. Cost: ${result.usage.estimated_cost_usd:.4f}\n\n"
                "Click 'Launch Generated Game' to run the Space Fractions Desktop UI!",
            )

    def _on_worker_error(self, msg: str) -> None:
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        messagebox.showerror("Agent Error", msg)

    def _launch_generated(self) -> None:
        out_p = Path(self.out_var.get().strip())
        entry = (self._last_result.entrypoint if self._last_result and self._last_result.entrypoint else "main.py")
        script = out_p / entry
        if not script.is_file():
            messagebox.showerror("Entrypoint Not Found", f"Could not find {script}")
            return
        try:
            if getattr(sys, "frozen", False):
                # Launch using our OWN bundled Python + Tkinter runtime (ZERO Python required on target PC!)
                subprocess.Popen([sys.executable, "--launch-app", str(script)], cwd=str(out_p))
            else:
                subprocess.Popen([sys.executable, str(script)], cwd=str(out_p))
        except Exception as e:
            messagebox.showerror("Launch Failed", str(e))

    def _run_generated_tests(self) -> None:
        out_p = Path(self.out_var.get().strip())
        if not (out_p / "tests").is_dir():
            messagebox.showwarning("No Tests Found", f"No 'tests/' folder found in {out_p}")
            return
        self._append_log(f"\n[TEST] Running unit tests in {out_p}...")
        def _run() -> None:
            cmd = (
                [sys.executable, "--run-tests", str(out_p)]
                if getattr(sys, "frozen", False)
                else [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
            )
            proc = subprocess.run(cmd, cwd=str(out_p), capture_output=True, text=True, timeout=45)
            out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
            self._append_log(out.strip())
            self._append_log(f"[TEST] Exit Code: {proc.returncode}")
        threading.Thread(target=_run, daemon=True).start()

    def _open_output_dir(self) -> None:
        out_p = Path(self.out_var.get().strip())
        out_p.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(out_p))


def launch_gui() -> None:
    app = CodeAgentApp()
    app.mainloop()
