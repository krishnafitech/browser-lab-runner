"""Excel worksheets: the same job as a lab, with live formulas.

Every workbook has a sheet Work with empty cells in a frame, a sheet Solved with the
same layout and the formulas, and the ledger if the lab needs it. The checks on Work
compare with Solved. Solved reads the numbers that a reader may change from Work, so
the checks stay right for other numbers.

Building needs openpyxl. The results are calculated by LibreOffice and stored in the
file, so that a viewer without a calculator shows them too.
"""
from __future__ import annotations

import csv
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

AMOUNT = "#,##0"
PERCENT = "0.0%"
FONT = "Arial"
HOW = "Write a formula in each cell with a frame. The Check column says right or not yet."
STUCK = "If you are stuck, open the sheet Solved. The same cell there has my formula."
SOURCE = "Source: invented data of Demo Retail Ltd, January 2026, in INR thousand. No real company."


class Pair:
    """The sheets Work and Solved, written side by side so that both have the same layout."""

    def __init__(self, title: str, widths: list[int], check: str):
        from openpyxl import Workbook

        self.book = Workbook()
        self.work = self.book.active
        self.work.title = "Work"
        self.solved = self.book.create_sheet("Solved")
        self.check = check
        for sheet in (self.work, self.solved):
            for n, width in enumerate(widths):
                sheet.column_dimensions["ABCDEFGHIJ"[n]].width = width
            sheet.page_setup.orientation = "landscape"
            sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
            sheet.sheet_properties.pageSetUpPr.fitToPage = True
        self.text("A1", title, bold=True)
        self._put(self.work, "A2", HOW)
        self._put(self.work, "A3", STUCK)
        self._put(self.solved, "A2", "The same sheet with the formulas filled in.")
        self._put(self.solved, "A3", "Change numbers on Work, not here. This sheet reads them from there.")

    def _put(self, sheet, cell, value, fmt=None, bold=False, frame=False, right=False):
        from openpyxl.styles import Alignment, Border, Font, Side

        c = sheet[cell]
        c.value = value
        c.font = Font(name=FONT, size=11, bold=bold)
        if fmt:
            c.number_format = fmt
        if frame:
            line = Side(style="thin")
            c.border = Border(left=line, right=line, top=line, bottom=line)
        if right:
            c.alignment = Alignment(horizontal="right")
        elif isinstance(value, str) and not fmt and not cell.startswith("A"):
            c.alignment = Alignment(horizontal="left", indent=1)
        return c

    def text(self, cell: str, value: str, bold: bool = False, right: bool = False) -> None:
        for sheet in (self.work, self.solved):
            self._put(sheet, cell, value, bold=bold, right=right)

    def head(self, row: int, names: str, numbers: str) -> None:
        """Column names, separated by |. The columns in `numbers` are aligned to the right."""
        for letter, name in zip("ABCDEFGHIJ", names.split("|")):
            if name.startswith("Check"):
                self._put(self.work, f"{letter}{row}", name, bold=True)
            elif name:
                self.text(f"{letter}{row}", name, bold=True, right=letter in numbers)

    def given(self, cell: str, value, fmt: str = AMOUNT) -> None:
        """A number of the lab. The reader may change it on Work, and Solved follows."""
        self._put(self.work, cell, value, fmt)
        self._put(self.solved, cell, f"=Work!{cell}", fmt)

    def fill(self, cell: str, formula: str, fmt: str = AMOUNT, bold: bool = False) -> None:
        """A cell for the reader: empty on Work, the formula on Solved."""
        self._put(self.work, cell, None, fmt, frame=True, bold=bold)
        self._put(self.solved, cell, formula, fmt, bold=bold)

    def checks(self, row: int, columns: str, tolerance: float = 0.005, also: str = "",
               column: str = "") -> None:
        """One check for the cells of a row. `also` is a second test with its own message."""
        cells = [f"{c}{row}" for c in columns]
        near = ",".join(f"ABS({c}-Solved!{c})<{tolerance}" for c in cells)
        right = f"AND({near})" if len(cells) > 1 else near
        filled = f"COUNT({cells[0]}:{cells[-1]})<{len(cells)}"
        other = also or '"not yet"'
        self.rule(row, f'=IF({filled},"empty",IF({right},"right",{other}))', column)

    def rule(self, row: int, formula: str, column: str = "") -> None:
        self._put(self.work, f"{column or self.check}{row}", formula)

    def source(self, row: int) -> None:
        self.text(f"A{row}", SOURCE)

    def ledger(self, data: Path) -> None:
        sheet = self.book.create_sheet("Ledger")
        with open(data / "ledger_january.csv", newline="") as f:
            lines = list(csv.reader(f))
        for r, line in enumerate(lines, 1):
            for c, value in zip("ABCDEF", line):
                if r > 1 and c == "B":
                    value = date.fromisoformat(value)
                elif r > 1 and c in "EF":
                    value = int(value)
                fmt = "yyyy-mm-dd" if c == "B" and r > 1 else AMOUNT if c in "EF" else None
                self._put(sheet, f"{c}{r}", value, fmt, bold=r == 1, right=r == 1 and c in "EF")
        for c, width in zip("ABCDEF", (10, 13, 22, 14, 11, 11)):
            sheet.column_dimensions[c].width = width
        sheet.freeze_panes = "A2"
        self.last = len(lines)


