import json
from pathlib import Path

from labrunner.cli import main
from labrunner.labs import check_labs, imports_of, load_manifest, run_lab

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs"


def test_shipped_labs_pass_checks_and_run():
    assert check_labs(LABS) == []
    for lab in load_manifest(LABS):
        if lab["file"].endswith(".json"):
            continue  # step labs are covered in test_step_labs.py
        r = run_lab(LABS, lab)
        assert r.returncode == 0, r.stderr
        assert r.stdout.strip()


def test_lab_outputs():
    labs = {lab["id"]: lab for lab in load_manifest(LABS)}
    out1 = run_lab(LABS, labs["lab01"]).stdout
    assert "Travel" in out1 and "40.0%" in out1
    out2 = run_lab(LABS, labs["lab02"]).stdout
    assert "Forecast for next month: 291.7" in out2


def test_imports_of():
    assert imports_of("import numpy as np\nfrom pandas import DataFrame\nfrom . import x") == {"numpy", "pandas"}


def write(tmp, labs, files):
    (tmp / "manifest.json").write_text(json.dumps({"labs": labs}))
    for name, src in files.items():
        (tmp / name).write_text(src)


def test_bad_labs_are_reported(tmp_path):
    write(tmp_path, [
        {"id": "a", "title": "A", "file": "a.py"},
        {"id": "a", "title": "A again", "file": "missing.py"},
        {"id": "b", "title": "B", "file": "b.py"},
        {"id": "c", "title": "C", "file": "c.py"},
        {"id": "d", "file": "d.py"},
    ], {"a.py": "print(1)", "b.py": "import requests", "c.py": "def x(:"})
    msgs = [i.message for i in check_labs(tmp_path)]
    assert any("duplicate" in m for m in msgs)
    assert any("not found" in m for m in msgs)
    assert any("requests" in m for m in msgs)
    assert any("syntax error" in m for m in msgs)
    assert any("missing" in m for m in msgs)


def test_cli(capsys):
    assert main(["list", str(LABS)]) == 0
    assert main(["check", str(LABS)]) == 0
    assert main(["run", str(LABS), "--id", "lab02"]) == 0
    assert "lab02 ok" in capsys.readouterr().out


def test_web_page_points_at_manifest():
    js = (ROOT / "web" / "app.js").read_text()
    assert '"../labs/"' in js and "manifest.json" in js
    assert "app.js" in (ROOT / "web" / "free-run.html").read_text()
    page = (ROOT / "web" / "index.html").read_text()
    assert "data-lab-runner" in page and "lab.js" in page
    engine = (ROOT / "web" / "lab.js").read_text()
    assert "labs/manifest.json" in engine and '"data/"' in engine and "web/lab.css" in engine
