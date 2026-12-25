"""One invented company whose numbers every lab shares.

Demo Retail Ltd is not a real company. The figures come from this file and a fixed seed,
so every run writes the same CSV. A few effects are planted on purpose. Labs and tests
rely on them, and PLANTED lists them.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

COMPANY = "Demo Retail Ltd"
YEAR = 2026
UNIT = "INR thousand"
COST_CENTERS = ["Sales", "Marketing", "Operations", "IT", "Finance"]
ACCOUNTS = [
    "Salaries", "Travel", "Software", "Marketing Programs",
    "Rent", "Utilities", "Training", "Professional Fees",
]

# Monthly budget by cost center and account, in INR thousand.
BASE = {
    "Sales":      [4200, 520, 180, 150, 260, 60, 90, 70],
    "Marketing":  [1900, 140, 220, 1450, 150, 35, 60, 120],
    "Operations": [3600, 160, 140, 40, 520, 310, 80, 60],
    "IT":         [2400, 90, 1250, 20, 180, 140, 110, 210],
    "Finance":    [1700, 60, 160, 10, 120, 30, 50, 380],
}

# (cost center, account, first month, last month, change in actual against budget)
PLANTED = [
    ("Sales", "Travel", 6, 9, 0.35),               # sales kick-off and customer visits
    ("Sales", "Training", 1, 12, -0.08),           # courses postponed
    ("Sales", "Software", 1, 12, 0.06),            # extra seats bought
    ("Marketing", "Marketing Programs", 10, 12, 0.22),  # year-end campaign
    ("IT", "Software", 1, 12, -0.15),              # licences renegotiated
    ("Operations", "Utilities", 4, 6, 0.12),       # summer power cost
    ("Finance", "Professional Fees", 3, 3, 0.40),  # audit fee in March
]
NOISE = 0.015  # every other line moves by at most 1.5 percent


def build(seed: int = 7) -> list[dict]:
    """Return one row per month, cost center and account."""
    rng = random.Random(seed)
    rows = []
    for month in range(1, 13):
        for cc in COST_CENTERS:
            for account, base in zip(ACCOUNTS, BASE[cc]):
                budget = base
                change = rng.uniform(-NOISE, NOISE)
                for p_cc, p_account, first, last, effect in PLANTED:
                    if (p_cc, p_account) == (cc, account) and first <= month <= last:
                        change += effect
                rows.append({
                    "month": f"{YEAR}-{month:02d}",
                    "cost_center": cc,
                    "account": account,
                    "budget": budget,
                    "actual": round(budget * (1 + change)),
                })
    return rows


def write_csv(out_dir: str | Path, seed: int = 7) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "budget_vs_actual.csv"
    rows = build(seed)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def annual(rows: list[dict], cost_center: str) -> list[dict]:
    """Full-year budget and actual by account for one cost center."""
    out = []
    for account in ACCOUNTS:
        sel = [r for r in rows if r["cost_center"] == cost_center and r["account"] == account]
        out.append({"account": account, "budget": sum(r["budget"] for r in sel), "actual": sum(r["actual"] for r in sel)})
    return out


# Sales team for the 2027 plan. Every full-time person costs 105 a month, in INR thousand,
# so the opening team of 40 FTE costs 4,200 a month, the same as the Sales salary budget.
FULL_TIME_PAY = 105
PLAN_HIRES = [2, 4, 4, 7, 9, 10]   # start month of each new hire
PLAN_LEAVERS = [3, 8]              # last month of each leaver


def build_positions() -> list[dict]:
    """Return one row per position: FTE, monthly full-time pay, first and last month paid in 2027."""
    rows = []

    def add(kind, fte, start, end):
        rows.append({"position": f"P{len(rows) + 1:02d}", "type": kind, "fte": fte,
                     "monthly_pay": FULL_TIME_PAY, "start_month": start, "end_month": end})

    for end in PLAN_LEAVERS:
        add("leaver", 1.0, 1, end)
    for _ in range(36):
        add("current", 1.0, 1, 12)
    for _ in range(4):
        add("current", 0.5, 1, 12)
    for start in PLAN_HIRES:
        add("hire", 1.0, start, 12)
    return rows


def write_positions(out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "sales_positions_2027.csv"
    rows = build_positions()
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


# January 2026 ledger. Operating costs are the January actuals of build(). Every entry has two
# lines, one debit and one credit, so the file balances.
WEEK_END = ["2026-01-09", "2026-01-16", "2026-01-23", "2026-01-30"]
WEEK_SALES = [14600, 15100, 14900, 14800]
WEEK_COST_OF_GOODS = [8900, 9150, 9000, 8950]
LEDGER_COLUMNS = ["entry", "date", "account", "cost_center", "debit", "credit"]


def build_ledger() -> list[dict]:
    """The correct January ledger: 48 entries, 96 lines, in INR thousand."""
    rows = []

    def entry(date, debit_account, credit_account, cost_center, amount):
        number = f"J{len(rows) // 2 + 1:03d}"
        rows.append(dict(zip(LEDGER_COLUMNS, [number, date, debit_account, cost_center, amount, 0])))
        rows.append(dict(zip(LEDGER_COLUMNS, [number, date, credit_account, cost_center, 0, amount])))

    for date, sales, goods in zip(WEEK_END, WEEK_SALES, WEEK_COST_OF_GOODS):
        entry(date, "Bank", "Revenue", "Sales", sales)
        entry(date, "Cost of Goods Sold", "Inventory", "Sales", goods)
    for r in build():
        if r["month"] == f"{YEAR}-01":
            entry("2026-01-31", r["account"], "Bank", r["cost_center"], r["actual"])
    return rows


def build_raw_ledger() -> list[dict]:
    """The same ledger as a system might export it: 100 lines, 6 of them bad."""
    rows = [dict(r) for r in build_ledger()]
    rows[30]["account"] = ""               # account left blank
    rows[56]["debit"] = "pending"          # text where a number belongs
    rows += [dict(r) for r in rows[4:6]]   # one entry exported twice
    rows += [dict(zip(LEDGER_COLUMNS, ["J049", "2026-02-02", a, "IT", d, c]))
             for a, d, c in (("Software", 310, 0), ("Bank", 0, 310))]  # belongs to February
    return rows


def build_review_ledger() -> list[dict]:
    """The raw ledger with three more mistakes that simple rules do not look for: 7 bad entries in all."""
    rows = build_raw_ledger()

    def line(entry, account):
        return next(r for r in rows if r["entry"] == entry and r["account"] == account)

    line("J030", "Utilities")["account"] = "Utilites"          # misspelled account
    line("J020", "Marketing Programs")["debit"] = 1342         # digits swapped, the Bank line has 1432
    for r in (line("J047", "Training"), line("J047", "Bank")):
        r["debit"], r["credit"] = r["credit"], r["debit"]      # debit and credit on the wrong sides
    return rows


def write_ledgers(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in (("ledger_january.csv", build_ledger()), ("ledger_january_raw.csv", build_raw_ledger()),
                       ("ledger_january_review.csv", build_review_ledger())):
        path = out / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LEDGER_COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        paths.append(path)
    return paths


# Four supplier invoices as plain text, in INR. Planted on purpose: two dates that can be mixed up,
# a balance next to the total, an invoice without a number, and a total that the supplier added up wrong.
INVOICES = """NORTHLIGHT SOFTWARE
Invoice number: NL-2041
Invoice date: 12-01-2026
Due date: 11-02-2026
Bill to: Demo Retail Ltd
For: planning software, January to March
Net amount: 1,20,000.00
GST 18%: 21,600.00
Total: 1,41,600.00
-----
RIVERSIDE PRINT WORKS
Bill number: 778
Pay by: 18-02-2026
Bill date: 19-01-2026
Bill to: Demo Retail Ltd
For: store posters and price cards
Taxable value: 48,500.00
GST 18%: 8,730.00
Total: 57,230.00
Advance received: 10,000.00
Balance due: 47,230.00
-----
KAVERI FACILITY SERVICES
Invoice number: will follow by e-mail
Invoice date: 23-01-2026
Due date: 22-02-2026
Bill to: Demo Retail Ltd
For: cleaning, January
Net amount: 35,000.00
GST 18%: 6,300.00
Total: 41,300.00
-----
MERIDIAN TRAINING
Invoice number: MT/26/014
Invoice date: 28-01-2026
Due date: 27-02-2026
Bill to: Demo Retail Ltd
For: sales workshop, 2 days
Net amount: 82,000.00
GST 18%: 14,760.00
Total: 97,660.00
"""


def write_invoices(out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "invoices_january.txt"
    path.write_text(INVOICES, encoding="utf-8", newline="\n")
    return path


# Twelve monthly cost exports. The numbers are the actuals of build(). The form changes during the year, on
# purpose: column names from April, thousands with a comma from July, semicolons from September, a line with
# the total in May and June, and a November file that holds October again. The right November file came later.
def monthly_files() -> dict[str, str]:
    """File name and content of the twelve exports, the file sent again and the control totals."""
    rows = build()

    def export(month: int, form: int) -> str:
        lines = [(r["month"], r["cost_center"], r["account"], r["actual"]) for r in rows if r["month"] == f"{YEAR}-{month:02d}"]
        if form in (5, 6):
            lines.append((f"{YEAR}-{month:02d}", "", "Total", sum(line[3] for line in lines)))
        head = ["month", "cost_center", "account", "amount"] if form < 4 else ["period", "department", "account", "amount"]
        sep = "," if form < 9 else ";"
        text = [sep.join(head)]
        for period, center, account, amount in lines:
            shown = str(amount)
            if form >= 7 and amount >= 1000:
                shown = f"{amount:,}" if sep == ";" else f'"{amount:,}"'
            text.append(sep.join([period, center, account, shown]))
        return "\n".join(text) + "\n"

    files = {f"costs_{YEAR}_{m:02d}.csv": export(10 if m == 11 else m, m) for m in range(1, 13)}
    files[f"sent_again_{YEAR}_11.csv"] = export(11, 11)
    control = ["month,lines,total"]
    for m in range(1, 13):
        amounts = [r["actual"] for r in rows if r["month"] == f"{YEAR}-{m:02d}"]
        control.append(f"{YEAR}-{m:02d},{len(amounts)},{sum(amounts)}")
    files["control_totals.csv"] = "\n".join(control) + "\n"
    return files


def write_monthly_files(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "monthly"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in monthly_files().items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        paths.append(out / name)
    return paths


def later_files() -> dict[str, str]:
    """Two files that arrive after the first load of the year.

    October corrected: the small Marketing Programs cost of Finance belongs to Marketing. The line is gone and
    its amount is in the Marketing line, so the total stays the same and there is one line less.
    December broken: one amount in the middle is not a number.
    """
    files = monthly_files()
    october = files[f"costs_{YEAR}_10.csv"].splitlines()
    source = f"{YEAR}-10;Finance;Marketing Programs;"
    target = f"{YEAR}-10;Marketing;Marketing Programs;"
    moved = next(int(line.split(";")[3]) for line in october if line.startswith(source))
    corrected = []
    for line in october:
        if line.startswith(source):
            continue
        if line.startswith(target):
            line = f"{target}{int(line.split(';')[3].replace(',', '')) + moved:,}"
        corrected.append(line)
    december = files[f"costs_{YEAR}_12.csv"].splitlines()
    december[20] = december[20].rsplit(";", 1)[0] + ";n/a"
    return {f"corrected_{YEAR}_10.csv": "\n".join(corrected) + "\n", f"broken_{YEAR}_12.csv": "\n".join(december) + "\n"}


def write_later_files(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "later"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in later_files().items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        paths.append(out / name)
    return paths


# In July 2026 the names change. Operations is called Stores and Logistics, and the account Software is split into
# Licences and Cloud Services. The amounts stay the same. The mapping gives the old name for each name in the data.
# One line is missing on purpose: Cloud Services.
NEW_CENTER = {"Operations": "Stores and Logistics"}
LICENCE_SHARE = 0.62


def build_new_names() -> list[dict]:
    """The costs of 2026 with the names of each time: 480 lines and one more for each split."""
    out = []
    for r in build():
        line = {"month": r["month"], "cost_center": r["cost_center"], "account": r["account"], "amount": r["actual"]}
        if r["month"] < f"{YEAR}-07":
            out.append(line)
            continue
        line["cost_center"] = NEW_CENTER.get(line["cost_center"], line["cost_center"])
        if line["account"] != "Software":
            out.append(line)
            continue
        licences = round(line["amount"] * LICENCE_SHARE)
        out.append(dict(line, account="Licences", amount=licences))
        out.append(dict(line, account="Cloud Services", amount=line["amount"] - licences))
    return out


def write_new_names(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "mapping"
    out.mkdir(parents=True, exist_ok=True)
    centers = [{"name": c, "report": c} for c in COST_CENTERS] + [{"name": n, "report": o} for o, n in NEW_CENTER.items()]
    accounts = [{"name": a, "report": a} for a in ACCOUNTS] + [{"name": "Licences", "report": "Software"}]
    paths = []
    for name, rows in (("costs_2026.csv", build_new_names()), ("cost_centers.csv", centers), ("accounts.csv", accounts)):
        path = out / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        paths.append(path)
    return paths


# The year once more for a whole pipeline: the form changes as in monthly_files(), and the names change in July as in
# build_new_names(). Three files are bad on purpose: May is cut off after 25 lines, August writes the new cost center in
# small letters, and November holds October. May and November are sent again.
def pipeline_files() -> dict[str, str]:
    rows = build_new_names()

    def export(month: int, form: int) -> str:
        lines = [r for r in rows if r["month"] == f"{YEAR}-{month:02d}"]
        head = ["month", "cost_center", "account", "amount"] if form < 4 else ["period", "department", "account", "amount"]
        sep = "," if form < 9 else ";"
        text = [sep.join(head)]
        for r in lines:
            shown = str(r["amount"])
            if form >= 7 and r["amount"] >= 1000:
                shown = f"{r['amount']:,}" if sep == ";" else f'"{r["amount"]:,}"'
            text.append(sep.join([r["month"], r["cost_center"], r["account"], shown]))
        if form == 6:
            text.append(f"{YEAR}-06,,Total,{sum(r['amount'] for r in lines)}")
        return "\n".join(text) + "\n"

    files = {f"costs_{YEAR}_{m:02d}.csv": export(m, m) for m in range(1, 13)}
    files[f"costs_{YEAR}_05.csv"] = "\n".join(files[f"costs_{YEAR}_05.csv"].splitlines()[:26]) + "\n"
    files[f"costs_{YEAR}_08.csv"] = files[f"costs_{YEAR}_08.csv"].replace("Stores and Logistics", "stores and logistics")
    files[f"costs_{YEAR}_11.csv"] = export(10, 11)
    files[f"sent_again_{YEAR}_05.csv"] = export(5, 5)
    files[f"sent_again_{YEAR}_11.csv"] = export(11, 11)
    control = ["month,lines,total"]
    for m in range(1, 13):
        amounts = [r["amount"] for r in rows if r["month"] == f"{YEAR}-{m:02d}"]
        control.append(f"{YEAR}-{m:02d},{len(amounts)},{sum(amounts)}")
    files["control_totals.csv"] = "\n".join(control) + "\n"
    return files


def write_pipeline_files(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "pipeline"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in pipeline_files().items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        paths.append(out / name)
    return paths


# Four years of monthly revenue, in INR thousand: a steady rise, a season with a peak in October and November, and
# noise of about 2 percent. January 2026 is the revenue of the January ledger.
SEASON = [0.93, 0.90, 0.97, 0.96, 1.00, 0.95, 0.94, 0.98, 1.02, 1.14, 1.16, 1.05]


def build_history(seed: int = 11) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for t in range(48):
        year, month = 2023 + t // 12, t % 12
        revenue = round((48000 + 440 * t) * SEASON[month] * (1 + rng.gauss(0, 0.02)) / 10) * 10
        rows.append({"month": f"{year}-{month + 1:02d}", "revenue": sum(WEEK_SALES) if (year, month) == (2026, 0) else revenue})
    return rows


# 900 customer invoices of 2025 and 2026. Whether an invoice is paid late depends on the customer's past, the terms and
# the amount, and partly on chance. The column reminders is filled only after an invoice is late, so a forecast that
# uses it looks into the future. It is there on purpose.
def build_customer_invoices(seed: int = 5) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(900):
        month = i * 24 // 900
        terms = rng.choice([15, 30, 30, 45])
        amount = round(math.exp(rng.gauss(4.0, 0.8)))
        past = min(6, max(0, round(rng.gauss(1.4, 1.6))))
        new = 1 if rng.random() < 0.15 else 0
        if new:
            past = 0
        z = -3.35 + 0.72 * past + 0.03 * (terms - 30) + 0.45 * (math.log(max(amount, 1)) - 4.0) + 1.3 * new
        late = 1 if rng.random() < 1 / (1 + math.exp(-z)) else 0
        reminders = rng.choice([1, 1, 2, 3]) if late else (1 if rng.random() < 0.04 else 0)
        rows.append({"invoice": f"C{i + 1:04d}", "month": f"{2025 + month // 12}-{month % 12 + 1:02d}", "amount": amount,
                     "terms": terms, "past_late": past, "new_customer": new, "reminders": reminders, "late": late})
    return rows


def write_forecast_data(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "forecast"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in (("revenue_history.csv", build_history()), ("customer_invoices.csv", build_customer_invoices())):
        path = out / name
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        paths.append(path)
    return paths


# 240 working days of two costs, in INR. Delivery grows with the parcels in a straight line. Energy depends on the
# temperature in the store and bends twice: heating below 16 degrees, cooling above 24, and little in between.
def build_daily_costs(seed: int = 3) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for day in range(240):
        temperature = round(25 - 11 * math.cos(2 * math.pi * day / 240) + rng.gauss(0, 3.5), 1)
        parcels = max(20, round(rng.gauss(150, 45)))
        delivery = 900 + 38 * parcels + rng.gauss(0, 350)
        energy = 2400 + 210 * max(0.0, temperature - 24) + 160 * max(0.0, 16 - temperature) + rng.gauss(0, 220)
        rows.append({"day": day + 1, "temperature": temperature, "parcels": parcels,
                     "delivery_cost": round(delivery), "energy_cost": round(energy)})
    return rows


def write_daily_costs(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "network"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "daily_costs.csv"
    rows = build_daily_costs()
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return [path]


# Short comments for training a small language model. Each cause belongs to one direction: an audit pushes costs above
# budget, a renewed contract pushes them below. The two words stand far apart, so a model needs a long memory for them.
COMMENT_LINES = ("it software", "sales travel", "marketing programs", "sales training", "sales software",
                 "professional fees", "utilities", "rent", "salaries")
COMMENT_TIMES = ("in march", "in summer", "in the last quarter", "in the first half")
COMMENT_CAUSES = {
    "above": ("because of the audit", "because of the campaign", "because the team bought more seats",
              "because of the hot weather"),
    "below": ("because the contract was renewed", "because two workshops were moved",
              "because new people started later", "because two stores opened late"),
}
CAUSE_WORDS = {"audit": "above", "campaign": "above", "seats": "above", "weather": "above",
               "contract": "below", "workshops": "below", "people": "below", "stores": "below"}


def build_comments(count: int, seed: int) -> list[str]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        line, way, time = rng.choice(COMMENT_LINES), rng.choice(("above", "below", "on")), rng.choice(COMMENT_TIMES)
        if way == "on":
            out.append(f"{line} is on plan {time}")
        else:
            out.append(f"{line} is {way} budget {time} {rng.choice(COMMENT_CAUSES[way])}")
    return out


# The same facts as short notes, in another order: line, time, direction, cause.
def build_notes(count: int, seed: int) -> list[str]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        cause = rng.choice(list(CAUSE_WORDS))
        out.append(f"{rng.choice(COMMENT_LINES)} {rng.choice(COMMENT_TIMES)} {CAUSE_WORDS[cause]} cause {cause}")
    return out


def write_language_data(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "language"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, lines in (("comments_train.txt", build_comments(400, 1)), ("comments_new.txt", build_comments(100, 2)),
                        ("notes_train.txt", build_notes(20, 5)), ("notes_new.txt", build_notes(200, 6))):
        path = out / name
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        paths.append(path)
    return paths


# 1,200 expense claims of 2026, in INR. Every category has its own usual size, and all of them have a long tail to the right.
# 18 claims have one zero too many. A second file says which.
CLAIM_CATEGORIES = {"Meals": (900, 0.45), "Taxi": (450, 0.5), "Hotel": (5200, 0.3), "Flights": (9500, 0.45), "Software": (24000, 0.7)}
CLAIM_MISTAKES = 18


def build_claims(seed: int = 8) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for n in range(1200):
        category = rng.choices(list(CLAIM_CATEGORIES), (35, 30, 15, 14, 6))[0]
        usual, moves = CLAIM_CATEGORIES[category]
        rows.append({"claim": f"C{n + 1:04d}", "month": f"{YEAR}-{n // 100 + 1:02d}", "category": category,
                     "amount": round(usual * math.exp(rng.gauss(0, moves))), "mistake": 0})
    for half in (rows[:600], rows[600:]):
        for r in rng.sample([r for r in half if r["category"] != "Software"], CLAIM_MISTAKES // 2):
            r["amount"], r["mistake"] = r["amount"] * 10, 1
    return rows


# January once more, with what the first ledger left out: customers who pay later, goods and a machine that were bought,
# a loan, and depreciation. The opening balance is that of 1 January 2026. In INR thousand.
OPENING_BALANCE = {"Bank": 18000, "Receivables": 5200, "Inventory": 40000, "Equipment": 22000,
                   "Payables": -21000, "Loan": -10000, "Equity": -54200}
MORE_ENTRIES = [
    ("2026-01-30", "Receivables", "Bank", "Sales", 7400, "sales of the last week, the customers pay in February"),
    ("2026-01-12", "Inventory", "Payables", "Operations", 41000, "goods bought from suppliers"),
    ("2026-01-20", "Payables", "Bank", "Operations", 33500, "suppliers paid"),
    ("2026-01-15", "Equipment", "Bank", "Operations", 12000, "a sorting machine"),
    ("2026-01-15", "Bank", "Loan", "Finance", 5000, "a loan for the machine"),
    ("2026-01-31", "Depreciation", "Equipment", "Operations", 450, "one month of wear"),
    ("2026-01-31", "Interest", "Bank", "Finance", 60, "interest on the loans"),
]


def write_claims_and_balance(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    claims = build_claims()
    more = [dict(zip(("entry", "date", "debit", "credit", "cost_center", "amount", "text"), (f"M{n:02d}", d, a, c, cc, v, t)))
            for n, (d, a, c, cc, v, t) in enumerate(MORE_ENTRIES, 1)]
    files = {
        "expenses/claims_2026.csv": [{k: r[k] for k in ("claim", "month", "category", "amount")} for r in claims],
        "expenses/claims_2026_mistakes.csv": [{"claim": r["claim"]} for r in claims if r["mistake"]],
        "balance/opening_balance.csv": [{"account": a, "balance": v} for a, v in OPENING_BALANCE.items()],
        "balance/more_entries_january.csv": more,
    }
    paths = []
    for name, rows in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        paths.append(path)
    return paths


# A group of three companies in January 2026, in INR thousand. Demo Retail is the January ledger with MORE_ENTRIES.
# On 1 January its owners paid in 21,600, and it bought 80 percent of Demo Foods and all of Demo Trucks for exactly
# their equity, so there is no goodwill. Debit is plus and credit is minus. The partner is the other company of the group.
GROUP_OPENING = {
    "Foods": {"Bank": 2500, "Receivables": 3000, "Inventory": 5500, "Equipment": 11000,
              "Payables": -2000, "Loan": -3000, "Equity": -17000},
    "Trucks": {"Bank": 1200, "Receivables": 800, "Equipment": 14000, "Payables": -500, "Loan": -7500, "Equity": -8000},
}
FOODS_SHARE = 0.80      # the part of Demo Foods that Demo Retail owns
FOODS_MARKUP = 0.25     # Demo Foods adds 25 percent to its cost, for every customer
GROUP_ENTRIES = [       # company, debit, credit, partner on the debit side, partner on the credit side, amount
    ("Foods", "Receivables", "Revenue", "", "", 7000),
    ("Foods", "Receivables", "Revenue", "Retail", "Retail", 9000),
    ("Foods", "Cost of Goods Sold", "Inventory", "", "", 12800),
    ("Foods", "Inventory", "Payables", "", "", 13200),
    ("Foods", "Bank", "Receivables", "", "", 6900),
    ("Foods", "Bank", "Receivables", "", "Retail", 4800),
    ("Foods", "Payables", "Bank", "", "", 11800),
    ("Foods", "Transport", "Payables", "Trucks", "Trucks", 900),
    ("Foods", "Salaries", "Bank", "", "", 1400),
    ("Foods", "Depreciation", "Equipment", "", "", 200),
    ("Trucks", "Receivables", "Revenue", "", "", 3373),
    ("Trucks", "Receivables", "Revenue", "Foods", "Foods", 900),
    ("Trucks", "Bank", "Revenue", "", "Retail", 527),       # the warehouse of Operations, the same 527 as in the ledger
    ("Trucks", "Bank", "Receivables", "", "", 2900),
    ("Trucks", "Fuel", "Payables", "", "", 1150),
    ("Trucks", "Salaries", "Bank", "", "", 2600),
    ("Trucks", "Depreciation", "Equipment", "", "", 500),
    ("Trucks", "Payables", "Bank", "", "", 1000),
]
# The part of a balance of Demo Retail that belongs to another company of the group.
RETAIL_WITH_GROUP = [("Inventory", "Foods", 2500), ("Payables", "Foods", -3700),
                     ("Cost of Goods Sold", "Foods", 6000), ("Rent", "Trucks", 527)]
RETAIL_INVESTMENTS = {"Foods": 13600, "Trucks": 8000}
# Goods from Demo Foods to Demo Retail. The last invoice is on the truck: Foods has booked it, Retail has not.
GROUP_INVOICES = [("F-101", 5, 1500), ("F-102", 9, 1900), ("F-103", 14, 1400), ("F-104", 19, 1300),
                  ("F-105", 23, 1250), ("F-106", 27, 1150), ("F-107", 30, 500)]
GROUP_PAID = 3          # the first three are paid
GROUP_LATE = "F-107"


def build_group_balances() -> list[dict]:
    """One row for each company, account and partner: the balance on 31 January, and the P&L of the month."""
    books: dict = {}

    def add(company, account, partner, amount):
        books[company, account, partner] = books.get((company, account, partner), 0) + amount

    for account, balance in OPENING_BALANCE.items():
        add("Retail", account, "", balance)
    for r in build_ledger():
        add("Retail", r["account"], "", r["debit"] - r["credit"])
    for _, debit, credit, _, amount, _ in MORE_ENTRIES:
        add("Retail", debit, "", amount)
        add("Retail", credit, "", -amount)
    for partner, amount in RETAIL_INVESTMENTS.items():
        add("Retail", "Investments", partner, amount)
        add("Retail", "Equity", "", -amount)
    for account, partner, amount in RETAIL_WITH_GROUP:
        add("Retail", account, partner, amount)
        add("Retail", account, "", -amount)
    for company, opening in GROUP_OPENING.items():
        for account, balance in opening.items():
            add(company, account, "", balance)
    for company, debit, credit, debit_partner, credit_partner, amount in GROUP_ENTRIES:
        add(company, debit, debit_partner, amount)
        add(company, credit, credit_partner, -amount)
    return [{"company": c, "account": a, "partner": p, "balance": v} for (c, a, p), v in books.items() if v]


def write_group(out_dir: str | Path) -> list[Path]:
    invoices = [{"invoice": n, "date": f"{YEAR}-01-{day:02d}", "foods": v, "retail": "" if n == GROUP_LATE else v,
                 "paid": "yes" if i < GROUP_PAID else "no"} for i, (n, day, v) in enumerate(GROUP_INVOICES)]
    paths = []
    for name, rows in (("group/balances_january.csv", build_group_balances()), ("group/invoices_foods_retail.csv", invoices)):
        path = Path(out_dir) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        paths.append(path)
    return paths


# 1,500 short notes as people write them. Things have two names, one from the policy and one from everyday life, and both
# names stand in the same company of words. That is all a program needs to find out that they mean the same.
TWO_NAMES = {
    "taxi": ("cab", "driver station rain late luggage meter"), "accommodation": ("hotel", "breakfast reception room pillow lobby checkout"),
    "flights": ("plane", "gate boarding pilot seat luggage delay"), "trains": ("railway", "platform seat station carriage delay window"),
    "receipts": ("bill", "photo paper scan printed lost folder"), "suppliers": ("vendor", "delivery goods pallet offer quality warehouse"),
    "gifts": ("present", "festival sweets box ribbon birthday card"), "software": ("program", "screen licence install update password version"),
    "allowance": ("pocket money", "lunch dinner snack tea day coffee"), "corrections": ("fix", "ledger mistake note wrong booked account"),
}
NOTE_FORMS = ("the {a} was fine but the {b} was not", "we had a {b} and a {c} with the {a}", "there is a {b} for the {a} and it is new",
              "i asked about the {a} and the {b}", "the {b} and the {c} belong to the {a}", "it was a long day and the {a} had no {b}",
              "is the {a} the one with the {b}", "the {a} came with a {b} and a {c}")
# Questions in everyday words, and the rule of the policy that answers each of them.
PLAIN_QUESTIONS = [
    ("Can I take a taxi at 23:00?", "P5"), ("Can I take a cab after the meeting?", "P5"), ("Who pays my cab?", "P5"),
    ("How much may the accommodation cost?", "P3"), ("How expensive can the hotel be?", "P3"), ("Which hotel can I take?", "P3"),
    ("Which class for flights?", "P2"), ("Can I sit in the front of the plane?", "P2"), ("Is the railway better?", "P2"),
    ("When do I need receipts?", "P6"), ("I lost the bill, what now?", "P6"), ("Is a small bill needed?", "P6"),
    ("What do new suppliers send us?", "P10"), ("We found a new vendor", "P10"), ("Which papers from a vendor?", "P10"),
    ("Are gifts allowed?", "P14"), ("Can I send a present to a client?", "P14"), ("A present for Diwali", "P14"),
    ("Who buys software?", "P13"), ("I need a program for drawings", "P13"), ("Where do corrections go?", "P12"),
    ("How do I fix an old booking?", "P12"), ("How high is the allowance?", "P4"), ("Do I get pocket money on the trip?", "P4"),
]


def build_plain_notes(count: int = 1500, seed: int = 4) -> list[str]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        thing = rng.choice(list(TWO_NAMES))
        everyday, company = TWO_NAMES[thing]
        b, c = rng.sample(company.split(), 2)
        out.append(rng.choice(NOTE_FORMS).format(a=rng.choice((thing, everyday)), b=b, c=c))
    return out


def write_meaning_data(out_dir: str | Path) -> list[Path]:
    out = Path(out_dir) / "text"
    out.mkdir(parents=True, exist_ok=True)
    notes, questions = out / "plain_notes.txt", out / "plain_questions.csv"
    notes.write_text("\n".join(build_plain_notes()) + "\n", encoding="utf-8")
    with questions.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["question", "rule"])
        w.writerows(PLAIN_QUESTIONS)
    return [notes, questions]
