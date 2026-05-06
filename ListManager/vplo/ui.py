from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .engine import campaign_status_color, evaluate_campaign
from .models import AnalysisResult, ListStats
from .parsers import (
    parse_agent_performance,
    parse_list_detail_stats,
    parse_outbound_summary,
    parse_pause_breakdown,
)

ACTION_PRIORITY = {
    "DEACTIVATE": 0,
    "INCREASE_DELAY_7200S": 1,
    "MANAGEMENT_INTERVENTION": 2,
    "MAINTAIN": 3,
    "NO_ACTION_INACTIVE": 4,
}


class VPLOApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Vicidial Performance & List Optimizer (VPLO)")
        self.root.geometry("1200x760")

        self.list_rows: list[ListStats] = []
        self.agent_rows = []
        self.pause_rows = []
        self.outbound_rows = []
        self.analysis: AnalysisResult | None = None
        self.files: dict[str, Path] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        top = ttk.LabelFrame(self.root, text="Input Reports", padding=8)
        top.pack(fill="x", padx=8, pady=8)
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=1)

        self.file_labels: dict[str, ttk.Label] = {}
        report_keys = [
            ("lists", "AST_LISTS (Per List Detail)"),
            ("agent", "AGENT_PERFORMANCE_DETAIL"),
            ("pause", "AST_PAUSE_CODE_BREAKDOWN"),
            ("outbound", "AST_OUTBOUNDsummary_interval"),
        ]
        for idx, (key, title) in enumerate(report_keys):
            row_idx = idx // 2
            col_idx = idx % 2
            card = ttk.Frame(top, padding=(6, 4))
            card.grid(row=row_idx, column=col_idx, padx=6, pady=4, sticky="ew")
            card.columnconfigure(0, weight=1)

            ttk.Button(
                card,
                text=f"Load {title}",
                command=lambda k=key: self._pick_file(k),
            ).grid(row=0, column=0, sticky="w")

            lbl = ttk.Label(card, text="No file selected")
            lbl.grid(row=1, column=0, sticky="w", pady=(4, 0))
            self.file_labels[key] = lbl

        ttk.Button(top, text="Run Analysis", command=self.run_analysis).grid(
            row=2,
            column=0,
            columnspan=2,
            padx=8,
            pady=(8, 4),
            sticky="ew",
        )

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.dashboard_tab = ttk.Frame(self.tabs)
        self.list_tab = ttk.Frame(self.tabs)
        self.agent_tab = ttk.Frame(self.tabs)
        self.log_tab = ttk.Frame(self.tabs)

        self.tabs.add(self.dashboard_tab, text="Dashboard")
        self.tabs.add(self.list_tab, text="List Auditor")
        self.tabs.add(self.agent_tab, text="Agent/Pause Monitor")
        self.tabs.add(self.log_tab, text="Optimization Log")

        self._build_dashboard()
        self._build_list_tab()
        self._build_agent_tab()
        self._build_log_tab()

    def _build_dashboard(self) -> None:
        frame = ttk.Frame(self.dashboard_tab, padding=20)
        frame.pack(fill="both", expand=True)
        self.status_label = tk.Label(frame, text="Awaiting analysis", font=("Arial", 24, "bold"), bg="gray", fg="white", padx=20, pady=20)
        self.status_label.pack(fill="x", pady=10)
        self.kpi_label = ttk.Label(frame, text="Load reports and click Run Analysis.", font=("Arial", 12))
        self.kpi_label.pack(anchor="w", pady=8)

    def _build_list_tab(self) -> None:
        columns = ("list_id", "name", "active", "human_answer", "na_count", "new_count", "fix")
        self.list_tree = ttk.Treeview(self.list_tab, columns=columns, show="headings")
        headings = {
            "list_id": "List ID",
            "name": "Name",
            "active": "Status",
            "human_answer": "Human Answer %",
            "na_count": "NA",
            "new_count": "NEW/READY",
            "fix": "Recommended Fix",
        }
        for col in columns:
            self.list_tree.heading(col, text=headings[col])
            self.list_tree.column(col, width=130, anchor="center")
        self.list_tree.column("name", width=240, anchor="w")
        self.list_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.list_tree.tag_configure("toxic", background="#ffcccc")
        self.list_tree.tag_configure("normal", background="#ccffcc")

    def _build_agent_tab(self) -> None:
        columns = ("agent_id", "group", "wait_avg", "ready_sec", "pause_sec")
        self.agent_tree = ttk.Treeview(self.agent_tab, columns=columns, show="headings")
        for col, title in {
            "agent_id": "Agent",
            "group": "Group",
            "wait_avg": "WAITAVG (s)",
            "ready_sec": "READY (s)",
            "pause_sec": "PAUSE (s)",
        }.items():
            self.agent_tree.heading(col, text=title)
            self.agent_tree.column(col, width=150, anchor="center")
        self.agent_tree.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_log_tab(self) -> None:
        self.log_text = tk.Text(self.log_tab, wrap="word", font=("Courier", 10))
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _pick_file(self, key: str) -> None:
        path = filedialog.askopenfilename(title=f"Select {key} report")
        if not path:
            return
        p = Path(path)
        self.files[key] = p
        self.file_labels[key].configure(text=p.name)

    def run_analysis(self) -> None:
        try:
            self.list_rows = parse_list_detail_stats(self.files["lists"])
            self.agent_rows = parse_agent_performance(self.files["agent"])
            self.pause_rows = parse_pause_breakdown(self.files["pause"])
            self.outbound_rows = parse_outbound_summary(self.files["outbound"])
        except KeyError as exc:
            missing = str(exc).strip("'")
            messagebox.showwarning("Missing report", f"Please load the {missing} report before analysis.")
            return
        except Exception as exc:  # pragma: no cover - GUI-facing safety
            messagebox.showerror("Parsing error", f"Could not parse reports: {exc}")
            return

        self.analysis = evaluate_campaign(self.list_rows, self.agent_rows, self.pause_rows, self.outbound_rows)
        self._refresh_dashboard()
        self._refresh_lists()
        self._refresh_agents()
        self._refresh_log()

    def _refresh_dashboard(self) -> None:
        if not self.analysis:
            return
        metrics = self.analysis.metrics
        color = campaign_status_color(metrics)
        text = "HEALTHY" if color == "green" else "WARNING" if color == "goldenrod" else "CRITICAL"
        self.status_label.configure(text=f"Campaign Status: {text}", bg=color)
        self.kpi_label.configure(
            text=(
                f"Avg Wait: {metrics.average_wait_seconds:.1f}s (target < 15s) | "
                f"READY Share: {metrics.ready_share:.1%} | "
                f"Active Lists: {metrics.active_list_count} | Toxic Lists: {metrics.toxic_list_count}"
            )
        )

    def _refresh_lists(self) -> None:
        for item in self.list_tree.get_children():
            self.list_tree.delete(item)
        toxic_ids = {
            rec.list_id
            for rec in (self.analysis.recommendations if self.analysis else [])
            if rec.action == "DEACTIVATE" and rec.list_id
        }
        action_by_list = {}
        for rec in (self.analysis.recommendations if self.analysis else []):
            if not rec.list_id:
                continue
            current = action_by_list.get(rec.list_id)
            if current is None:
                action_by_list[rec.list_id] = rec.action
                continue
            if ACTION_PRIORITY.get(rec.action, 99) < ACTION_PRIORITY.get(current, 99):
                action_by_list[rec.list_id] = rec.action

        for row in self.list_rows:
            tag = "toxic" if row.list_id in toxic_ids else "normal"
            if row.is_active:
                action_text = action_by_list.get(row.list_id, "MAINTAIN")
            else:
                action_text = "NO_ACTION_INACTIVE"
            self.list_tree.insert(
                "",
                "end",
                values=(
                    row.list_id,
                    row.name,
                    "ACTIVE" if row.is_active else "INACTIVE",
                    f"{row.human_answer_pct:.2f}",
                    row.na_count,
                    row.new_count,
                    action_text,
                ),
                tags=(tag,),
            )

    def _refresh_agents(self) -> None:
        for item in self.agent_tree.get_children():
            self.agent_tree.delete(item)
        pause_by_agent = {p.agent_id: p for p in self.pause_rows}
        for agent in self.agent_rows:
            pause = pause_by_agent.get(agent.agent_id)
            self.agent_tree.insert(
                "",
                "end",
                values=(
                    agent.agent_id,
                    agent.user_group,
                    agent.wait_avg_seconds,
                    pause.ready_seconds if pause else 0,
                    pause.pause_seconds if pause else 0,
                ),
            )

    def _refresh_log(self) -> None:
        self.log_text.delete("1.0", tk.END)
        if not self.analysis:
            return
        self.log_text.insert(tk.END, "Daily Action Plan\n")
        self.log_text.insert(tk.END, "-" * 80 + "\n")
        for idx, rec in enumerate(self.analysis.recommendations, start=1):
            target = f" [List {rec.list_id}]" if rec.list_id else ""
            self.log_text.insert(tk.END, f"{idx}. {rec.severity} - {rec.action}{target}\n")
            self.log_text.insert(tk.END, f"   {rec.reason}\n")
