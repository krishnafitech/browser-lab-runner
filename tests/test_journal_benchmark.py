"""The journal benchmark: files are reproducible, the answers are true, and the table in the README holds."""
import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "benchmarks" / "journal_review"


def _load(name):
    """The other benchmark has files with the same names, so these are loaded by their path."""
    spec = importlib.util.spec_from_file_location(f"journal_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


maker, methods = _load("make"), _load("methods")
_before = sys.modules.get("make")
sys.modules["make"] = maker
score, detectors = _load("score"), _load("detectors")
if _before is None:
    del sys.modules["make"]
else:
    sys.modules["make"] = _before


def test_files_are_reproducible(tmp_path):
    for name, seed in score.FILE_SEEDS.items():
        for path in maker.write(seed, tmp_path, name):
            assert path.read_bytes() == (ROOT / "data" / "company" / "journal_review" / path.name).read_bytes()
        assert maker.read(tmp_path / f"{name}.csv") == maker.make(seed)[0]


@pytest.mark.parametrize("seed", [1, 2, 1001, 1002, 5000])
def test_counts_balance_and_answers(seed):
    lines, answers = maker.make(seed)
    kinds = [a["kind"] for a in answers.values()]
    for kind, count in (maker.RISKS | maker.HONEST).items():
        assert kinds.count(kind) == count, kind
    assert len(lines) == 2 * len(answers)
    first = {l["Journal_ID"]: l for l in lines if l["Line"] == 1}
    for a, b in zip(lines[::2], lines[1::2]):
        assert a["Journal_ID"] == b["Journal_ID"] and a["Amount"] == -b["Amount"]
    amounts = [(l["Ledger_Account"], l["Amount"]) for l in first.values()]
    for name, l in first.items():
        kind = answers[name]["kind"]
        if kind == "self approved":
            assert l["Created_By"] == l["Approved_By"].lower()
        elif kind == "paid twice":
            assert amounts.count((l["Ledger_Account"], l["Amount"])) >= 2
        elif kind == "nearly the same again":
            assert any(0 < l["Amount"] - x["Amount"] <= 40.01 and x["Memo"] == l["Memo"] for x in first.values())
        elif kind == "split in parts":
            assert 38000 <= l["Amount"] < 50000
        elif kind in ("wrong side", "accrual reversal"):
            assert l["Amount"] < 0
        elif kind == "unusual approver":
            assert l["Approved_By"] in maker.PEOPLE and l["Approved_By"] != l["Created_By"]
        elif kind == "weekend close work":
            assert date.fromisoformat(l["Posted_Date"]).weekday() >= 5


def test_score_by_hand():
    answers = {f"r{i}": {"label": "risk", "kind": "wrong side"} for i in range(2)}
    answers |= {f"u{i}": {"label": "usual", "kind": ""} for i in range(60)}
    order = ["r0", *(f"u{i}" for i in range(60)), "r1"]
    s = score.score_file(order, answers)
    assert (s["found"], s["first"]) == (0.5, 0.5)
    with pytest.raises(ValueError):
        score.score_file(["x"], answers)
    with pytest.raises(ValueError):
        score.score_file(["r0", "r0"], answers)


def test_methods_return_every_journal_once():
    lines, answers = maker.make(3)
    for method in methods.METHODS.values():
        order = method(lines)
        assert sorted(order) == sorted(answers)
    assert lines == maker.make(3)[0]


def test_table_in_the_readme():
    text = (HERE / "README.md").read_text(encoding="utf-8")
    names = {"far from account": "Far from account", "checklist": "Checklist", "largest first": "Largest first", "random order": "Random order"}
    for name, shown in names.items():
        s = score.summary(score.score_method(methods.METHODS[name], score.TEST))
        row = f"| {shown} | {s['found']:.0%} | {s['worst']:.0%} to {s['best']:.0%} | {s['first']:.0%} |"
        assert row in text, row


def test_detectors_are_the_lab():
    """The first test file is the one of step 5, so the numbers have to be the same."""
    pytest.importorskip("numpy")
    assert detectors.TEST == score.TEST and detectors.PRACTICE == score.PRACTICE
    assert detectors.run(1001, [(5, 600)]) == {"checklist of the lab": (6, 50), "straight copy, 5": (12, 50),
                                               "network, 5, 600 steps": (12, 50), "checklist and network, 5": (15, 78)}


def test_detector_table_in_the_readme():
    """Only the two rows without training. The networks take a minute."""
    pytest.importorskip("numpy")
    text = (HERE / "README.md").read_text(encoding="utf-8")
    results = [detectors.run(seed, []) for seed in detectors.TEST]
    for name, shown in {"checklist of the lab": "Checklist of the lab", "straight copy, 5": "Straight copy with 5 numbers, no training"}.items():
        found = [r[name][0] / 33 for r in results]
        row = f"| {shown} | {sum(found) / 20:.0%} | {min(found):.0%} to {max(found):.0%} |"
        assert row in text, row
