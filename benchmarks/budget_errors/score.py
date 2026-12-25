"""Scores a method. Choose your settings on the practice files. The test files are for the number that you report.

python score.py                      all methods of methods.py on the test files
python score.py --practice           the same on the practice files
python score.py --file my_flags.csv  a list of flagged lines (one name in each row) for data/test.csv
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from make import CHANGES, ERRORS, make

PRACTICE = range(1, 21)          # look at these as often as you like
TEST = range(1001, 1021)         # score each method once, after all settings are fixed
FILE_SEEDS = {"practice": 1, "test": 1001}   # the two files in data/


def score_file(flagged: set[str], answers: dict[str, dict]) -> dict:
    errors = {l for l, a in answers.items() if a["label"] == "error"}
    unknown = set(flagged) - set(answers)
    if unknown:
        raise ValueError(f"not in the file: {sorted(unknown)[:3]}")
    caught, false = len(errors & flagged), len(flagged - errors)
    found = {k: sum(answers[l]["kind"] == k for l in flagged & errors) for k in ERRORS}
    wrongly = {k: sum(answers[l]["kind"] == k for l in flagged - errors) for k in CHANGES}
    return {"errors": len(errors), "caught": caught, "false": false, "f1": 2 * caught / (2 * caught + false + len(errors) - caught),
            "found": found, "wrongly": wrongly, "clean": sum(answers[l]["label"] == "clean" for l in flagged)}


def score_method(method, seeds) -> list[dict]:
    out = []
    for seed in seeds:
        lines, answers = make(seed)
        out.append(score_file(set(method(lines)), answers))
    return out


def summary(scores: list[dict]) -> dict:
    n = len(scores)
    return {"recall": sum(s["caught"] for s in scores) / sum(s["errors"] for s in scores),
            "false": sum(s["false"] for s in scores) / n, "f1": sum(s["f1"] for s in scores) / n,
            "worst": min(s["f1"] for s in scores), "best": max(s["f1"] for s in scores)}


def gap(a: list[dict], b: list[dict], draws: int = 2000) -> tuple[float, float]:
    """How much better is a than b in F1? The files are drawn again and again, the middle 95 of 100 averages."""
    rng, gaps = random.Random(0), [x["f1"] - y["f1"] for x, y in zip(a, b)]
    totals = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(draws))
    return totals[int(0.025 * draws)], totals[int(0.975 * draws)]


def main() -> None:
    from methods import METHODS

    p = argparse.ArgumentParser()
    p.add_argument("--practice", action="store_true")
    p.add_argument("--file")
    a = p.parse_args()
    if a.file:
        flagged = {r.strip() for r in Path(a.file).read_text(encoding="utf-8").splitlines() if r.strip() and r.strip() != "line"}
        s = score_file(flagged, make(FILE_SEEDS["test"])[1])
        print(f"caught {s['caught']} of {s['errors']}, {s['false']} false flags, F1 {s['f1']:.3f}")
        return
    results = {name: score_method(m, PRACTICE if a.practice else TEST) for name, m in METHODS.items()}
    print(f"{'method':<18}{'F1':>6}{'worst':>7}{'best':>6}{'recall':>8}{'false flags':>13}")
    for name, scores in sorted(results.items(), key=lambda r: -summary(r[1])["f1"]):
        s = summary(scores)
        print(f"{name:<18}{s['f1']:>6.3f}{s['worst']:>7.2f}{s['best']:>6.2f}{s['recall']:>8.0%}{s['false']:>13.1f}")
    for title, key, kinds, each in (("Errors found", "found", ERRORS, ERRORS), ("Real changes flagged by mistake", "wrongly", CHANGES, CHANGES)):
        print(f"\n{title}\n{'':<20}" + "".join(f"{n[:11]:>13}" for n in results if n != "nothing"))
        for k in kinds:
            print(f"{k:<20}" + "".join(f"{sum(s[key][k] for s in sc) / each[k] / len(sc):>13.0%}" for n, sc in results.items() if n != "nothing"))


if __name__ == "__main__":
    main()
