"""The first methods on the list. A method gets the lines of one file and returns all journals, the one to read first in front.

It must not look at the answers. It may use everything else in the file.
"""
from __future__ import annotations

import math
import random
from statistics import median


def _journals(lines: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for l in lines:
        out.setdefault(l["Journal_ID"], []).append(l)
    return out


def _ranked(points: dict[str, float]) -> list[str]:
    return sorted(points, key=lambda j: (-points[j], j))


def random_order(lines: list[dict]) -> list[str]:
    """Reads journals by chance. Every other method has to be better than this."""
    names = sorted(_journals(lines))
    random.Random(0).shuffle(names)
    return names


def largest_first(lines: list[dict]) -> list[str]:
    return _ranked({j: max(abs(l["Amount"]) for l in ls) for j, ls in _journals(lines).items()})


def far_from_account(lines: list[dict]) -> list[str]:
    """How far is the amount from the middle of its own account? Manual journals first."""
    logs: dict[str, list[float]] = {}
    for l in lines:
        logs.setdefault(l["Ledger_Account"], []).append(math.log(max(1.0, abs(l["Amount"]))))
    middle = {a: median(v) for a, v in logs.items()}
    spread = {a: max(0.1, 1.4826 * median(abs(x - middle[a]) for x in v)) for a, v in logs.items()}
    return _ranked({j: (ls[0]["Source"] == "Manual") * 100
                    + max(abs(math.log(max(1.0, abs(l["Amount"]))) - middle[l["Ledger_Account"]]) / spread[l["Ledger_Account"]] for l in ls)
                    for j, ls in _journals(lines).items()})


def checklist(lines: list[dict]) -> list[str]:
    """One point for each line of a common checklist: weekend, round, no memo, large, own approval, revenue by hand."""
    from datetime import date
    manual = sorted(abs(l["Amount"]) for l in lines if l["Source"] == "Manual")
    large = manual[int(0.95 * len(manual))]
    points = {}
    for j, ls in _journals(lines).items():
        l = ls[0]
        p = 0.0
        if l["Source"] == "Manual":
            p += date.fromisoformat(l["Posted_Date"]).weekday() >= 5
            p += abs(l["Amount"]) % 1000 == 0
            p += not l["Memo"].strip()
            p += abs(l["Amount"]) > large
            p += l["Created_By"] == l["Approved_By"]
            p += any(x["Ledger_Account"].startswith("4") for x in ls)
        points[j] = p + abs(l["Amount"]) / 1e9          # the larger one first when the points are the same
    return _ranked(points)


METHODS = {"random order": random_order, "largest first": largest_first, "far from account": far_from_account, "checklist": checklist}
