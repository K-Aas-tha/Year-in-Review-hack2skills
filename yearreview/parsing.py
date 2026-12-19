"""Turn uploaded files (notes, CSV exports, .ics calendars) into citable Evidence items.

Every item gets a short stable id (N = note line, C = CSV row, E = calendar event)
so the AI can cite it and the UI can show the exact line it came from.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime
from typing import Iterable, Optional

from .models import Evidence

MAX_TEXT_LEN = 400  # characters kept per note line or event
MAX_ROW_LEN = 900   # CSV rows keep more, so no column (e.g. a blocker reason) is cut off

_MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}
_MONTHS.update({k[:3]: v for k, v in list(_MONTHS.items())})

_ISO_RE = re.compile(r"\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b")
_DMY_RE = re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](20\d{2})\b")
_MONTH_NAME_RE = re.compile(
    r"\b(\d{1,2})?\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})?,?\s*(20\d{2})?\b",
    re.IGNORECASE)
_AMOUNT_COL_HINTS = ("amount", "amt", "cost", "price", "spent", "total", "value", "debit")
_DATE_COL_HINTS = ("date", "time", "day", "when", "timestamp")


def _valid(y: int, m: int, d: int) -> Optional[str]:
    try:
        return datetime(y, m, d).strftime("%Y-%m-%d")
    except ValueError:
        return None


def find_date(text: str, default_year: Optional[int] = None) -> Optional[str]:
    """Return the first date found in text as YYYY-MM-DD (day 01 when only a month is known)."""
    m = _ISO_RE.search(text)
    if m:
        return _valid(int(m[1]), int(m[2]), int(m[3]))
    m = _DMY_RE.search(text)
    if m:  # assume day-month-year (common in India); fall back to month-day-year
        return _valid(int(m[3]), int(m[2]), int(m[1])) or _valid(int(m[3]), int(m[1]), int(m[2]))
    for m in _MONTH_NAME_RE.finditer(text):
        month = _MONTHS.get(m[2].lower()[:3])
        year = int(m[4]) if m[4] else default_year
        if not month or not year:
            continue
        day = int(m[1] or m[3] or 1)
        return _valid(year, month, day) or _valid(year, month, 1)
    return None


def _clip(text: str, limit: int = MAX_TEXT_LEN) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


class _Counter:
    def __init__(self) -> None:
        self.counts = {"N": 0, "C": 0, "E": 0}

    def next(self, prefix: str) -> str:
        self.counts[prefix] += 1
        return f"{prefix}{self.counts[prefix]}"


def parse_notes(name: str, content: str, ids: _Counter, default_year: Optional[int] = None) -> list[Evidence]:
    """Each non-empty line is one item. Headings like '## March 2026' set the date context."""
    items: list[Evidence] = []
    context_date: Optional[str] = None
    for raw in content.splitlines():
        line = raw.strip().lstrip("-*•").strip()
        if not line:
            continue
        found = find_date(line, default_year)
        if raw.lstrip().startswith("#"):
            if found:
                context_date = found
                if not default_year:
                    default_year = int(found[:4])
            continue  # headings only set context
        if found and not default_year:
            default_year = int(found[:4])
        items.append(Evidence(id=ids.next("N"), source=name, kind="note",
                              text=_clip(line), date=found or context_date))
        if found:
            context_date = found
    return items


def _to_float(value: str) -> Optional[float]:
    cleaned = re.sub(r"[^\d.\-]", "", value or "")
    if cleaned in ("", "-", ".", "-."):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_csv(name: str, content: str, ids: _Counter) -> list[Evidence]:
    """Each row is one item. Date and amount columns are detected by header name."""
    reader = csv.DictReader(io.StringIO(content))
    headers = [h for h in (reader.fieldnames or []) if h]
    date_cols = [h for h in headers if any(k in h.lower() for k in _DATE_COL_HINTS)]
    amount_cols = [h for h in headers if any(k in h.lower() for k in _AMOUNT_COL_HINTS)]
    hour_cols = sorted([h for h in headers if "hour" in h.lower()], key=lambda h: "actual" not in h.lower())
    items: list[Evidence] = []
    for row in reader:
        values = {k: (v or "").strip() for k, v in row.items() if k}
        if not any(values.values()):
            continue
        date = None
        for col in date_cols or headers:
            date = find_date(values.get(col, ""))
            if date:
                break
        amount = None
        for col in amount_cols:
            amount = _to_float(values.get(col, ""))
            if amount is not None:
                break
        hours = None
        for col in hour_cols:
            hours = _to_float(values.get(col, ""))
            if hours is not None:
                break
        text = "; ".join(f"{k}: {v}" for k, v in values.items() if v)
        items.append(Evidence(id=ids.next("C"), source=name, kind="csv",
                              text=_clip(text, MAX_ROW_LEN), date=date, amount=amount, hours=hours,
                              fields=tuple(_clip(values.get(h, ""), 120) for h in headers),
                              header=tuple(headers)))
    return items


def _unfold_ics(content: str) -> list[str]:
    lines: list[str] = []
    for raw in content.splitlines():
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw.rstrip("\r"))
    return lines


def _ics_datetime(value: str) -> Optional[datetime]:
    value = value.strip().rstrip("Z")
    for fmt in ("%Y%m%dT%H%M%S", "%Y%m%dT%H%M", "%Y%m%d"):
        try:
            return datetime.strptime(value[: len(datetime(2000, 1, 1).strftime(fmt))], fmt)
        except ValueError:
            continue
    return None


def _ics_unescape(value: str) -> str:
    return value.replace("\\n", " ").replace("\\N", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def parse_ics(name: str, content: str, ids: _Counter) -> list[Evidence]:
    """Each VEVENT is one item, with its duration in hours when start and end are known."""
    items: list[Evidence] = []
    event: Optional[dict] = None
    for line in _unfold_ics(content):
        if line == "BEGIN:VEVENT":
            event = {}
        elif line == "END:VEVENT" and event is not None:
            start = _ics_datetime(event.get("DTSTART", ""))
            end = _ics_datetime(event.get("DTEND", ""))
            hours = round((end - start).total_seconds() / 3600, 2) if start and end and end > start else None
            parts = [event.get("SUMMARY", "(untitled event)")]
            if start:
                parts.append(start.strftime("%Y-%m-%d %H:%M") if "T" in event.get("DTSTART", "") else start.strftime("%Y-%m-%d"))
            if hours:
                parts.append(f"{hours:g}h")
            if event.get("LOCATION"):
                parts.append(f"at {event['LOCATION']}")
            if event.get("DESCRIPTION"):
                parts.append(f"- {event['DESCRIPTION']}")
            items.append(Evidence(id=ids.next("E"), source=name, kind="calendar",
                                  text=_clip(" | ".join(parts)),
                                  date=start.strftime("%Y-%m-%d") if start else None,
                                  hours=hours))
            event = None
        elif event is not None and ":" in line:
            key, value = line.split(":", 1)
            event[key.split(";", 1)[0].upper()] = _ics_unescape(value)
    return items


def parse_files(files: Iterable[tuple[str, str]]) -> list[Evidence]:
    """Parse (file_name, text_content) pairs into one evidence list with unique ids."""
    ids = _Counter()
    evidence: list[Evidence] = []
    for name, content in files:
        lower = name.lower()
        if lower.endswith(".csv"):
            evidence.extend(parse_csv(name, content, ids))
        elif lower.endswith(".ics"):
            evidence.extend(parse_ics(name, content, ids))
        else:
            evidence.extend(parse_notes(name, content, ids))
    return evidence
