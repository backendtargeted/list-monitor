from __future__ import annotations

import csv
from pathlib import Path

from .models import AgentPerformance, ListStats, OutboundInterval, PauseStats


def _parse_hms(value: str) -> int:
    raw = value.strip().strip('"')
    if not raw:
        return 0
    parts = raw.split(":")
    if len(parts) != 3:
        return 0
    try:
        hours, minutes, seconds = (int(p) for p in parts)
    except ValueError:
        return 0
    return (hours * 3600) + (minutes * 60) + seconds


def _parse_percent(value: str) -> float:
    raw = value.strip().strip('"').replace("%", "")
    try:
        return float(raw)
    except ValueError:
        return 0.0


def parse_list_detail_stats(path: str | Path) -> list[ListStats]:
    """Parse AST_LISTS Per List Detail Stats block format."""
    rows: list[ListStats] = []
    current: ListStats | None = None
    in_status_breakdown = False

    with open(path, "r", encoding="utf-8", newline="") as infile:
        reader = csv.reader(infile)
        for row in reader:
            if not row:
                continue

            first = row[0].strip() if row else ""
            if first.startswith("LIST ID:"):
                if current:
                    rows.append(current)
                list_id = first.replace("LIST ID:", "").strip()
                list_name = row[1].strip() if len(row) > 1 else ""
                status = row[2].strip().upper() if len(row) > 2 else "INACTIVE"
                current = ListStats(
                    list_id=list_id,
                    name=list_name,
                    is_active=(status == "ACTIVE"),
                )
                in_status_breakdown = False
                continue

            if current is None:
                continue

            if first == "TOTAL LEADS:" and len(row) > 1:
                try:
                    current.total_leads = int(row[1].strip())
                except ValueError:
                    current.total_leads = 0
                continue

            if first == "Human Answer:" and len(row) > 2:
                current.human_answer_pct = _parse_percent(row[2])
                continue

            if first == "STATUS BREAKDOWN:":
                in_status_breakdown = True
                continue

            if in_status_breakdown:
                if first == "TOTAL:":
                    in_status_breakdown = False
                    continue
                if len(row) >= 3:
                    status_code = row[0].strip().upper()
                    try:
                        count = int(row[2].strip())
                    except ValueError:
                        count = 0
                    if status_code == "NA":
                        current.na_count = count
                    # Treat READY as hopper-fresh proxy if NEW is unavailable
                    if status_code in {"NEW", "READY"}:
                        current.new_count = count

    if current:
        rows.append(current)
    return rows


def parse_agent_performance(path: str | Path) -> list[AgentPerformance]:
    rows: list[AgentPerformance] = []
    with open(path, "r", encoding="utf-8", newline="") as infile:
        reader = csv.reader(infile)
        header: list[str] | None = None
        for row in reader:
            if not row:
                continue
            if row and row[0].strip() == "USER NAME":
                header = [col.strip() for col in row]
                continue
            if header is None:
                continue
            if row[0].strip() == "" and len(row) > 2 and row[2].strip() == "TOTALS":
                continue

            index = {name: i for i, name in enumerate(header)}
            user_name = row[index["USER NAME"]].strip() if "USER NAME" in index and len(row) > index["USER NAME"] else ""
            agent_id = row[index["ID"]].strip() if "ID" in index and len(row) > index["ID"] else user_name
            user_group = row[index["CURRENT USER GROUP"]].strip() if "CURRENT USER GROUP" in index and len(row) > index["CURRENT USER GROUP"] else ""
            waitavg_text = row[index["WAITAVG"]].strip() if "WAITAVG" in index and len(row) > index["WAITAVG"] else "0:00:00"

            if not user_name:
                continue

            rows.append(
                AgentPerformance(
                    agent_id=agent_id,
                    user_group=user_group,
                    wait_avg_seconds=_parse_hms(waitavg_text),
                )
            )
    return rows


def parse_pause_breakdown(path: str | Path) -> list[PauseStats]:
    rows: list[PauseStats] = []
    with open(path, "r", encoding="utf-8", newline="") as infile:
        reader = csv.reader(infile)
        header: list[str] | None = None
        for row in reader:
            if not row:
                continue
            if row and row[0].strip() == "USER NAME":
                header = [col.strip() for col in row]
                continue
            if header is None:
                continue
            if row[0].strip() == "" and len(row) > 2 and row[2].strip() == "TOTALS":
                continue

            index = {name: i for i, name in enumerate(header)}
            user_name = row[index["USER NAME"]].strip() if "USER NAME" in index and len(row) > index["USER NAME"] else ""
            agent_id = row[index["ID"]].strip() if "ID" in index and len(row) > index["ID"] else user_name
            user_group = row[index["CURRENT USER GROUP"]].strip() if "CURRENT USER GROUP" in index and len(row) > index["CURRENT USER GROUP"] else ""
            nonpause = row[index["NONPAUSE"]].strip() if "NONPAUSE" in index and len(row) > index["NONPAUSE"] else "0:00:00"
            pause = row[index["PAUSE"]].strip() if "PAUSE" in index and len(row) > index["PAUSE"] else "0:00:00"
            ready = row[index["READY"]].strip() if "READY" in index and len(row) > index["READY"] else "0:00:00"

            if not user_name:
                continue

            rows.append(
                PauseStats(
                    agent_id=agent_id,
                    user_group=user_group,
                    nonpause_seconds=_parse_hms(nonpause),
                    pause_seconds=_parse_hms(pause),
                    ready_seconds=_parse_hms(ready),
                )
            )
    return rows


def parse_outbound_summary(path: str | Path) -> list[OutboundInterval]:
    rows: list[OutboundInterval] = []
    with open(path, "r", encoding="utf-8", newline="") as infile:
        reader = csv.reader(infile)
        in_interval_breakdown = False
        for row in reader:
            if not row:
                continue
            first = row[0].strip()
            if first == "INTERVAL BREAKDOWN:":
                in_interval_breakdown = True
                continue
            if not in_interval_breakdown:
                continue
            if first in {"INTERVAL", "TOTALS"}:
                continue
            if not first.isdigit():
                continue

            total_calls = 0
            if len(row) > 1:
                try:
                    total_calls = int(row[1].strip())
                except ValueError:
                    total_calls = 0

            no_answer_pct = _parse_percent(row[6]) if len(row) > 6 else 0.0
            drop_pct = _parse_percent(row[7]) if len(row) > 7 else 0.0

            rows.append(
                OutboundInterval(
                    interval=first,
                    total_calls=total_calls,
                    no_answer_pct=no_answer_pct,
                    drop_pct=drop_pct,
                )
            )
    return rows
