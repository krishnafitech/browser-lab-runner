"""One invented company whose numbers every lab shares.

Demo Retail Ltd is not a real company. The figures come from this file and a fixed seed,
so every run writes the same CSV. A few effects are planted on purpose. Labs and tests
rely on them, and PLANTED lists them.
"""
from __future__ import annotations

import csv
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
