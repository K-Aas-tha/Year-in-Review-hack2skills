"""Privacy rules for the shareable story, enforced in code (not just in the prompt)."""
from __future__ import annotations

import re

from .models import Evidence, Insight


def private_evidence_ids(evidence: list[Evidence], private_sources: set[str]) -> set[str]:
    return {e.id for e in evidence if e.source in private_sources}


def shareable_insights(insights: list[Insight], private_ids: set[str]) -> list[Insight]:
    """Drop insights marked private, retracted ones, and ones built only on private evidence."""
    result = []
    for ins in insights:
        if ins.private or ins.retracted:
            continue
        public_ids = [i for i in ins.evidence_ids if i not in private_ids]
        if ins.evidence_ids and not public_ids:
            continue
        result.append(ins)
    return result


def _fragments(text: str, size: int = 6) -> set[str]:
    words = re.findall(r"\w+", text.lower())
    return {" ".join(words[i:i + size]) for i in range(0, max(len(words) - size + 1, 0))}


def find_leaks(story: str, private_texts: list[str], private_ids: set[str]) -> list[str]:
    """Return private evidence ids or 6-word phrases from private evidence that appear in the story."""
    leaks: list[str] = []
    story_l = story.lower()
    story_frags = _fragments(story)
    for pid in sorted(private_ids):
        if re.search(rf"\b{re.escape(pid.lower())}\b", story_l):
            leaks.append(pid)
    for text in private_texts:
        overlap = _fragments(text) & story_frags
        if overlap:
            leaks.append(sorted(overlap)[0])
    return leaks


def redact(story: str, leaks: list[str]) -> str:
    """Replace leaked ids/phrases with [private]. Phrases are matched loosely across punctuation."""
    for leak in leaks:
        words = leak.split()
        pattern = r"\b" + r"\W+".join(re.escape(w) for w in words) + r"\b"
        story = re.sub(pattern, "[private]", story, flags=re.IGNORECASE)
    return story
