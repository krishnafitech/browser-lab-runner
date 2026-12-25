"""Write every step lab as a Jupyter notebook, so that it also runs in Colab or on your own computer.

A notebook is made from the lab file and never edited by hand. It loads its data files from the repository,
needs no key and no account, and has the same steps, checks and solutions as the lab in the browser.
"""
from __future__ import annotations

import json
from pathlib import Path

from .labs import is_step_lab, load_lab, load_manifest

RAW = "https://raw.githubusercontent.com/krishnafitech/browser-lab-runner/main/data/"
COLAB = "https://colab.research.google.com/github/krishnafitech/browser-lab-runner/blob/main/notebooks/"

LOAD = '''# Loads the data files of this lab into the folder company. Files that are there already stay as they are.
import os
import urllib.request

FILES = {files}
for name in FILES:
    if not os.path.exists(name):
        os.makedirs(os.path.dirname(name), exist_ok=True)
        urllib.request.urlretrieve("{raw}" + name, name)
print(len(FILES), "files ready")
'''


def _cell(kind: str, text: str, n: int, title: str | None = None) -> dict:
    cell = {"cell_type": kind, "id": f"c{n:02d}", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}
    if kind == "code":
        cell |= {"execution_count": None, "outputs": []}
        if title:   # Colab folds a cell with this mark. In Jupyter it is a plain comment.
            cell["metadata"] = {"cellView": "form"}
            cell["source"] = [f"#@title {title}\n", *cell["source"]]
    return cell


def _quoted(text: str) -> str:
    """The text as a Python string that is easy to read and to replace."""
    body = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    if body.endswith('"'):
        body = body[:-1] + '\\"'
    return f'"""{body}"""'


def _for_a_notebook(text: str) -> str:
    """The page has buttons, a notebook has cells."""
    for old, new in (("press Check", "run the check"), ("Press Check", "Run the check"), ("Press Run", "Run the cell"),
                     ("press Run", "run the cell"), ("Press Reset step", "Take the code from the page again")):
        text = text.replace(old, new)
    return text


def step_code(step: dict, code: str) -> str:
    """The code of a step as it stands in a cell: SQL is passed to run_sql, a pasted answer becomes a variable."""
    if step.get("lang") == "sql":
        return f"result = run_sql({_quoted(code)})"
    code = step.get("notebook", "") + code   # a notebook keeps its state, the page starts fresh for each step
    paste = step.get("paste")
    if paste:
        return f"# Put the answer between the quotes.\n{paste['var']} = {_quoted(paste.get('sample', ''))}\n\n{code}"
    return code


def build_notebook(lab: dict) -> dict:
    cells: list[dict] = []

    def add(kind: str, text: str, title: str | None = None) -> None:
        cells.append(_cell(kind, text, len(cells) + 1, title))

    add("markdown", f"# {lab['title']}\n\n{lab['summary']}\n\n{lab['track']}, {lab['part']}. {lab['level']}, about "
                    f"{lab['minutes']} minutes.\n\n[Open in Colab]({COLAB}{lab['id']}.ipynb)\n\n"
                    "Run the cells from top to bottom. The data is invented. Nothing here needs a key or an account of a paid service.")
    if lab.get("data"):
        add("code", LOAD.format(files=json.dumps(lab["data"], indent=4), raw=RAW), "Load the data")
    if lab.get("setup"):
        add("markdown", "## Setup\n\nThis cell defines what the steps use. Run it again when something from an earlier step is in the way.")
        add("code", lab["setup"])
    for n, step in enumerate(lab["steps"], 1):
        add("markdown", f"## {n}. {step['title']}\n\n" + _for_a_notebook(step.get("text", "")))
        if step.get("prompt"):
            add("markdown", "The prompt to copy:\n\n````text\n" + step["prompt"].strip("\n") + "\n````")
        add("code", step_code(step, step.get("code", "")))
        if step.get("check"):
            add("code", step["check"].rstrip("\n") + '\nprint("Correct.")', "Check")
        shown = ""
        if step.get("hint"):
            shown += f"<details>\n<summary>Hint</summary>\n\n{step['hint']}\n\n</details>\n\n"
        paste = step.get("paste") or {}
        solution = step.get("solution") if step.get("check") else None
        if solution and solution != step.get("code"):
            lang = "sql" if step.get("lang") == "sql" else "python"
            shown += f"<details>\n<summary>Show the solution</summary>\n\n```{lang}\n{solution.rstrip()}\n```\n\n</details>"
        elif paste.get("solution"):
            shown += ("<details>\n<summary>An answer that passes</summary>\n\nWritten by me and not by a model.\n\n```text\n"
                      + paste["solution"].rstrip() + "\n```\n\n</details>")
        if shown:
            add("markdown", shown)
    if lab.get("finish"):
        add("markdown", "## What you have now\n\n" + lab["finish"])
    return {"cells": cells, "metadata": {
        "colab": {"name": lab["title"], "provenance": []},
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}


def as_text(notebook: dict) -> str:
    return json.dumps(notebook, indent=1, ensure_ascii=False) + "\n"


def write_notebooks(labs_dir: str | Path, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for entry in load_manifest(labs_dir):
        if is_step_lab(entry):
            path = out / f"{entry['id']}.ipynb"
            path.write_text(as_text(build_notebook(load_lab(labs_dir, entry))), encoding="utf-8")
            paths.append(path)
    return paths
