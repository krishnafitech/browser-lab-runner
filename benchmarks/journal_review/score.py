"""Scores a method. Choose your settings on the practice files. The test files are for the number that you report.

python score.py                      all methods of methods.py on the test files
python score.py --practice           the same on the practice files
python score.py --file my_list.csv   a list of journals (one name in each row, the first to read on top) for test.csv
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from make import HONEST, RISKS, make

PRACTICE = range(1, 21)
TEST = range(1001, 1021)
FILE_SEEDS = {"practice": 1, "test": 1001}
READ = 50                        # somebody has time to read 50 journals


def score_file(order: list[str], answers: dict[str, dict]) -> dict:
    unknown = set(order) - set(answers)
    if unknown or len(set(order)) != len(order):
        raise ValueError(f"not in the file, or twice in the list: {sorted(unknown)[:3]}")
    top = order[:READ]
    risks = sum(a["label"] == "risk" for a in answers.values())
    kinds = {k: sum(answers[j]["kind"] == k for j in top) for k in (*RISKS, *HONEST)}
    return {"found": sum(answers[j]["label"] == "risk" for j in top) / risks,
            "first": sum(answers[j]["label"] == "risk" for j in order[:risks]) / risks, "kinds": kinds}


def score_method(method, seeds) -> list[dict]:
    out = []
    for seed in seeds:
        lines, answers = make(seed)
        out.append(score_file(method(lines), answers))
    return out


def summary(scores: list[dict]) -> dict:
    n = len(scores)
    return {"found": sum(s["found"] for s in scores) / n, "worst": min(s["found"] for s in scores),
            "best": max(s["found"] for s in scores), "first": sum(s["first"] for s in scores) / n}


def gap(a: list[dict], b: list[dict], draws: int = 2000) -> tuple[float, float]:
    """How much more does a find than b? The files are drawn again and again, the middle 95 of 100 averages."""
    rng, gaps = random.Random(0), [x["found"] - y["found"] for x, y in zip(a, b)]
    totals = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(draws))
    return totals[int(0.025 * draws)], totals[int(0.975 * draws)]


def table(results: dict[str, list[dict]]) -> str:
    out = [f"{'method':<18}{'found in 50':>12}{'worst':>7}{'best':>6}{'found in 33':>13}"]
    for name, scores in sorted(results.items(), key=lambda r: -summary(r[1])["found"]):
        s = summary(scores)
        out.append(f"{name:<18}{s['found']:>12.0%}{s['worst']:>7.0%}{s['best']:>6.0%}{s['first']:>13.0%}")
    for title, kinds in (("Risks found in the first 50", RISKS), ("Honest work in the first 50", HONEST)):
        out.append(f"\n{title}\n{'':<26}" + "".join(f"{n[:14]:>16}" for n in results))
        for k, each in kinds.items():
            out.append(f"{k:<26}" + "".join(f"{sum(s['kinds'][k] for s in sc) / each / len(sc):>16.0%}" for sc in results.values()))
    return "\n".join(out)


def main() -> None:
    from methods import METHODS

    p = argparse.ArgumentParser()
    p.add_argument("--practice", action="store_true")
    p.add_argument("--file")
    a = p.parse_args()
    if a.file:
        order = [r.strip() for r in Path(a.file).read_text(encoding="utf-8").splitlines() if r.strip() and r.strip() != "Journal_ID"]
        s = score_file(order, make(FILE_SEEDS["test"])[1])
        print(f"found {s['found']:.0%} of the risks in the first {READ} journals")
        return
    print(table({name: score_method(m, PRACTICE if a.practice else TEST) for name, m in METHODS.items()}))


if __name__ == "__main__":
    main()
