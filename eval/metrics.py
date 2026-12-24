"""Metrics for the evaluation harness. Pure functions, no model needed.

Each recording gives: its labels (the injected errors, or "correct") and the API
response (word statuses and findings). Outcomes per labelled error:

- detected: a finding with the same word and the same error type
- unsure: the word was marked unsure or not checked (no claim was made)
- missed: the word was marked checked_ok, or had no matching finding
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

ERROR_TYPES = ("substitution", "deletion", "insertion", "vowel", "madd", "tajweed")
GROUPS = ("man", "woman", "child")


@dataclass
class Cell:
    labelled: int = 0
    detected: int = 0
    unsure: int = 0
    not_checked: int = 0
    missed: int = 0
    correct_recordings: int = 0
    correct_words: int = 0
    false_reject_words: int = 0
    correct_unsure_words: int = 0
    correct_recordings_with_false_reject: int = 0
    outcomes: list = field(default_factory=list)

    def rate(self, num: int, den: int):
        return None if den == 0 else num / den

    def summary(self, min_n: int) -> dict:
        return {
            "labelled_errors": self.labelled,
            "detection_rate": self.rate(self.detected, self.labelled),
            "miss_rate": self.rate(self.missed, self.labelled),
            "unsure_rate_on_errors": self.rate(self.unsure, self.labelled),
            "not_checked_rate_on_errors": self.rate(self.not_checked, self.labelled),
            "correct_recordings": self.correct_recordings,
            "false_reject_word_rate": self.rate(self.false_reject_words, self.correct_words),
            "false_reject_recording_rate": self.rate(self.correct_recordings_with_false_reject,
                                                     self.correct_recordings),
            "unsure_rate_on_correct_words": self.rate(self.correct_unsure_words, self.correct_words),
            "low_sample": self.labelled < min_n,
        }


def normalise_labels(raw) -> list[dict]:
    """Accept "correct", an empty list, or a list of {type, word_index, letter}."""
    if raw is None or raw == "correct" or raw == []:
        return []
    if isinstance(raw, str):
        raise ValueError("labels must be \"correct\" or a list")
    out = []
    for item in raw:
        if item.get("type") not in ERROR_TYPES:
            raise ValueError(f"unknown error type: {item.get('type')!r}")
        out.append({"type": item["type"], "word_index": int(item["word_index"]),
                    "letter": item.get("letter", "")})
    return out


def _outcome(label: dict, response: dict) -> str:
    words = {w["index"]: w for w in response["words"]}
    word = words.get(label["word_index"])
    if word is None:
        return "missed"
    matched = any(f["word_index"] == label["word_index"] and f["error_type"] == label["type"]
                  for f in response["findings"])
    if matched:
        return "detected"
    if word["status"] == "not_checked":
        return "not_checked"
    if word["status"] == "unsure":
        return "unsure"
    return "missed"


def add_recording(cells: dict, group: str, labels, response: dict) -> None:
    """Add one recording to the cells for each error type it carries, and to the group total.
    A correct recording (no labels) only counts towards false rejects."""
    words = response["words"]
    labels = normalise_labels(labels)
    if not labels:
        c = cells[("all", group)]
        c.correct_recordings += 1
        c.correct_words += len(words)
        flagged = sum(1 for w in words if w["status"] == "error")
        c.false_reject_words += flagged
        c.correct_unsure_words += sum(1 for w in words if w["status"] in ("unsure", "not_checked"))
        if flagged:
            c.correct_recordings_with_false_reject += 1
        return
    for label in labels:
        outcome = _outcome(label, response)
        for key in (("all", group), (f"type:{label['type']}", group)):
            c = cells[key]
            c.labelled += 1
            setattr(c, outcome, getattr(c, outcome) + 1)
            c.outcomes.append(outcome)


def group_cells(recordings) -> dict:
    """recordings: list of (group, labels, response). Returns {(row, group): Cell}."""
    cells: dict = defaultdict(Cell)
    for group, labels, response in recordings:
        add_recording(cells, group, labels, response)
    return cells


def report(recordings, min_n: int = 30) -> dict:
    cells = group_cells(recordings)
    rows = ["all"] + [f"type:{t}" for t in ERROR_TYPES]
    table = {}
    for row in rows:
        table[row] = {}
        for group in GROUPS:
            if (row, group) in cells:
                table[row][group] = cells[(row, group)].summary(min_n)
            else:
                table[row][group] = Cell().summary(min_n)
    return {"min_n_per_cell": min_n, "rows": table}


def _pct(x) -> str:
    return "no data" if x is None else f"{x * 100:.1f}%"


def to_markdown(rep: dict) -> str:
    lines = [
        "# Evaluation report",
        "",
        f"Minimum labelled errors per cell before a rate is trusted: {rep['min_n_per_cell']}.",
        "Cells marked (low N) are too small to say anything yet.",
        "A rate with no data is shown as \"no data\", never as 0%.",
        "",
    ]
    for row, groups in rep["rows"].items():
        lines += [f"## {row}", "",
                  "| group | labelled | detection | miss | unsure | not checked | correct recs | false-reject (words) | false-reject (recordings) | unsure on correct |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for group, s in groups.items():
            n = f"{s['labelled_errors']}" + (" (low N)" if s["low_sample"] and s["labelled_errors"] else "")
            lines.append(
                f"| {group} | {n} | {_pct(s['detection_rate'])} | {_pct(s['miss_rate'])} | "
                f"{_pct(s['unsure_rate_on_errors'])} | {_pct(s['not_checked_rate_on_errors'])} | "
                f"{s['correct_recordings']} | {_pct(s['false_reject_word_rate'])} | "
                f"{_pct(s['false_reject_recording_rate'])} | {_pct(s['unsure_rate_on_correct_words'])} |")
        lines.append("")
    return "\n".join(lines)
