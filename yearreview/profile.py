"""Exact facts about CSV columns, computed in code so the AI never has to count.

Numeric columns get a per-month average; low-cardinality text columns (status, category,
blocker reason...) get counts. The result is shown in the UI and given to the AI as ground truth.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from .models import Evidence

MAX_CATEGORIES = 12


def _num(v: str):
    try:
        return float(v.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def csv_profile(evidence: list[Evidence]) -> dict:
    """{source: {"rows": n, "categorical": {col: Counter}, "numeric": {col: {month: mean}}}}"""
    by_source: dict[str, list[Evidence]] = defaultdict(list)
    for e in evidence:
        if e.kind == "csv" and e.header:
            by_source[e.source].append(e)
    result = {}
    for source, rows in by_source.items():
        header = rows[0].header
        cat, num = {}, {}
        for i, col in enumerate(header):
            values = [r.fields[i] for r in rows if i < len(r.fields) and r.fields[i]]
            if not values or any(k in col.lower() for k in ("date", "id", "title", "description")):
                continue
            nums = [_num(v) for v in values]
            if sum(n is not None for n in nums) >= 0.8 * len(values):
                per_month = defaultdict(list)
                for r, n in zip(rows, (_num(r.fields[i]) if i < len(r.fields) else None for r in rows)):
                    if n is not None and r.month:
                        per_month[r.month].append(n)
                num[col] = {m: round(sum(v) / len(v), 2) for m, v in sorted(per_month.items())}
            else:
                counts = Counter(values)
                if len(counts) <= MAX_CATEGORIES:
                    cat[col] = counts
        result[source] = {"rows": len(rows), "categorical": cat, "numeric": num}
    return result


def profile_summary(profile: dict) -> str:
    """Compact text for the prompt."""
    lines = []
    for source, p in profile.items():
        lines.append(f"{source} ({p['rows']} rows)")
        for col, counts in p["categorical"].items():
            lines.append(f"  {col}: " + ", ".join(f"{k}={v}" for k, v in counts.most_common()))
        for col, months in p["numeric"].items():
            lines.append(f"  avg {col} by month: " + ", ".join(f"{m}={v:g}" for m, v in months.items()))
    return "\n".join(lines)
