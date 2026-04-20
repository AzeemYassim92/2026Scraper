from __future__ import annotations

import re
from collections import defaultdict
from typing import Iterable


def slugify(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


_NUMBER_RE = re.compile(r"-?\d+(?:,\d{3})*")
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)%")


def first_int(text: str) -> int | None:
    match = _NUMBER_RE.search(text)
    if not match:
        return None
    return int(match.group(0).replace(",", ""))


def extract_money_from_text(text: str, label: str) -> int | None:
    pattern = re.compile(rf"{re.escape(label)}\s*:?\s*\$?(\d+(?:,\d{{3}})*)", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def extract_label_value(text: str, label: str) -> str | None:
    pattern = re.compile(rf"{re.escape(label)}\s*:?\s*(.+)", re.IGNORECASE)
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            return m.group(1).strip()
    return None


def extract_percent_for_target(text: str, target_plus: int) -> float | None:
    pattern = re.compile(
        rf"(\d+(?:\.\d+)?)%\s*Refine\s*to\s*\+{target_plus}",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if match:
        return float(match.group(1))
    return None


def aggregate_ingredient_rows(rows: Iterable[tuple[str, int]]) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for name, qty in rows:
        totals[name] += qty
    return dict(totals)


def safe_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