def first_python_pnl(data: Path):
    p = Pair("Lab 1: a one-month P&L and one test", [25, 12, 12, 12, 14, 14], "E")
    p.head(5, "Line|Plan|Change|Test|Check plan|Check test", "BCD")
    rows = [("Revenue", 60000), ("Cost of goods sold", 36000), ("Gross profit", "=B6-B7"),
            ("Sales", 5530), ("Marketing", 4075), ("Operations", 4910), ("IT", 4400), ("Finance", 2510),
            ("Operating costs", "=SUM(B9:B13)"), ("Operating profit", "=B8-B14"), ("Operating margin", "=B15/B6")]
    test = {6: "=B6*(1+C6)", 7: "=B7*(1+C7)", 8: "=D6-D7", 14: "=B14*(1+C14)", 15: "=D8-D14", 16: "=D15/D6"}
    change = {6: 0, 7: 0.05, 14: 0}
    for row, (name, value) in enumerate(rows, 6):
        fmt = PERCENT if row == 16 else AMOUNT
        result = isinstance(value, str)
        p.text(f"A{row}", name, bold=result)
        if result:
            p.fill(f"B{row}", value, fmt)
            p.checks(row, "B", 0.0005 if row == 16 else 0.005)
        else:
            p.given(f"B{row}", value)
        if row in change:
            p.given(f"C{row}", change[row], PERCENT)
        if row in test:
            p.fill(f"D{row}", test[row], fmt)
            p.checks(row, "D", 0.0005 if row == 16 else 0.005, column="F")
    p.text("A17", "Profit, test against plan", bold=True)
    p.fill("D17", "=D15/B15-1", PERCENT)
    p.checks(17, "D", 0.0005, column="F")
    p.text("A19", "Test is the plan with the change of column C. The cost centers need no test of their own.")
    p.text("A20", "The two last lines are already in percent, so do not multiply by 100.")
    p.source(22)
    return p.book


