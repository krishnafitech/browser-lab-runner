"""The first methods on the list. A method gets the lines of one file and returns the names of the lines it flags.

It must not look at the answers. It may use everything else in the file: both years, the other lines, the comment.
"""
from __future__ import annotations

import math
from statistics import median

MONTHS = range(12)


def _opposite(l: dict) -> bool:
    return any(a * b < 0 for a, b in zip(l["last"], l["new"]))


def _ratios(l: dict) -> dict[int, float]:
    """The log of budget over last year, for each month that has both."""
    return {m: math.log(b / a) for m, (a, b) in enumerate(zip(l["last"], l["new"])) if a > 0 and b > 0}


def _one_month(values: list[int], share: float) -> bool:
    total = sum(abs(v) for v in values)
    return total > 0 and max(abs(v) for v in values) >= share * total


def _year_in_one_month(l: dict) -> bool:
    return _one_month(l["new"], 0.8) and not _one_month(l["last"], 0.3) and any(l["last"])


def nothing(lines: list[dict]) -> set[str]:
    """Flags no line. Every other method has to be better than this."""
    return set()


def fixed_rule(lines: list[dict]) -> set[str]:
    """A month is more than 50 percent away from last year."""
    return {l["line"] for l in lines
            if any(a and abs(b / a - 1) > 0.5 for a, b in zip(l["last"], l["new"]))}


def z_score(lines: list[dict], limit: float = 3.0) -> set[str]:
    """Mean and standard deviation over all months of the file, plus the sign."""
    ratios = {l["line"]: _ratios(l) for l in lines}
    every = [r for rs in ratios.values() for r in rs.values()]
    mean = sum(every) / len(every)
    spread = math.sqrt(sum((r - mean) ** 2 for r in every) / len(every))
    return {l["line"] for l in lines
            if _opposite(l) or any(abs(r - mean) > limit * spread for r in ratios[l["line"]].values())}


def robust_z(lines: list[dict], limit: float = 6.0) -> set[str]:
    """Median and median distance over all months of the file, plus the sign and one month with the whole year."""
    ratios = {l["line"]: _ratios(l) for l in lines}
    every = [r for rs in ratios.values() for r in rs.values()]
    middle = median(every)
    spread = 1.4826 * median(abs(r - middle) for r in every)
    return {l["line"] for l in lines if _opposite(l) or _year_in_one_month(l)
            or any(abs(r - middle) > limit * spread for r in ratios[l["line"]].values())}


def within_line(lines: list[dict], limit: float = 6.0) -> set[str]:
    """Each month against the other months of its own line, so that a line which moved as a whole is no error."""
    away = {}
    for l in lines:
        rs = _ratios(l)
        middle = median(rs.values()) if rs else 0.0
        away[l["line"]] = [abs(r - middle) for r in rs.values()]
    spread = 1.4826 * median(a for each in away.values() for a in each)
    return {l["line"] for l in lines if _opposite(l) or _year_in_one_month(l)
            or any(a > limit * spread for a in away[l["line"]])}


# ---- one rule for each kind of mistake

TALKS_ABOUT_A_CHANGE = ("new", "one-time", "price", "rate", "seats", "contract", "conference", "replace", "renewal",
                        "invoice", "close", "ends", "moves", "starts", "reduced", "savings", "elsewhere", "doubles", "opens")


def one_rule_each(lines: list[dict], limit: float = 4.0, use_comments: bool = True) -> set[str]:
    """Asks for each kind of typing error: does the line look like this one? Reads the comments for real changes."""
    # How much do months of an account usually move? Rent moves by nothing, training by a lot.
    usual: dict[str, list[float]] = {}
    middles = {}
    for l in lines:
        rs = _ratios(l)
        if len(rs) >= 6:
            middles[l["line"]] = median(rs.values())
            usual.setdefault(l["account"], []).extend(abs(r - middles[l["line"]]) for r in rs.values())
    spread = {a: max(0.03, 1.4826 * median(v)) for a, v in usual.items()}
    copies: dict[tuple, list[dict]] = {}
    for l in lines:
        if sum(1 for v in l["new"] if v) >= 6:
            copies.setdefault(tuple(l["new"]), []).append(l)

    def fit(last: list[int], new: list[int]) -> float:
        rs = [math.log(b / a) for a, b in zip(last, new) if a > 0 and b > 0]
        middle = median(rs) if rs else 0.0
        return sum(abs(r - middle) for r in rs) / len(rs) + abs(middle) if rs else 99.0

    flagged = set()
    for l in lines:
        name, last, new = l["line"], l["last"], l["new"]
        explained = use_comments and any(w in l["comment"].lower() for w in TALKS_ABOUT_A_CHANGE)
        if _opposite(l):
            flagged.add(name)
        twins = copies.get(tuple(new), [])
        if len(twins) > 1 and max(twins, key=lambda t: fit(t["last"], t["new"])) is l:
            flagged.add(name)
        if explained or not any(last):
            continue
        if _year_in_one_month(l):
            flagged.add(name)
        if name not in middles:
            continue
        middle, wide = middles[name], spread[l["account"]]
        if middle < math.log(1 / 40):
            flagged.add(name)                                          # the whole line in another unit
        if new[0] == 0 and last[0] > 0 and all(new[1:]):
            flagged.add(name)                                          # January is empty, everything is late
        for m, r in _ratios(l).items():
            away = r - middle
            if abs(away) <= limit * wide:
                continue
            if 0.75 < abs(away) / math.log(10) < 1.25:
                flagged.add(name)                                      # about ten times, or a tenth
            text = str(new[m])
            for i in range(len(text) - 1):
                back = int(text[:i] + text[i + 1] + text[i] + text[i + 2:])
                if back and abs(math.log(back / last[m]) - middle) < 1.5 * wide:
                    flagged.add(name)                                  # two digits the other way round would fit
    return flagged


def one_rule_each_blind(lines: list[dict]) -> set[str]:
    """The same rules without the comments, to see what the comments are worth."""
    return one_rule_each(lines, use_comments=False)


METHODS = {"nothing": nothing, "fixed 50% rule": fixed_rule, "z-score": z_score, "robust z": robust_z,
           "within the line": within_line, "one rule each": one_rule_each,
           "same, no comments": one_rule_each_blind}
