"""The invented group: the books of each company balance, and two ways to the group report give the same numbers."""
import contextlib
import io
import os
from pathlib import Path

import pytest

from labrunner import company
from labrunner.labs import load_lab, run_step

ROOT = Path(__file__).resolve().parents[1]
LAB = load_lab(ROOT / "labs", {"file": "three-companies-one-group.json"})
ROWS = company.build_group_balances()


def total(who=None, account=None, partner=None):
    return sum(r["balance"] for r in ROWS if who in (None, r["company"]) and account in (None, r["account"])
               and partner in (None, r["partner"]))


def names_after(step):
    names, here = {}, os.getcwd()
    os.chdir(ROOT / "data")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(LAB["setup"], names)
            exec(LAB["steps"][step - 1]["solution"], names)
    finally:
        os.chdir(here)
    return names


def test_files_are_the_ones_in_the_repo(tmp_path):
    for path in company.write_group(tmp_path):
        assert path.read_text() == (ROOT / "data" / "company" / path.relative_to(tmp_path)).read_text()


def test_every_company_balances_and_retail_is_the_january_of_the_cash_lab():
    for who in ("Retail", "Foods", "Trucks"):
        assert total(who) == 0
    for opening in company.GROUP_OPENING.values():
        assert sum(opening.values()) == 0
    assert total("Retail", "Bank") == 8293
    assert total("Retail", "Equity") == company.OPENING_BALANCE["Equity"] - sum(company.RETAIL_INVESTMENTS.values())
    assert all(total(who, "Bank") > 0 for who in ("Foods", "Trucks"))


def test_the_two_sides_of_each_deal_match_except_the_late_invoice():
    late = sum(v for n, _, v in company.GROUP_INVOICES if n == company.GROUP_LATE)
    sold = sum(v for _, _, v in company.GROUP_INVOICES)
    paid = sum(v for _, _, v in company.GROUP_INVOICES[:company.GROUP_PAID])
    assert -total("Foods", "Revenue", "Retail") == sold
    assert total("Foods", "Receivables", "Retail") == sold - paid
    assert -total("Retail", "Payables", "Foods") == sold - paid - late
    # What Retail booked is sold or still in the warehouse.
    assert total("Retail", "Cost of Goods Sold", "Foods") + total("Retail", "Inventory", "Foods") == sold - late
    assert total("Trucks", "Receivables", "Foods") == -total("Foods", "Payables", "Trucks")
    assert -total("Trucks", "Revenue", "Foods") == total("Foods", "Transport", "Trucks")
    assert -total("Trucks", "Revenue", "Retail") == total("Retail", "Rent", "Trucks")
    # Foods adds the same percent for everybody, and Retail paid exactly the equity of what it bought.
    assert -total("Foods", "Revenue") == total("Foods", "Cost of Goods Sold") * (1 + company.FOODS_MARKUP)
    assert company.RETAIL_INVESTMENTS["Foods"] == -company.FOODS_SHARE * total("Foods", "Equity")
    assert company.RETAIL_INVESTMENTS["Trucks"] == -total("Trucks", "Equity")


def test_the_journal_gives_the_same_group_as_one_company_with_three_warehouses():
    names = names_after(5)
    group, late = names["group"], 500
    back_to_cost = 1 / (1 + company.FOODS_MARKUP)
    # The other way: forget the three companies, take only what was bought from or sold to somebody outside.
    outside = {a: total(None, a, "") for a in {r["account"] for r in ROWS}}
    outside["Cost of Goods Sold"] = (total("Retail", "Cost of Goods Sold", "")
                                     + (total("Retail", "Cost of Goods Sold", "Foods") - total("Foods", "Revenue", "")) * back_to_cost)
    outside["Inventory"] += (total("Retail", "Inventory", "Foods") + late) * back_to_cost
    outside["Equity"] = total("Retail", "Equity")
    for account, value in outside.items():
        assert group[account] == pytest.approx(value), account
    assert group["Investments"] == 0 and group["Outside owners"] == pytest.approx(-3400)
    assert sum(group.values()) == pytest.approx(0)
    assert names["pnl"](group) == {"Revenue": 69773, "Goods": 40400, "Other costs": 26980, "Profit": 2393}


@pytest.mark.parametrize("step, line, other", [
    (2, "group[cost] -= 0", "group[cost] -= amount / 2"),
    (3, 'late = ""', 'late = "F-105"'),
    (4, "inside_profit = stock * markup", "inside_profit = 0"),
    (5, "outside = 0\n", "outside = 0.80 * 17000\n"),
])
def test_other_wrong_answers_do_not_pass(step, line, other):
    s = LAB["steps"][step - 1]
    assert line in s["code"]
    ok, _, message = run_step(LAB, s, s["code"].replace(line, other), None, ROOT / "data")
    assert not ok and message and "Error" not in message


def test_lines_fit_on_a_phone():
    for s in LAB["steps"]:
        for code in filter(None, (s.get("code"), s.get("solution"))):
            _, out, _ = run_step(LAB, s, code, None, ROOT / "data")
            assert max(map(len, out.splitlines())) <= 40
