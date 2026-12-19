"""Plain data structures shared across the app."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Evidence:
    """One citable line of the user's data (a note line, a CSV row or a calendar event)."""

    id: str               # e.g. "N12", "C5", "E3"
    source: str           # file name it came from
    kind: str             # "note" | "csv" | "calendar"
    text: str             # the exact content shown to the user as proof
    date: Optional[str] = None  # ISO date "YYYY-MM-DD" when known
    amount: Optional[float] = None  # numeric amount for CSV rows, when found
    hours: Optional[float] = None   # duration for calendar events, when known
    fields: tuple = ()              # CSV rows: every value, in header order (compact prompt form)
    header: tuple = ()              # CSV rows: the column names

    @property
    def month(self) -> Optional[str]:
        return self.date[:7] if self.date else None


@dataclass
class Insight:
    id: str
    title: str
    kind: str                 # pattern | turning_point | blind_spot
    detail: str
    evidence_ids: list[str]
    confidence: str           # strong | moderate | thin
    confidence_reason: str = ""
    months: list[str] = field(default_factory=list)
    unsupported: bool = False  # model cited nothing that exists in the data
    dropped_ids: list[str] = field(default_factory=list)  # ids the model invented
    private: bool = False
    retracted: bool = False
    history: list[str] = field(default_factory=list)  # log of challenges / edits
