"""The Excel worksheets are up to date, have no error cells and give the results of the labs."""
import contextlib
import io
import os
import shutil
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from labrunner.labs import load_lab, load_manifest
from labrunner.worksheets import WORKSHEETS, build, calculate

ROOT = Path(__file__).resolve().parents[1]
OUT, DATA = ROOT / "worksheets", ROOT / "data" / "company"
OFFICE = shutil.which("soffice") or shutil.which("libreoffice")


def grid(book):
    return {(s.title, c.coordinate): c.value for s in book for row in s.iter_rows() for c in row if c.value is not None}


def values(lab_id):
    return openpyxl.load_workbook(OUT / f"{lab_id}.xlsx", data_only=True)


def lab_result(lab_id, step):
    """The names a lab holds after the solution of a step."""
    lab = load_lab(ROOT / "labs", next(e for e in load_manifest(ROOT / "labs") if e["id"] == lab_id))
    names, here = {}, os.getcwd()
    os.chdir(ROOT / "data")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(lab.get("setup", ""), names)
            exec(lab["steps"][step - 1]["solution"], names)
    finally:
        os.chdir(here)
    return names


@pytest.mark.parametrize("lab_id", WORKSHEETS)
def test_file_is_up_to_date(lab_id):
    tmp = io.BytesIO()
    build(lab_id, DATA).save(tmp)
    assert grid(openpyxl.load_workbook(OUT / f"{lab_id}.xlsx")) == grid(openpyxl.load_workbook(tmp)), "run: labrunner worksheets"


def test_no_file_without_a_builder():
    assert sorted(p.stem for p in OUT.glob("*.xlsx")) == sorted(WORKSHEETS)


@pytest.mark.parametrize("lab_id", WORKSHEETS)
def test_no_errors_and_plain_look(lab_id):
    formulas, results = openpyxl.load_workbook(OUT / f"{lab_id}.xlsx"), grid(values(lab_id))
    for sheet in formulas:
        for cell in (c for row in sheet.iter_rows() for c in row):
            assert not cell.fill.fill_type, f"{sheet.title}!{cell.coordinate} has a colour"
            if isinstance(cell.value, str) and cell.value.startswith("="):
                shown = results.get((sheet.title, cell.coordinate))
                empty_flag = lab_id == "explain-the-profit-gap" and cell.column_letter == "G"
                assert shown is not None or empty_flag, f"{sheet.title}!{cell.coordinate} has no result"
                assert not str(shown).startswith("#"), f"{sheet.title}!{cell.coordinate} is {shown}"
            assert "\u2014" not in str(cell.value) and "\u2013" not in str(cell.value)
    for name in ("Work", "Solved"):
        assert any("invented data" in str(v) for (s, _), v in results.items() if s == name)


def test_lab_1_results():
    s = values("first-python-pnl")["Solved"]
    lab = lab_result("first-python-pnl", 5)
    assert s["B14"].value == lab_result("first-python-pnl", 3)["operating_costs"] == 21425
    assert s["B15"].value == lab["plan"] == 2575
    assert s["D15"].value == pytest.approx(lab["test"]) == pytest.approx(775)
    assert s["B16"].value * 100 == pytest.approx(lab_result("first-python-pnl", 4)["margin"])
    assert round(s["D17"].value * 100) == -70


def test_lab_3_results():
    s = values("ledger-to-pnl")["Solved"]
    early, late = lab_result("ledger-to-pnl", 4), lab_result("ledger-to-pnl", 5)
    assert s["B6"].value == lab_result("ledger-to-pnl", 2)["total"]
    assert {s[f"A{r}"].value: s[f"D{r}"].value for r in range(10, 22)} == late["totals"]
    assert s["D22"].value == 0
    names = ("revenue", "cost_of_goods", "gross_profit", "operating_costs", "operating_profit")
    assert [s[f"B{r}"].value for r in range(26, 31)] == [late[n] for n in names]
    assert [s[f"C{r}"].value for r in range(26, 31)] == [early[n] for n in names]


def test_lab_4_results():
    s = values("explain-the-profit-gap")["Solved"]
    lab, walk = lab_result("explain-the-profit-gap", 3), lab_result("explain-the-profit-gap", 4)
    for r in range(9, 49):
        key = s[f"A{r}"].value, s[f"B{r}"].value
        assert (s[f"C{r}"].value, s[f"D{r}"].value) == (lab["budget"][key], lab["actual"][key])
        assert (s[f"G{r}"].value == "explain") == (key in lab["flagged"])
    assert s["G49"].value == len(lab["flagged"])
    assert [s[f"E{r}"].value for r in (53, 54, 55)] == [walk["revenue_effect"], walk["goods_effect"], walk["costs_effect"]]
    assert (s["C56"].value, s["D56"].value, s["E57"].value, s["E58"].value) == (walk["planned_profit"], walk["end"], walk["end"], 0)
    assert s["A61"].value == lab_result("explain-the-profit-gap", 5)["comment"]


def checks(book, lab_id):
    columns = {"first-python-pnl": "EF", "ledger-to-pnl": "F", "explain-the-profit-gap": "H"}[lab_id]
    found = [c.value for col in columns for c in book["Work"][col] if c.value and not str(c.value).startswith("Check")]
    return found


@pytest.mark.parametrize("lab_id", WORKSHEETS)
def test_every_check_starts_empty(lab_id):
    assert set(checks(values(lab_id), lab_id)) == {"empty"}


def filled(lab_id, tmp_path, change=()):
    """The file after a reader has filled in every cell and changed some numbers on Work."""
    book = openpyxl.load_workbook(OUT / f"{lab_id}.xlsx")
    for row in book["Work"].iter_rows():
        for cell in row:
            if cell.value is None and cell.border.left.style:
                cell.value = book["Solved"][cell.coordinate].value
    for cell, value in dict(change).items():
        book["Work"][cell] = value
    path = tmp_path / "filled.xlsx"
    book.save(path)
    calculate(path)
    return openpyxl.load_workbook(path, data_only=True)


@pytest.mark.skipif(not OFFICE, reason="needs LibreOffice")
@pytest.mark.parametrize("lab_id", WORKSHEETS)
def test_every_check_passes_when_filled(lab_id, tmp_path):
    assert set(checks(filled(lab_id, tmp_path), lab_id)) == {"right"}


@pytest.mark.skipif(not OFFICE, reason="needs LibreOffice")
def test_other_numbers_and_a_forgotten_account(tmp_path):
    book = filled("first-python-pnl", tmp_path, {"C6": -0.02, "C7": 0})
    assert book["Work"]["D15"].value == pytest.approx(1375) and set(checks(book, "first-python-pnl")) == {"right"}
    book = filled("explain-the-profit-gap", tmp_path, {"B5": 0.01, "B6": 20})
    assert book["Work"]["G49"].value == 3 and set(checks(book, "explain-the-profit-gap")) == {"right"}
    work = filled("ledger-to-pnl", tmp_path, {"E21": None})["Work"]
    assert (work["B30"].value, work["B33"].value, work["B34"].value) == (3092, 1, 839)
    assert [work[f"F{r}"].value for r in (28, 29, 30, 33, 34)] == ["right"] + ["an account is missing"] * 4


@pytest.mark.skipif(not OFFICE, reason="needs LibreOffice")
def test_a_wrong_formula_is_not_right(tmp_path):
    work = filled("ledger-to-pnl", tmp_path, {"D10": "=B10+C10", "B26": "=SUMIF(E10:E21,A26,D10:D21)"})["Work"]
    assert work["F10"].value == "not yet" and work["F26"].value == "not yet"
