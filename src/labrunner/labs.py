"""Read the lab manifest, check each lab, and run labs under CPython.

There are two kinds of lab. A file lab is one .py file that runs top to bottom.
A step lab is a .json file with a hidden setup, a list of steps, and for each
step a starter code, a check, a hint and a solution.
"""
from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# Packages the browser runtime can load. Standard library modules are always allowed.
BROWSER_PACKAGES = {"numpy", "pandas", "matplotlib", "scipy", "sklearn", "statsmodels"}
# Standard library modules that the browser downloads apart. A lab names them in "packages".
SEPARATE_MODULES = {"sqlite3"}
LANGS = {"python", "sql"}
REQUIRED_KEYS = {"id", "title", "file"}
STEP_LAB_KEYS = {"id", "title", "track", "part", "topic", "level", "minutes", "summary", "steps"}


@dataclass
class LabIssue:
    lab: str
    message: str


def load_manifest(labs_dir: str | Path) -> list[dict]:
    path = Path(labs_dir) / "manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("labs", [])


def imports_of(source: str) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def is_step_lab(entry: dict) -> bool:
    return str(entry.get("file", "")).endswith(".json")


def load_lab(labs_dir: str | Path, entry: dict) -> dict:
    return json.loads((Path(labs_dir) / entry["file"]).read_text(encoding="utf-8"))


def data_root(labs_dir: str | Path) -> Path:
    """Shared data lives next to the labs folder, in data/."""
    return Path(labs_dir).resolve().parent / "data"


def _bad_imports(source: str) -> list[str]:
    stdlib = set(sys.stdlib_module_names)
    return sorted(m for m in imports_of(source) if m not in stdlib and m not in BROWSER_PACKAGES)


def run_step(lab: dict, step: dict, code: str | None, paste: str | None, root: str | Path) -> tuple[bool, str, str]:
    """Run the setup, the code and the check the way the page does.

    Returns (passed, printed output, message). The working folder is the data folder,
    so a lab opens its files by the same relative path here and in the browser.
    """
    ns: dict = {"__name__": "__lab__"}
    out = io.StringIO()
    here = os.getcwd()
    os.chdir(root)
    try:
        with contextlib.redirect_stdout(out):
            exec(lab.get("setup", ""), ns)
            if step.get("paste"):
                ns[step["paste"]["var"]] = paste if paste is not None else step["paste"].get("sample", "")
            if step.get("lang") == "sql":
                ns["sql_text"] = code or ""
                exec("result = run_sql(sql_text)", ns)
            else:
                exec(code or "", ns)
            if step.get("check"):
                exec(step["check"], ns)
    except AssertionError as e:
        return False, out.getvalue(), str(e)
    except Exception as e:  # a lab that crashes is reported, not raised
        return False, out.getvalue(), f"{type(e).__name__}: {e}"
    finally:
        os.chdir(here)
    return True, out.getvalue(), ""


def check_step_lab(labs_dir: Path, entry: dict) -> list[str]:
    """Problems in one step lab. Every check must fail on the starter and pass on the solution."""
    try:
        lab = load_lab(labs_dir, entry)
    except json.JSONDecodeError as e:
        return [f"not valid JSON: {e.msg} (line {e.lineno})"]
    problems: list[str] = []
    missing = STEP_LAB_KEYS - lab.keys()
    if missing:
        return [f"lab file is missing {sorted(missing)}"]
    if lab["id"] != entry["id"]:
        problems.append(f"id in the file is {lab['id']!r}, manifest says {entry['id']!r}")
    if not lab["steps"]:
        return problems + ["no steps"]
    root = data_root(labs_dir)
    for name in lab.get("data", []):
        if not (root / name).is_file():
            problems.append(f"data file {name} not found")
    sources = [("setup", lab.get("setup", ""))]
    for n, step in enumerate(lab["steps"], 1):
        if not step.get("title"):
            problems.append(f"step {n}: no title")
        if not (step.get("text") or step.get("code")):
            problems.append(f"step {n}: needs text or code")
        lang = step.get("lang", "python")
        if lang not in LANGS:
            problems.append(f"step {n}: lang {lang!r} is not one of {sorted(LANGS)}")
        if lang == "sql" and "def run_sql" not in lab.get("setup", ""):
            problems.append(f"step {n}: a SQL step needs run_sql in the setup code")
        kinds = ("check",) if lang == "sql" else ("code", "check", "solution")
        sources += [(f"step {n} {k}", step.get(k, "")) for k in kinds]
    for label, src in sources:
        try:
            bad = _bad_imports(src)
        except SyntaxError as e:
            problems.append(f"{label}: syntax error: {e.msg} (line {e.lineno})")
            continue
        if bad:
            problems.append(f"{label}: imports not available in the browser: {', '.join(bad)}")
        apart = sorted((imports_of(src) & SEPARATE_MODULES) - set(lab.get("packages", [])))
        if apart:
            problems.append(f"{label}: add {', '.join(apart)} to packages, the browser downloads it apart")
    if problems:
        return problems
    for n, step in enumerate(lab["steps"], 1):
        paste = step.get("paste") or {}
        if not step.get("check"):
            ok, _, msg = run_step(lab, step, step.get("code"), paste.get("sample"), root)
            if not ok:
                problems.append(f"step {n}: starter code fails: {msg}")
            continue
        if not (step.get("solution") or "solution" in paste):
            problems.append(f"step {n}: has a check but no solution")
            continue
        ok, _, _ = run_step(lab, step, step.get("code"), paste.get("sample"), root)
        if ok:
            problems.append(f"step {n}: the check already passes on the starter")
        ok, _, msg = run_step(lab, step, step.get("solution") or step.get("code"), paste.get("solution", paste.get("sample")), root)
        if not ok:
            problems.append(f"step {n}: the solution does not pass the check: {msg}")
    return problems


def check_labs(labs_dir: str | Path) -> list[LabIssue]:
    labs_dir = Path(labs_dir)
    issues: list[LabIssue] = []
    seen: set[str] = set()
    for lab in load_manifest(labs_dir):
        lab_id = str(lab.get("id", "?"))
        required = {"id", "file"} if is_step_lab(lab) else REQUIRED_KEYS
        missing = required - lab.keys()
        if missing:
            issues.append(LabIssue(lab_id, f"manifest entry is missing {sorted(missing)}"))
            continue
        if lab_id in seen:
            issues.append(LabIssue(lab_id, "duplicate lab id"))
        seen.add(lab_id)
        f = labs_dir / lab["file"]
        if not f.is_file():
            issues.append(LabIssue(lab_id, f"file {lab['file']} not found"))
            continue
        if is_step_lab(lab):
            issues += [LabIssue(lab_id, m) for m in check_step_lab(labs_dir, lab)]
            continue
        try:
            bad = _bad_imports(f.read_text(encoding="utf-8"))
        except SyntaxError as e:
            issues.append(LabIssue(lab_id, f"syntax error: {e.msg} (line {e.lineno})"))
            continue
        if bad:
            issues.append(LabIssue(lab_id, f"imports not available in the browser: {', '.join(bad)}"))
    return issues


def run_lab(labs_dir: str | Path, lab: dict, timeout: float = 30.0) -> subprocess.CompletedProcess:
    f = Path(labs_dir) / lab["file"]
    return subprocess.run([sys.executable, "-I", str(f)], capture_output=True, text=True, timeout=timeout)
