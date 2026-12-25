"""The notebooks are up to date, and each one runs from top to bottom in one session, as in Jupyter or Colab."""
import ast
import contextlib
import io
import json
import os
from pathlib import Path

import pytest

from labrunner.labs import is_step_lab, load_lab, load_manifest
from labrunner.notebooks import as_text, build_notebook, step_code

ROOT = Path(__file__).resolve().parents[1]
LABS, OUT = ROOT / "labs", ROOT / "notebooks"
ENTRIES = [e for e in load_manifest(LABS) if is_step_lab(e)]
IDS = [e["id"] for e in ENTRIES]


@pytest.mark.parametrize("entry", ENTRIES, ids=IDS)
def test_file_is_up_to_date(entry):
    made = as_text(build_notebook(load_lab(LABS, entry)))
    assert (OUT / f"{entry['id']}.ipynb").read_text(encoding="utf-8") == made, "run: labrunner notebooks labs"


def test_no_notebook_without_a_lab():
    assert sorted(p.stem for p in OUT.glob("*.ipynb")) == sorted(IDS)


def _run(source, space):
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            exec(compile(source, "cell", "exec"), space)
        except AssertionError as e:
            return str(e) or "assertion"
    return ""


@pytest.mark.parametrize("entry", ENTRIES, ids=IDS)
def test_runs_in_one_session(entry, monkeypatch):
    """First the cell as it is given, where the check must fail. Then the solution, where it must pass."""
    lab = load_lab(LABS, entry)
    monkeypatch.chdir(ROOT / "data")
    cells = ["".join(c["source"]) for c in build_notebook(lab)["cells"] if c["cell_type"] == "code"]
    space = {"__name__": "__main__"}
    if lab.get("data"):
        assert _run(cells.pop(0), space) == ""   # the files are there, so nothing is loaded from the internet
    if lab.get("setup"):
        assert _run(cells.pop(0), space) == ""
    for n, step in enumerate(lab["steps"], 1):
        problem = _run(cells.pop(0), space)
        if not step.get("check"):
            assert problem == "", (n, problem)
            continue
        check = cells.pop(0)
        assert problem or _run(check, space), f"step {n}: the check passes on the starter"
        paste = step.get("paste")
        if paste:
            step = step | {"paste": paste | {"sample": paste.get("solution", paste.get("sample", ""))}}
        assert _run(step_code(step, step.get("solution") or step["code"]), space) == ""
        assert _run(check, space) == "", n
    assert not cells


def test_a_text_survives_as_a_python_string():
    from labrunner.notebooks import _quoted

    for text in ('a "quote"', 'three """ quotes', "a \\ slash\nand a line", '"', "\\", 'ends with \\"'):
        assert ast.literal_eval(_quoted(text)) == text


def test_notebook_has_the_parts_that_jupyter_needs():
    for path in OUT.glob("*.ipynb"):
        d = json.loads(path.read_text(encoding="utf-8"))
        assert d["nbformat"] == 4 and len({c["id"] for c in d["cells"]}) == len(d["cells"])
        assert all(c["cell_type"] == "markdown" or c["outputs"] == [] for c in d["cells"])