def ledger_to_pnl(data: Path):
    from openpyxl.worksheet.datavalidation import DataValidation

    p = Pair("Lab 3: from the ledger to the P&L", [38, 13, 13, 20, 23, 25], "F")
    p.text("A5", "Step 1. Add up one account", bold=True)
    p.text("A6", "Travel")
    p.fill("B6", "=SUMIF(Ledger!C:C,A6,Ledger!E:E)")
    p.checks(6, "B")
    p.text("A8", "Step 2. Add up every account", bold=True)
    p.head(9, "Account|Debit|Credit|Debit minus credit|Line in the report|Check", "BCD")
    lines = {"Bank": "Balance sheet", "Inventory": "Balance sheet", "Revenue": "Revenue",
             "Cost of Goods Sold": "Cost of goods sold"}
    accounts = ["Bank", "Inventory", "Revenue", "Cost of Goods Sold", "Salaries", "Travel", "Software",
                "Marketing Programs", "Rent", "Utilities", "Training", "Professional Fees"]
    first, last = 10, 9 + len(accounts)
    for row, name in enumerate(accounts, first):
        p.text(f"A{row}", name)
        p.fill(f"B{row}", f"=SUMIF(Ledger!C:C,A{row},Ledger!E:E)")
        p.fill(f"C{row}", f"=SUMIF(Ledger!C:C,A{row},Ledger!F:F)")
        p.fill(f"D{row}", f"=B{row}-C{row}")
        p.checks(row, "BCD")
        p.text(f"E{row}", lines.get(name, "Operating costs"))
    p._put(p.work, f"E{last}", None, frame=True)
    choice = DataValidation(type="list", allow_blank=True,
                            formula1='"Revenue,Cost of goods sold,Operating costs,Balance sheet"')
    p.work.add_data_validation(choice)
    choice.add(f"E{first}:E{last}")
    total = last + 1
    p.text(f"A{total}", "All accounts", bold=True)
    for c in "BCD":
        p.fill(f"{c}{total}", f"=SUM({c}{first}:{c}{last})", bold=True)
    p.checks(total, "BCD")

    p.text("A24", "Step 3. Build the P&L", bold=True)
    p.head(25, "Line|Amount||||Check", "B")
    p._put(p.solved, "C25", "First try", bold=True, right=True)
    tag, amount = f"$E${first}:$E${last}", f"$D${first}:$D${last}"
    pnl = [("Revenue", f"=-SUMIF({tag},A26,{amount})"), ("Cost of goods sold", f"=SUMIF({tag},A27,{amount})"),
           ("Gross profit", "=B26-B27"), ("Operating costs", f"=SUMIF({tag},A29,{amount})"),
           ("Operating profit", "=B28-B29")]
    early = ["=B26", "=B27", "=C26-C27", f"=B29-D{last}", "=C28-C29"]
    for row, ((name, formula), old) in enumerate(zip(pnl, early), 26):
        p.text(f"A{row}", name, bold=row in (28, 30))
        p.fill(f"B{row}", formula)
        p._put(p.solved, f"C{row}", old, AMOUNT)
        also = f'IF(ABS(B{row}-Solved!C{row})<0.005,"an account is missing","not yet")' if row > 28 else ""
        p.checks(row, "B", also=also)
    p._put(p.solved, "D30", "First try: without Professional Fees")

    p.text("A32", "Step 4. Find what the report forgot", bold=True)
    p.text("A33", "Accounts without a line in the report")
    p.fill("B33", f"=COUNTBLANK(E{first}:E{last})")
    p.text("A34", "Their amount")
    p.fill("B34", f'=SUMPRODUCT((E{first}:E{last}="")*D{first}:D{last})')
    count = f"COUNTBLANK(E{first}:E{last})"
    p.rule(33, f'=IF(COUNT(B33)<1,"empty",IF(B33<>{count},"not yet",IF(B33=0,"right","an account is missing")))')
    p.rule(34, f'=IF(COUNT(B34)<1,"empty",IF(ABS(B34-SUMPRODUCT((E{first}:E{last}="")*Solved!D{first}:D{last}))>0.005,'
               f'"not yet",IF({count}=0,"right","an account is missing")))')
    p._put(p.work, "A35", "Then choose a line for this account in column E, and look at the profit again.")
    p.source(37)
    p.ledger(data)
    return p.book


