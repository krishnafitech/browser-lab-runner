"""Makes one budget file with planted typing errors and real changes. Every name and number is invented.

A budget line is one cost center and account: twelve months of last year (p01 to p12), twelve months of the new
budget (b01 to b12), and sometimes a comment of the person who typed it. Amounts are in INR thousand.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

VERSION = "1.0"
MONTHS = range(12)
CENTERS = [f"CC{100 + i}" for i in range(50)]
# account: usual month, noise from month to month, strength of the season
ACCOUNTS = {
    "Salaries": (2400, 0.02, 0.0), "Contractors": (500, 0.15, 0.0), "Travel": (260, 0.25, 0.4),
    "Software": (420, 0.05, 0.0), "Marketing": (600, 0.30, 0.5), "Training": (120, 0.35, 0.2),
    "Rent": (900, 0.00, 0.0), "Utilities": (180, 0.10, 0.3), "Professional Fees": (300, 0.30, 0.0),
    "Insurance": (150, 0.03, 0.0),   # paid once a year, so eleven months are 0
}

# Each kind of typing error, and how many lines of a file have it.
ERRORS = {"extra zero": 8, "missing zero": 8, "sign flipped": 6, "year in one month": 8, "months shifted": 8,
          "digits swapped": 8, "line pasted twice": 7, "typed in lakh": 7}
# Each kind of real change. None of them is a mistake.
CHANGES = {"new project": 14, "cost cut": 14, "new line": 12, "starts in the year": 12, "ends in the year": 12,
           "one-time cost": 16, "price step": 12, "payment moved": 8}

FITTING = {
    "new project": ["new project approved", "team doubles for the rollout", "new product line starts in January"],
    "cost cut": ["reduced after the review", "two contracts ended", "savings program"],
    "new line": ["new cost line", "was booked elsewhere last year", "new requirement"],
    "starts in the year": ["starts later in the year", "contract begins mid year", "new site opens"],
    "ends in the year": ["contract ends", "site closes", "work moves to another team"],
    "one-time cost": ["one-time migration", "conference this month", "one-time legal case", "replacement of old machines"],
    "price step": ["price increase from the supplier", "higher rate after renewal", "more seats from here on"],
    "payment moved": ["renewal date changed", "invoice comes in another month"],
}
PLAIN = ["ok", "as discussed", "see last year", "please check", "final", "same approach as before", "updated"]


def _line(rng: random.Random, account: str) -> tuple[list[int], list[int]]:
    usual, noise, season = ACCOUNTS[account]
    level = usual * math.exp(rng.gauss(0, 0.5))
    growth = rng.gauss(1.05, 0.04)
    if account == "Insurance":
        month, last, new = rng.randrange(12), [0] * 12, [0] * 12
        last[month], new[month] = round(level * 12), round(level * 12 * growth)
        return last, new
    peak = rng.randrange(12)
    shape = [1 + season * math.cos(2 * math.pi * (m - peak) / 12) for m in MONTHS]
    last = [max(1, round(level * s * max(0.15, rng.gauss(1, noise)))) for s in shape]
    new = [max(1, round(level * s * growth * max(0.15, rng.gauss(1, noise * 0.6)))) for s in shape]
    return last, new


def _swap(value: int, rng: random.Random) -> int | None:
    """Two digits next to each other in the wrong order, when that changes the value by 20 percent or more."""
    text, options = str(value), []
    for i in range(len(text) - 1):
        other = int(text[:i] + text[i + 1] + text[i] + text[i + 2:])
        if abs(other - value) >= 0.2 * value and len(str(other)) == len(text):
            options.append(other)
    return rng.choice(options) if options else None


def _error(kind: str, new: list[int], rng: random.Random, other: list[int]) -> tuple[list[int], int | None] | None:
    m, new = rng.randrange(12), new[:]
    if kind == "extra zero":
        new[m] *= 10
    elif kind == "missing zero":
        new[m] = max(1, new[m] // 10)
    elif kind == "sign flipped":
        new[m] = -new[m]
    elif kind == "year in one month":
        new = [sum(new) if i == m else 0 for i in MONTHS]
    elif kind == "months shifted":   # everything one month late: January is empty, December is lost
        return [0] + new[:11], None
    elif kind == "digits swapped":
        swapped = _swap(new[m], rng)
        if swapped is None:
            return None
        new[m] = swapped
    elif kind == "line pasted twice":
        return other[:], None
    elif kind == "typed in lakh":    # 1 lakh is 100 thousand
        return [max(1, round(v / 100)) for v in new], None
    return new, m


def _change(kind: str, last: list[int], new: list[int], rng: random.Random) -> tuple[list[int], list[int], int | None]:
    m, new = rng.randrange(2, 10), new[:]
    if kind == "new project":
        f = rng.uniform(2, 5)
        return last, [round(v * f) for v in new], None
    if kind == "cost cut":
        f = rng.uniform(0.25, 0.6)
        return last, [max(1, round(v * f)) for v in new], None
    if kind == "new line":
        return [0] * 12, new, None
    if kind == "starts in the year":
        return [0] * 12, [v if i >= m else 0 for i, v in enumerate(new)], m
    if kind == "ends in the year":
        return last, [v if i < m else 0 for i, v in enumerate(new)], m
    if kind == "one-time cost":
        new[m] = round(new[m] * rng.uniform(3, 13))
        return last, new, m
    if kind == "price step":
        f = rng.uniform(1.3, 1.8)
        return last, [round(v * f) if i >= m else v for i, v in enumerate(new)], m
    old = max(MONTHS, key=lambda i: new[i])   # payment moved: a yearly payment in another month
    to = rng.choice([i for i in MONTHS if i != old])
    return last, [new[old] if i == to else 0 for i in MONTHS], to


def make(seed: int) -> tuple[list[dict], dict[str, dict]]:
    """The lines of one file, and the answer for each line: label (clean, change or error), kind and month."""
    rng = random.Random(f"budget errors {VERSION} {seed}")
    lines, answers = [], {}
    for center in CENTERS:
        for account in ACCOUNTS:
            last, new = _line(rng, account)
            lines.append({"line": f"{center}-{account}", "cost_center": center, "account": account,
                          "comment": "", "last": last, "new": new})
            answers[lines[-1]["line"]] = {"label": "clean", "kind": "", "month": None}
    free = [l for l in lines if l["account"] != "Insurance"]
    yearly = [l for l in lines if l["account"] == "Insurance"]
    rng.shuffle(free)
    rng.shuffle(yearly)
    by_center = {(l["cost_center"], l["account"]): l["new"][:] for l in lines}

    for kind, count in ERRORS.items():
        while count:
            l = free.pop()
            near = rng.choice([a for a in ACCOUNTS if a not in ("Insurance", l["account"])])
            done = _error(kind, l["new"], rng, by_center[l["cost_center"], near])
            if done is None:
                free.insert(0, l)
                continue
            l["new"], month = done
            answers[l["line"]] = {"label": "error", "kind": kind, "month": month}
            count -= 1
    for kind, count in CHANGES.items():
        for _ in range(count):
            l = (yearly if kind == "payment moved" else free).pop()
            l["last"], l["new"], month = _change(kind, l["last"], l["new"], rng)
            answers[l["line"]] = {"label": "change", "kind": kind, "month": month}

    # Six of ten real changes are explained. All other lines have a comment now and then that says nothing.
    for l in lines:
        a = answers[l["line"]]
        if a["label"] == "change" and rng.random() < 0.6:
            l["comment"] = rng.choice(FITTING[a["kind"]])
        elif rng.random() < 0.15:
            l["comment"] = rng.choice(PLAIN)
    return lines, answers


def write(seed: int, folder: str | Path, name: str) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines, answers = make(seed)
    data, key = folder / f"{name}.csv", folder / f"{name}_answers.csv"
    with data.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["line", "cost_center", "account", "comment", *(f"p{m + 1:02d}" for m in MONTHS), *(f"b{m + 1:02d}" for m in MONTHS)])
        for l in lines:
            w.writerow([l["line"], l["cost_center"], l["account"], l["comment"], *l["last"], *l["new"]])
    with key.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["line", "label", "kind", "month"])
        for line, a in answers.items():
            w.writerow([line, a["label"], a["kind"], "" if a["month"] is None else a["month"] + 1])
    return [data, key]


def read(path: str | Path) -> list[dict]:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return [{"line": r["line"], "cost_center": r["cost_center"], "account": r["account"], "comment": r["comment"],
                 "last": [int(r[f"p{m + 1:02d}"]) for m in MONTHS], "new": [int(r[f"b{m + 1:02d}"]) for m in MONTHS]}
                for r in csv.DictReader(f)]
