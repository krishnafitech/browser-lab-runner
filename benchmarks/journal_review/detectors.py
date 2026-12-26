"""The detectors of the lab "A network that looks for odd journals", on every test file and not on one.

python detectors.py              the 20 test files, about two minutes
python detectors.py --practice   the 20 practice files

It runs the setup code of the lab itself, so the lab and this table cannot drift apart. It needs numpy.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from make import make

ROOT = Path(__file__).resolve().parents[2]
PRACTICE = range(1, 21)
TEST = range(1001, 1021)                  # the same files as in score.py
NETWORKS = [(5, 600), (20, 600), (30, 600), (60, 600), (60, 1500)]     # numbers in the middle, training steps


def lab_code() -> dict:
    """The names that the setup code of the lab defines."""
    lab = json.loads((ROOT / "labs" / "journal-anomaly-detector.json").read_text(encoding="utf-8"))
    names: dict = {}
    here = os.getcwd()
    os.chdir(ROOT / "data")
    try:
        exec(lab["setup"], names)
    finally:
        os.chdir(here)
    return names


def straight_copy(X, width: int = 5):
    """The best copy through `width` numbers, without training. Step 5 of the lab."""
    import numpy as np
    Z = X - X.mean(axis=0)
    directions = np.linalg.svd(Z, full_matrices=False)[2][:width]
    return ((Z - Z @ directions.T @ directions) ** 2).sum(axis=1)


def run(seed: int, networks=NETWORKS) -> dict[str, tuple[int, int]]:
    """For one file and each method: risks found, and journals read."""
    lab = lab_code()
    lines, answers = make(seed)
    journals: dict[str, list[dict]] = {}
    for l in lines:
        journals.setdefault(l["Journal_ID"], []).append(l)
    lab.update(journals=journals, answers=answers, ids=list(journals))
    X, _ = lab["to_numbers"](journals)

    lists = {"checklist of the lab": lab["top"](lab["checklist"]()), "straight copy, 5": lab["top"](straight_copy(X))}
    for width, steps in networks:
        lists[f"network, {width}, {steps} steps"] = lab["top"](lab["copy_errors"](X, width, steps).sum(axis=1))
        if (width, steps) == (5, 600):
            both = set(lists["checklist of the lab"]) | set(lists["network, 5, 600 steps"])
    if (5, 600) in networks:
        lists["checklist and network, 5"] = sorted(both)
    return {name: (lab["found"](names), len(names)) for name, names in lists.items()}


def table(results: list[dict[str, tuple[int, int]]], risks: int = 33) -> str:
    out = [f"{'method':<26}{'found':>7}{'worst':>7}{'best':>6}{'read':>6}"]
    for name in results[0]:
        found, read = zip(*(r[name] for r in results))
        out.append(f"{name:<26}{sum(found) / len(found) / risks:>7.0%}{min(found) / risks:>7.0%}{max(found) / risks:>6.0%}"
                   f"{sum(read) / len(read):>6.0f}")
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--practice", action="store_true")
    print(table([run(seed) for seed in (PRACTICE if p.parse_args().practice else TEST)]))