def explain_the_profit_gap(data: Path):
    from openpyxl.styles import Alignment

    p = Pair("Lab 4: from the planned to the actual profit", [19, 22, 11, 11, 17, 12, 12, 11], "H")
    p.text("A5", "Limit in percent")
    p.given("B5", 0.05, PERCENT)
    p.text("A6", "Limit in amount")
    p.given("B6", 50)
    p.text("A7", "Variance is actual minus budget. A line needs an explanation when it reaches both limits.")
    p.head(8, "Cost center|Account|Budget|Actual|Variance|In percent|Explain?|Check", "CDEF")
    with open(data / "budget_vs_actual.csv", newline="") as f:
        budget = [r for r in csv.DictReader(f) if r["month"] == "2026-01"]
    first, last = 9, 8 + len(budget)
    for row, line in enumerate(budget, first):
        p.text(f"A{row}", line["cost_center"])
        p.text(f"B{row}", line["account"])
        p.given(f"C{row}", int(line["budget"]))
        p.fill(f"D{row}", f"=SUMIFS(Ledger!E:E,Ledger!D:D,A{row},Ledger!C:C,B{row})"
                          f"-SUMIFS(Ledger!F:F,Ledger!D:D,A{row},Ledger!C:C,B{row})")
        p.fill(f"E{row}", f"=D{row}-C{row}")
        p.fill(f"F{row}", f"=E{row}/C{row}", PERCENT)
        p.fill(f"G{row}", f'=IF(AND(ABS(F{row})>=$B$5,ABS(E{row})>=$B$6),"explain","")', None)
        near = ",".join(f"ABS({c}{row}-Solved!{c}{row})<{t}" for c, t in zip("DEF", (0.005, 0.005, 0.0005)))
        p.rule(row, f'=IF(COUNT(D{row}:F{row})<3,"empty",IF(AND({near},G{row}=Solved!G{row}),"right","not yet"))')
    total = last + 1
    p.text(f"A{total}", "All lines", bold=True)
    for c in "CDE":
        p.fill(f"{c}{total}", f"=SUM({c}{first}:{c}{last})", bold=True)
    p.fill(f"F{total}", f"=E{total}/C{total}", PERCENT, bold=True)
    p.fill(f"G{total}", f'=COUNTIF(G{first}:G{last},"explain")', bold=True)
    p.checks(total, "CDEFG", 0.0005)

    p.text("A51", "The way from the planned to the actual profit", bold=True)
    p.head(52, "Line||Plan|Actual|Effect on profit|||Check", "CDE")
    account = "SUMIF(Ledger!C:C,\"{0}\",Ledger!E:E)-SUMIF(Ledger!C:C,\"{0}\",Ledger!F:F)"
    p.text("A53", "Revenue")
    p.given("C53", 60000)
    p.fill("D53", "=-(" + account.format("Revenue") + ")")
    p.fill("E53", "=D53-C53")
    p.text("A54", "Cost of goods sold")
    p.given("C54", 36000)
    p.fill("D54", "=" + account.format("Cost of Goods Sold"))
    p.fill("E54", "=C54-D54")
    p.text("A55", "Operating costs")
    p.fill("C55", f"=C{total}")
    p.fill("D55", f"=D{total}")
    p.fill("E55", "=C55-D55")
    p.text("A56", "Operating profit", bold=True)
    p.fill("C56", "=C53-C54-C55")
    p.fill("D56", "=D53-D54-D55")
    p.fill("E56", "=SUM(E53:E55)")
    p.text("A57", "Planned profit plus the effects")
    p.fill("E57", "=C56+E56")
    p.text("A58", "Gap to the actual profit, must be 0")
    p.fill("E58", "=E57-D56")
    for row, cells in ((53, "DE"), (54, "DE"), (55, "CDE"), (56, "CDE"), (57, "E"), (58, "E")):
        p.checks(row, cells)

    soft = next(r for r, x in enumerate(budget, first) if (x["cost_center"], x["account"]) == ("IT", "Software"))
    p.text("A60", "The comment, with the numbers from the cells", bold=True)
    p.fill("A61", f'="Operating costs are "&TEXT(E55,"#,##0")&" below budget. IT Software is "&TEXT(-E{soft},"#,##0")'
                  f'&" of this, or "&TEXT(E{soft}/E{total}*100,"0")&" percent. The other 39 lines together make "'
                  f'&TEXT(E55+E{soft},"#,##0")&"."')
    p.rule(61, f'=IF(A61="","empty",IF(AND(ISNUMBER(SEARCH(TEXT(Solved!E55,"#,##0"),A61)),'
               f'ISNUMBER(SEARCH(TEXT(-Solved!E{soft},"#,##0"),A61)),'
               f'ISNUMBER(SEARCH(TEXT(Solved!E{soft}/Solved!E{total}*100,"0"),A61))),"right","not yet"))')
    for sheet in (p.work, p.solved):
        sheet.merge_cells("A61:G61")
        sheet.row_dimensions[61].height = 32
        sheet["A61"].alignment = Alignment(wrap_text=True, vertical="top")
    p._put(p.work, "A62", "Join text and cells with &, for example TEXT(E55,\"#,##0\"). The check looks for the three numbers.")
    p.source(64)
    p.ledger(data)
    return p.book


