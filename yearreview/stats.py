"""Deterministic numbers about the year. These are computed in code, not by the AI,
so the charts and the 'busiest month' facts are always exact."""
from __future__ import annotations

from collections import defaultdict

from .models import Evidence


def monthly_stats(evidence: list[Evidence]) -> dict[str, dict[str, float]]:
    """Per month (YYYY-MM): records, notes, events, CSV rows, hours (calendar + logged) and money total."""
    stats: dict[str, dict[str, float]] = defaultdict(
        lambda: {"records": 0, "notes": 0, "events": 0, "event_hours": 0.0, "csv_rows": 0, "amount_total": 0.0})
    for item in evidence:
        if not item.month:
            continue
        row = stats[item.month]
        row["records"] += 1
        if item.kind == "note":
            row["notes"] += 1
        elif item.kind == "calendar":
            row["events"] += 1
            row["event_hours"] += item.hours or 0.0
        elif item.kind == "csv":
            row["csv_rows"] += 1
            row["amount_total"] += item.amount or 0.0
            row["event_hours"] += item.hours or 0.0  # e.g. hours logged on a task
    return {m: {k: round(v, 2) for k, v in stats[m].items()} for m in sorted(stats)}


def stats_summary(stats: dict[str, dict[str, float]]) -> str:
    """Short text version of the stats for the AI prompt."""
    if not stats:
        return "No dated records."
    lines = [f"{m}: notes={s['notes']:g}, events={s['events']:g}, event_hours={s['event_hours']:g}, "
             f"csv_rows={s['csv_rows']:g}, amount_total={s['amount_total']:g}" for m, s in stats.items()]
    return "\n".join(lines)


def coverage(evidence: list[Evidence]) -> dict[str, int]:
    return {
        "total": len(evidence),
        "dated": sum(1 for e in evidence if e.date),
        "notes": sum(1 for e in evidence if e.kind == "note"),
        "csv": sum(1 for e in evidence if e.kind == "csv"),
        "calendar": sum(1 for e in evidence if e.kind == "calendar"),
    }
