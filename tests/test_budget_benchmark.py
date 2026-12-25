"""The benchmark: files are reproducible, the answers are true, and the table in the README holds."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "benchmarks" / "budget_errors"
sys.path.insert(0, str(HERE))

import make as maker  # noqa: E402
import methods  # noqa: E402
import score  # noqa: E402


def test_files_are_reproducible(tmp_path):
    for name, seed in score.FILE_SEEDS.items():
        for path in maker.write(seed, tmp_path, name):
            assert path.read_bytes() == (ROOT / "data" / "company" / "benchmark" / path.name).read_bytes()
        assert maker.read(tmp_path / f"{name}.csv") == maker.make(seed)[0]


@pytest.mark.parametrize("seed", [1, 2, 1001, 1002, 5000])
def test_counts_and_answers(seed):
    lines, answers = maker.make(seed)
    kinds = [a["kind"] for a in answers.values()]
    assert len(lines) == len(answers) == 500 and len({l["line"] for l in lines}) == 500
    for kind, count in (maker.ERRORS | maker.CHANGES).items():
        assert kinds.count(kind) == count, kind
    assert [a["label"] for a in answers.values()].count("clean") == 340
    for l in lines:
        a, new, last = answers[l["line"]], l["new"], l["last"]
        if a["kind"] == "sign flipped":
            assert new[a["month"]] < 0
        elif a["kind"] == "year in one month":
            assert sum(v != 0 for v in new) == 1 and new[a["month"]] > 0
        elif a["kind"] == "months shifted":
            assert new[0] == 0 and all(new[1:])
        elif a["kind"] in ("new line", "starts in the year"):
            assert not any(last)
        elif a["label"] != "error":
            assert min(new) >= 0


def test_score_by_hand():
    answers = {"a": {"label": "error", "kind": "extra zero"}, "b": {"label": "error", "kind": "sign flipped"},
               "c": {"label": "change", "kind": "cost cut"}, "d": {"label": "clean", "kind": ""}}
    s = score.score_file({"a", "c"}, answers)
    assert (s["caught"], s["false"], s["f1"]) == (1, 1, 0.5)
    with pytest.raises(ValueError):
        score.score_file({"x"}, answers)


def test_methods_do_not_change_the_lines():
    lines, _ = maker.make(3)
    for method in methods.METHODS.values():
        method(lines)
    assert lines == maker.make(3)[0]


def test_table_in_the_readme():
    text = (HERE / "README.md").read_text(encoding="utf-8")
    names = {"one rule each": "One rule each", "same, no comments": "The same without comments", "z-score": "Z-score",
             "robust z": "Robust z", "within the line": "Within the line", "fixed 50% rule": "Fixed 50% rule"}
    for name, shown in names.items():
        s = score.summary(score.score_method(methods.METHODS[name], score.TEST))
        row = f"| {shown} | {s['f1']:.3f} | {s['worst']:.2f} to {s['best']:.2f} | {s['recall']:.0%} | {s['false']:.1f} |"
        assert row in text, row
