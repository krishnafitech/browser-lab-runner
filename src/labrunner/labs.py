"""Read the lab manifest, check each lab, and run labs under CPython."""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# Packages the browser runtime can load. Standard library modules are always allowed.
BROWSER_PACKAGES = {"numpy", "pandas", "matplotlib", "scipy", "sklearn", "statsmodels"}
REQUIRED_KEYS = {"id", "title", "file"}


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


def check_labs(labs_dir: str | Path) -> list[LabIssue]:
    labs_dir = Path(labs_dir)
    issues: list[LabIssue] = []
    seen: set[str] = set()
    stdlib = set(sys.stdlib_module_names)
    for lab in load_manifest(labs_dir):
        lab_id = str(lab.get("id", "?"))
        missing = REQUIRED_KEYS - lab.keys()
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
        try:
            mods = imports_of(f.read_text(encoding="utf-8"))
        except SyntaxError as e:
            issues.append(LabIssue(lab_id, f"syntax error: {e.msg} (line {e.lineno})"))
            continue
        bad = sorted(m for m in mods if m not in stdlib and m not in BROWSER_PACKAGES)
        if bad:
            issues.append(LabIssue(lab_id, f"imports not available in the browser: {', '.join(bad)}"))
    return issues


def run_lab(labs_dir: str | Path, lab: dict, timeout: float = 30.0) -> subprocess.CompletedProcess:
    f = Path(labs_dir) / lab["file"]
    return subprocess.run([sys.executable, "-I", str(f)], capture_output=True, text=True, timeout=timeout)