WORKSHEETS = {
    "first-python-pnl": first_python_pnl,
    "ledger-to-pnl": ledger_to_pnl,
    "explain-the-profit-gap": explain_the_profit_gap,
}


def build(lab_id: str, data: str | Path = "data/company"):
    book = WORKSHEETS[lab_id](Path(data))
    book.properties.creator = "browser-lab-runner"
    book.properties.title = lab_id
    return book


def calculate(path: str | Path) -> None:
    """Let LibreOffice calculate a copy, and store its results next to the formulas in the file."""
    from openpyxl import load_workbook

    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        raise RuntimeError("LibreOffice is needed to calculate the worksheets")
    path = Path(path)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([office, f"-env:UserInstallation=file://{tmp}/profile", "--headless", "--convert-to",
                        "xlsx:Calc MS Excel 2007 XML", "--outdir", tmp, str(path)],
                       check=True, capture_output=True, timeout=180)
        values = load_workbook(Path(tmp) / path.name, data_only=True)
    with zipfile.ZipFile(path) as z:
        parts = [(info, z.read(info)) for info in z.infolist()]
    names = load_workbook(path).sheetnames
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, body in parts:
            m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", info.filename)
            if m:
                body = _store(body.decode("utf-8"), values[names[int(m[1]) - 1]]).encode("utf-8")
            z.writestr(info.filename, body)


def _store(xml: str, sheet) -> str:
    def cell(m: re.Match) -> str:
        value = sheet[m["ref"]].value
        attributes = re.sub(r'\s+t="\w+"', "", m["rest"])
        if isinstance(value, bool):
            kind, text = ' t="b"', str(int(value))
        elif isinstance(value, (int, float)):
            kind, text = "", repr(value)
        else:
            text = "" if value is None else str(value)
            kind = ' t="e"' if text.startswith("#") else ' t="str"'
        return f'<c r="{m["ref"]}"{attributes}{kind}>{m["f"]}<v>{escape(text)}</v></c>'

    return re.sub(r'<c r="(?P<ref>[A-Z]+\d+)"(?P<rest>[^>]*)>(?P<f><f>.*?</f>)<v\s*(?:/>|></v>)</c>', cell, xml)


def write_worksheets(out: str | Path = "worksheets", data: str | Path = "data/company") -> list[Path]:
    Path(out).mkdir(parents=True, exist_ok=True)
    paths = []
    for lab_id in WORKSHEETS:
        path = Path(out) / f"{lab_id}.xlsx"
        build(lab_id, data).save(path)
        calculate(path)
        paths.append(path)
    return paths
