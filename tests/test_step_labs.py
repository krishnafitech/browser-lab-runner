"""Step labs: the shared data is reproducible, the planted numbers hold, and every check works."""
import copy
import json
from pathlib import Path

import pytest

from labrunner.cli import main
from labrunner.company import ACCOUNTS, COST_CENTERS, annual, build, build_positions, write_csv, write_positions
from labrunner.labs import check_step_lab, data_root, is_step_lab, load_lab, load_manifest, run_step

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs"
DATA = ROOT / "data"
STEP_LABS = [e for e in load_manifest(LABS) if is_step_lab(e)]


def test_company_csv_is_reproducible(tmp_path):
    fresh = write_csv(tmp_path)
    assert fresh.read_text() == (DATA / "company" / "budget_vs_actual.csv").read_text()
    assert len(build()) == 12 * len(COST_CENTERS) * len(ACCOUNTS)


def test_planted_numbers():
    rows = build()
    sales = {l["account"]: l for l in annual(rows, "Sales")}
    assert (sales["Travel"]["budget"], sales["Travel"]["actual"]) == (6240, 6961)
    pct = {a: round((l["actual"] - l["budget"]) / l["budget"] * 100, 1) for a, l in sales.items()}
    assert pct["Travel"] == 11.6 and pct["Software"] == 5.6 and pct["Training"] == -8.1
    assert [a for a in ACCOUNTS if abs(pct[a]) >= 10] == ["Travel"]
    assert [a for a in ACCOUNTS if abs(pct[a]) >= 5] == ["Travel", "Software", "Training"]
    over = {}
    for cc in COST_CENTERS:
        lines = annual(rows, cc)
        b, a = sum(l["budget"] for l in lines), sum(l["actual"] for l in lines)
        over[cc] = (a - b) / b
    assert max(over, key=over.get) == "Marketing"
    assert sum(l["budget"] for l in sales.values()) == 66360 and sum(l["actual"] for l in sales.values()) == 66934


@pytest.mark.parametrize("entry", STEP_LABS, ids=lambda e: e["id"])
def test_step_lab_has_no_problems(entry):
    assert check_step_lab(LABS, entry) == []


@pytest.mark.parametrize("entry", STEP_LABS, ids=lambda e: e["id"])
def test_every_check_fails_on_the_starter_and_passes_on_the_solution(entry):
    lab = load_lab(LABS, entry)
    checked = 0
    for step in lab["steps"]:
        if not step.get("check"):
            continue
        paste = step.get("paste") or {}
        ok, _, msg = run_step(lab, step, step["code"], paste.get("sample"), data_root(LABS))
        assert not ok and msg, step["title"]
        ok, _, msg = run_step(lab, step, step.get("solution") or step["code"], paste.get("solution", paste.get("sample")), data_root(LABS))
        assert ok, f"{step['title']}: {msg}"
        checked += 1
    assert checked >= 2


def test_commentary_check_finds_the_one_wrong_number():
    entry = next(e for e in STEP_LABS if e["id"] == "ai-commentary-check")
    lab = load_lab(LABS, entry)
    step = lab["steps"][1]
    ok, out, _ = run_step(lab, step, step["solution"], None, data_root(LABS))
    assert ok
    lines = out.strip().splitlines()
    assert [l for l in lines if "NOT IN THE TABLE" in l] == ["14.2% NOT IN THE TABLE"]
    assert len(lines) == 14 and "2026" not in out
    # A commentary Claude might return in another form still has to tie.
    last = lab["steps"][2]
    ok, _, msg = run_step(lab, last, last["code"], "Travel is 6,961 against 6,240, 721 over, 11.6 percent. Total is 66,934 vs 66,360.", data_root(LABS))
    assert ok, msg
    ok, _, msg = run_step(lab, last, last["code"], "Travel is 6,961 against 6,240, 721 over, or 12%. Software 2,282, Rent 3,111.", data_root(LABS))
    assert not ok and "12%" in msg


def test_a_check_that_passes_on_the_starter_is_reported(tmp_path):
    labs = tmp_path / "labs"
    labs.mkdir()
    (tmp_path / "data").mkdir()
    lab = copy.deepcopy(load_lab(LABS, STEP_LABS[0]))
    lab["data"] = []
    lab["setup"] = "lines = [{'account': 'A', 'budget': 10, 'actual': 12}]\ntotals = {}"
    lab["steps"] = [{"title": "T", "text": "x", "code": "x = 1", "check": "assert x == 1", "solution": "x = 1"}]
    (labs / "bad.json").write_text(json.dumps(lab))
    problems = check_step_lab(labs, {"id": lab["id"], "file": "bad.json"})
    assert problems == ["step 1: the check already passes on the starter"]


def test_cli_runs_step_labs(capsys):
    assert main(["run", str(LABS), "--id", "variance-basics"]) == 0
    assert "step 4 ok" in capsys.readouterr().out
    assert main(["list", str(LABS)]) == 0
    assert "Budget vs actual: find the lines to check" in capsys.readouterr().out


def test_forecast_lab_numbers():
    rows = [r for r in build() if r["cost_center"] == "Sales" and r["account"] == "Travel"]
    actual = [r["actual"] for r in rows]
    budget = [r["budget"] for r in rows]
    quarter = sum(actual[9:12])
    forecasts = {"run rate": sum(actual[6:9]) / 3 * 3, "year to date": sum(actual[:9]) / 9 * 3, "budget": sum(budget[9:12])}
    pct = {k: round(abs(v - quarter) / quarter * 100, 1) for k, v in forecasts.items()}
    assert quarter == 1564 and pct == {"run rate": 34.6, "year to date": 15.0, "budget": 0.3}
    lab = load_lab(LABS, next(e for e in STEP_LABS if e["id"] == "forecast-last-quarter"))
    assert "34.6 percent" in lab["finish"] and "34.6, 15.0 and 0.3" in lab["steps"][3]["hint"]


def test_every_lab_names_one_of_the_site_topics():
    topics = {"Accounting & Financial Reporting", "FP&A, Budgeting & Forecasting", "Workforce & Cost Planning",
              "Financial Consolidation & Eliminations", "Treasury, Cash Flow & Working Capital", "Corporate Finance & Valuation",
              "Investments & Quantitative Finance", "Tax & Regulatory Reporting", "Audit, Risk & Financial Controls",
              "Finance Systems & Data Engineering", "Finance AI & Research"}
    for entry in STEP_LABS:
        assert load_lab(LABS, entry)["topic"] in topics, entry["id"]


def test_headcount_lab_numbers(tmp_path):
    fresh = write_positions(tmp_path)
    assert fresh.read_text() == (DATA / "company" / "sales_positions_2027.csv").read_text()
    rows = build_positions()

    def cost(slip):
        return sum((r["end_month"] - r["start_month"] - (slip if r["type"] == "hire" else 0) + 1) * r["fte"] * r["monthly_pay"] for r in rows)

    december = [r for r in rows if r["end_month"] == 12]
    opening = sum(r["fte"] for r in rows if r["start_month"] == 1)
    sales_salaries = next(r["budget"] for r in build() if r["cost_center"] == "Sales" and r["account"] == "Salaries")
    assert opening * 105 == sales_salaries
    assert len(december) == 46 and sum(r["fte"] for r in december) == 44
    assert cost(0) == 53445 and cost(2) == 52185 and 46 * 105 * 12 == 57960
    assert round((57960 - 53445) / 53445 * 100, 1) == 8.4


def test_first_lesson_numbers():
    from labrunner.company import BASE

    costs = [sum(BASE[cc]) for cc in COST_CENTERS]
    assert costs == [5530, 4075, 4910, 4400, 2510] and sum(costs) == 21425
    plan, test = 60000 - 36000 - 21425, 60000 - 36000 * 1.05 - 21425
    assert plan == 2575 and round(test) == 775
    assert round(plan / 60000 * 100, 1) == 4.3 and round((plan - test) / plan * 100) == 70


def test_ledger_files_and_lesson_numbers(tmp_path):
    from labrunner.company import build_ledger, build_raw_ledger, write_ledgers

    for path in write_ledgers(tmp_path):
        assert path.read_text() == (DATA / "company" / path.name).read_text()
    clean, raw = build_ledger(), build_raw_ledger()
    assert len(clean) == 96 and len(raw) == 100
    assert sum(r["debit"] for r in clean) == sum(r["credit"] for r in clean)
    january = sum(r["actual"] for r in build() if r["month"] == "2026-01")
    posted = sum(r["debit"] for r in clean if r["account"] in ACCOUNTS)
    assert posted == january
    changed = [i for i, r in enumerate(raw[:96]) if r != clean[i]]
    assert [raw[i]["entry"] for i in changed] == ["J016", "J029"]
    assert [r["entry"] for r in raw[96:]] == ["J003", "J003", "J049", "J049"]


def test_ledger_to_pnl_numbers():
    from labrunner.company import build_ledger

    totals: dict = {}
    for r in build_ledger():
        totals[r["account"]] = totals.get(r["account"], 0) + r["debit"] - r["credit"]
    assert set(totals) == {"Bank", "Revenue", "Cost of Goods Sold", "Inventory", *ACCOUNTS}
    assert sum(totals.values()) == 0 and totals["Travel"] == 965 and totals["Software"] == 1762
    costs = sum(totals[a] for a in ACCOUNTS)
    profit = -totals["Revenue"] - totals["Cost of Goods Sold"] - costs
    assert costs == 21147 and profit == 2253 and profit + totals["Professional Fees"] == 3092
    assert round(839 / 2253 * 100) == 37 and round(profit / 59400 * 100, 1) == 3.8
    plan = 60000 - 36000 - 21425
    assert profit - plan == -322 == (59400 - 60000) + (21425 - costs)
    assert totals["Bank"] + totals["Inventory"] == profit


def test_profit_gap_numbers():
    from labrunner.company import build_ledger

    january = {(r["cost_center"], r["account"]): r for r in build() if r["month"] == "2026-01"}
    ledger: dict = {}
    for r in build_ledger():
        key = (r["cost_center"], r["account"])
        ledger[key] = ledger.get(key, 0) + r["debit"] - r["credit"]
    gap = {k: ledger[k] - r["budget"] for k, r in january.items()}
    pct = {k: v / january[k]["budget"] * 100 for k, v in gap.items()}
    assert len(gap) == 40 and sum(gap.values()) == -278
    assert {k: gap[k] for k in gap if abs(pct[k]) >= 5} == {("Sales", "Software"): 12, ("Sales", "Training"): -8, ("IT", "Software"): -195}
    assert {k for k in gap if abs(pct[k]) >= 1 and abs(gap[k]) >= 20} == {("Marketing", "Salaries"), ("IT", "Salaries"), ("IT", "Software")}
    assert round(195 / 278 * 100) == 70 and 278 - 195 == 83
    assert 60000 - 36000 - 21425 - 600 + 278 == 2253
    year = [r for r in build() if (r["cost_center"], r["account"]) == ("IT", "Software")]
    assert (min(r["actual"] for r in year), max(r["actual"] for r in year)) == (1044, 1079)
    assert sum(r["budget"] for r in year) == 15000 and sum(r["actual"] for r in year) == 12681


def _sql_lab():
    return load_lab(LABS, next(e for e in STEP_LABS if e["id"] == "report-in-sql"))


def _ask(query, check=""):
    return run_step(_sql_lab(), {"lang": "sql", "check": check}, query, None, data_root(LABS))


def test_sql_lab_numbers():
    fixed = _sql_lab()["steps"][4]["solution"]
    ok, out, msg = _ask(fixed.replace(">= 50", ">= 20"), "assert len(result) == 4 and {r[-1] for r in result} == {-195, -26, -22}")
    assert ok, msg
    ok, out, msg = _ask("SELECT SUM(debit) AS total FROM ledger WHERE cost_center = 'IT';", "assert result == [(4175,)]")
    assert ok, msg
    ok, out, msg = _ask(_sql_lab()["steps"][4]["code"], "assert len(result) == 115")
    assert ok and "the first 12 are shown" in out, msg
    joined = "SELECT COUNT(*), SUM(budget.amount) FROM ledger JOIN budget ON budget.account = ledger.account"
    ok, _, msg = _ask(joined, "assert result == [(200, 107125)]")
    assert ok, msg
    ok, _, msg = _ask(joined + " AND budget.cost_center = ledger.cost_center", "assert result == [(40, 21425)]")
    assert ok, msg


def test_sql_error_is_reported():
    ok, _, msg = _ask("SELECT total FROM ledger;")
    assert not ok and "no such column: total" in msg


def test_sql_lab_needs_its_package_and_run_sql(tmp_path):
    labs = tmp_path / "labs"
    labs.mkdir()
    (tmp_path / "data").mkdir()
    lab = copy.deepcopy(_sql_lab())
    del lab["packages"]
    lab["data"] = []
    lab["setup"] = "import sqlite3"
    (labs / "x.json").write_text(json.dumps(lab))
    problems = check_step_lab(labs, {"id": lab["id"], "file": "x.json"})
    assert "setup: add sqlite3 to packages, the browser downloads it apart" in problems
    assert "step 1: a SQL step needs run_sql in the setup code" in problems


def test_report_checks_find_one_mistake_each():
    lab = load_lab(LABS, next(e for e in STEP_LABS if e["id"] == "check-before-you-send"))
    code = """
found = {}
lost = [r for r in ledger if r["entry"] != "J003"]
for name, (rows, accounts) in {"right": (ledger, costs), "list": (ledger, short_list), "crossed": (crossed, costs),
                               "twice": (twice, costs), "lost": (lost, costs), "moved": (moved, costs)}.items():
    found[name] = [c.__name__ for c in (entries_balance, mirror, control_total) if not c(rows, accounts)]
gap = {}
for r in moved:
    gap[r["cost_center"], r["account"]] = gap.get((r["cost_center"], r["account"]), 0) + r["debit"] - r["credit"]
"""
    check = """
assert found == {"right": [], "list": ["mirror"], "crossed": ["entries_balance"], "twice": ["control_total"],
                 "lost": ["control_total"], "moved": []}, found
assert gap["Sales", "Software"] == 1247 and ("IT", "Software") not in gap
assert len(ledger) == 96 and len(lost) == 94 and profit_of(twice, costs) == 2253 + 15100
"""
    ok, _, msg = run_step(lab, {"check": check}, code, None, data_root(LABS))
    assert ok, msg


def test_claims_lab_reads_answers_in_other_forms():
    lab = load_lab(LABS, next(e for e in STEP_LABS if e["id"] == "check-every-claim"))
    step = lab["steps"][4]
    right, wrong = step["paste"]["solution"], step["paste"]["sample"]

    def problems(answer):
        ok, _, msg = run_step(lab, {"paste": {"var": "answer"}, "check": "assert not problems_in(answer), problems_in(answer)"},
                              "", answer, data_root(LABS))
        return [] if ok else eval(msg)

    # The table in the prompt is the table the code prints.
    ok, out, _ = run_step(lab, lab["steps"][0], lab["steps"][0]["code"], None, data_root(LABS))
    assert ok and out.strip() in step["prompt"]

    comment, claims = right.split("CLAIMS\n")
    rows = claims.strip().splitlines()
    forms = {
        "bullets": comment + "**CLAIMS**\n" + "\n".join("- " + r for r in rows),
        "numbered": comment + "Claims:\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(rows, 1)),
        "table": comment + "### CLAIMS\n| line | column | number |\n|---|---|---|\n" + "\n".join(f"| {r} |" for r in rows),
        "long minus": right.replace("-", "\u2212"),
        "small letters": comment + "CLAIMS\n" + claims.lower(),
        "no commas": right.replace(",", ""),
        "code block": comment + "CLAIMS\n```\n" + claims + "\n```",
    }
    for name, answer in forms.items():
        assert problems(answer) == [], name

    assert len(problems(wrong)) == 4
    # Only the claims are corrected, the text is not.
    half = wrong.replace("gap | -278\nRevenue", "gap | -322\nRevenue").replace("gap | 600", "gap | -600")
    assert "claim that is not in the text: 322" in problems(half)
    assert problems(right.replace("ends 600 below", "ends 600 above")) == ["wrong direction: Revenue is 59,400 and ends 600 above plan."]
    assert problems(right.replace("2,253", "2,263", 1)) == ["number without a claim: 2,263", "claim that is not in the text: 2,253"]
    assert problems(right.replace("What is behind the lower cost of IT Software", "The gap is thanks to IT"))[0].startswith("gives a reason")
    assert problems(comment) != [] and problems("") != []


def test_review_lab_scores():
    from labrunner.company import build_ledger, build_raw_ledger, build_review_ledger

    raw, review = build_raw_ledger(), build_review_ledger()
    assert len(review) == 100
    assert {b["entry"] for a, b in zip(raw, review) if a != b} == {"J020", "J030", "J047"}
    lab = load_lab(LABS, next(e for e in STEP_LABS if e["id"] == "measure-the-review"))
    # The prompt holds the whole file, and does not give the number of mistakes away.
    prompt = lab["steps"][4]["prompt"]
    assert prompt.endswith((DATA / "company" / "ledger_january_review.csv").read_text().strip())
    assert "seven" not in prompt.lower() and not any(w in prompt for w in (" 7 ", "J016 |"))
    accounts = sorted({r["account"] for r in build_ledger()})
    code = f"""
known = {accounts!r}
extra = {{r["entry"] for r in rows if r["account"] not in known}}
balance = {{}}
for r in rows:
    if is_number(r["debit"]) and is_number(r["credit"]):
        balance[r["entry"]] = balance.get(r["entry"], 0) + float(r["debit"]) - float(r["credit"])
extra |= {{e for e in balance if balance[e] != 0}}
everything = {{r["entry"] for r in rows}}
"""
    check = """
assert by_rules == {"J003", "J016", "J029", "J049"} and by_rules & flagged == {"J016", "J029"}
assert truth - (by_rules | extra) == {"J047"} and not (by_rules | extra) - truth
assert len(everything) == 49 and round(len(truth) / len(everything) * 100, 1) == 14.3
forms = ["| entry | problem |\\n|---|---|\\n| J016 | empty |\\n| J018, J027 | same |", "- **J016** | empty\\n1. J018 | same\\nj027 | same"]
for text in forms:
    assert set(read_answer(text)) == {"J016", "J018", "J027"}, read_answer(text)
assert read_answer("J016 looks fine to me.") == {}
"""
    ok, _, msg = run_step(lab, {"check": check}, code, None, data_root(LABS))
    assert ok, msg


def _lab(lab_id):
    return load_lab(LABS, next(e for e in STEP_LABS if e["id"] == lab_id))


RULE_WITH_LISTS = """Here is the function:
```python
def unbalanced(rows):
    totals, bad = {}, []
    for row in rows:
        entry = row['entry']
        totals.setdefault(entry, [0.0, 0.0])
        try:
            totals[entry][0] += float(row['debit'])
            totals[entry][1] += float(row['credit'])
        except (ValueError, TypeError):
            bad.append(entry)
    bad += [e for e, (d, c) in totals.items() if abs(d - c) >= 0.005]
    return sorted(set(bad))
```
It returns the entries."""


def test_rule_lab_accepts_good_code_and_stops_faulty_code():
    lab = _lab("test-the-rule")
    step = lab["steps"][4]
    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict(RULE_WITH_LISTS) is True
    assert "0.10 + 0.20" in verdict(good.replace("round(balance[e], 2)", "balance[e]"))
    assert "and text" in verdict(good.replace("bad.add(r[\"entry\"])\n            continue", "continue"))
    assert "and empty" in verdict(good.replace('float(r["debit"])', 'float(r["debit"] or 0)'))
    assert "import" in verdict("import os\n" + good)
    assert "uses open" in verdict(good + "\nopen('x')")
    assert "line 1" in verdict("Sure, here it is: " + good)
    assert "no function" in verdict(good.replace("unbalanced", "check"))
    assert "tests fail" in verdict(good.replace("    balance = {}", "    balance = {}\n    rows.pop()", 1))


def test_every_faulty_rule_is_right_in_january_and_caught_by_a_test():
    lab = _lab("test-the-rule")
    step = lab["steps"][3]
    code = step["solution"] + """
for name in rules:
    assert rules[name](review) == {"J020", "J029"}, name
    assert try_rule(rules[name], correct) == set() or name == "names only"
    assert any(try_rule(rules[name], t[1]) != t[2] for t in tests), name
assert not any(try_rule(skips_text, t[1]) != t[2] for t in cases + [cents_case])
"""
    ok, _, msg = run_step(lab, step, code, None, data_root(LABS))
    assert ok, msg


def test_sql_lab_reads_the_usual_forms_of_an_answer():
    lab = _lab("question-to-sql")
    step = lab["steps"][4]
    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict("```sql\n" + good + "```") is True
    assert verdict("```sqlite\n-- cost by center\n" + good + "```\nDone.") is True
    assert verdict("WITH c AS (SELECT l.cost_center cc, l.debit - l.credit amt FROM ledger l WHERE l.account IN "
                   "(SELECT account FROM accounts WHERE line = 'Operating costs')) SELECT cc, SUM(amt) FROM c GROUP BY cc") is True
    assert "Sales" in verdict("SELECT cost_center, SUM(debit) FROM ledger GROUP BY cost_center")
    assert "5 of 5" in verdict("SELECT cost_center, SUM(debit - credit) FROM ledger GROUP BY cost_center")
    assert "cannot run" in verdict("SELECT cost FROM nothing")
    assert "starts with SELECT" in verdict("DROP TABLE ledger")
    assert "starts with SELECT" in verdict("")


def test_invoice_lab_accepts_a_true_copy_and_names_what_differs(tmp_path):
    from labrunner.company import write_invoices

    path = write_invoices(tmp_path)
    assert path.read_text(encoding="utf-8") == (DATA / "company" / path.name).read_text(encoding="utf-8")
    lab = _lab("invoices-to-table")
    step = lab["steps"][4]
    good = step["paste"]["solution"]
    assert step["prompt"].endswith(path.read_text(encoding="utf-8").strip())

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    table = "| supplier | invoice number | invoice date | net amount | GST | total |\n|---|---|---|---|---|---|\n"
    assert verdict(good) is True
    assert verdict(table + "\n".join(f"| {row} |" for row in good.splitlines())) is True
    assert verdict(good.upper().replace("| 1,20", "| INR 1,20").replace("| 48,500", "| \u20b948,500")) is True
    for old, new, words in [
        ("97,660.00", "96,760.00", "Meridian, total"),       # repaired in silence
        ("19-01-2026", "18-02-2026", "Riverside, date"),     # the date to pay
        ("57,230.00", "47,230.00", "Riverside, total"),      # the balance after the advance
        ("19-01-2026", "2026-01-19", "Riverside, date"),     # rewritten
        ("not stated", "KFS-1", "Kaveri, number"),           # invented
        ("| 778", "| not stated", "Riverside, number"),      # left out
        ("1,20,000.00", "20,000.00", "Northlight, net"),     # a part of the amount
    ]:
        assert old in good
        assert words in verdict(good.replace(old, new)), (old, new)
    assert "Not read: Meridian" in verdict("\n".join(good.splitlines()[:3]))
    assert "Not read" in verdict("")


def test_monthly_run_ends_at_the_correct_ledger_and_stops_before():
    lab = _lab("one-monthly-run")
    seven = _lab("check-every-claim")
    code = """
clean = correct(raw, confirmed + [swap])
strip = lambda rows: sorted((r["entry"], r["date"], r["account"], r["cost_center"], r["debit"], r["credit"]) for r in rows)
assert strip(clean) == strip(read("ledger_january.csv"))
assert len(raw) == 100 and len(rules(raw)) == 6 and "J047" not in rules(raw)
assert rules(read("ledger_january.csv")) == {}
assert (profit(clean), profit(correct(raw, confirmed))) == (2253, 2353)
assert far_from_budget(correct(raw, confirmed)) == [("IT", "Software"), ("Finance", "Training")]
assert all(ok for _, ok in gates(confirmed + [swap]))
for i in range(6):
    some = confirmed[:i] + confirmed[i + 1:] + [swap]
    assert not all(ok for _, ok in gates(some)), confirmed[i]
"""
    ok, _, msg = run_step(lab, {}, code, None, data_root(LABS))
    assert ok, msg
    # The report is the table of lab 7.
    ok, out, _ = run_step(seven, {}, "print(table)", None, data_root(LABS))
    ok2, out2, _ = run_step(lab, {}, "print(table)", None, data_root(LABS))
    assert ok and ok2 and out == out2
    step = lab["steps"][4]
    ok, out, _ = run_step(seven, seven["steps"][0], seven["steps"][0]["code"], None, data_root(LABS))
    assert ok and out.strip() in step["prompt"]

    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict(good.replace("7 entries", "Seven entries").replace("Before this report, ", "")) is True
    assert verdict(good + "\nEntries corrected | actual | 7") is True
    assert "1 left" in verdict(good.replace("600 below", "600 above"))
    assert "not mentioned" in verdict(good.replace("7 entries", "Some entries"))


def test_twelve_files_give_the_actuals_of_the_year(tmp_path):
    from labrunner.company import write_monthly_files

    fresh = write_monthly_files(tmp_path)
    assert len(fresh) == 14
    for path in fresh:
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "monthly" / path.name).read_text(encoding="utf-8")
    lab = _lab("twelve-files-one-table")
    assert {f"company/monthly/{p.name}" for p in fresh} == set(lab["data"])
    code = """
good = [p for p in files if "11" not in p[-6:]] + [folder + "sent_again_2026_11.csv"]
table = {(r["month"], r["cost_center"], r["account"]): r["amount"] for r in load(good)}
source = {(r["month"], r["cost_center"], r["account"]): int(r["actual"]) for r in read_file("company/budget_vs_actual.csv")}
assert table == source and len(load(good)) == 480
assert all(lines_and_total(load(good), m) == control[m] for m in control)
assert len(files) == 12 and len(load(files)) == 480
# Without the right file the year is off by 14 only.
assert sum(r["amount"] for r in load(good)) - sum(r["amount"] for r in load(files)) == 14
"""
    ok, _, msg = run_step(lab, {}, code, None, data_root(LABS))
    assert ok, msg


def test_a_second_run_changes_nothing(tmp_path):
    from labrunner.company import write_later_files

    fresh = write_later_files(tmp_path)
    assert {p.name for p in fresh} == {"corrected_2026_10.csv", "broken_2026_12.csv"}
    for path in fresh:
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "later" / path.name).read_text(encoding="utf-8")
    lab = _lab("run-it-again")
    code = """
old, new = rows_of(paths["2026-10"]), rows_of(october_corrected)
assert len(old) == 40 and len(new) == 39 and len(set(old) - set(new)) == 2
assert sum(to_number(r[3]) for r in old) == sum(to_number(r[3]) for r in new)
assert [r[3] for r in rows_of(december_broken)].index("n/a") == 19
assert fingerprint(paths["2026-10"]) != fingerprint(october_corrected)
"""
    ok, _, msg = run_step(lab, {}, code, None, data_root(LABS))
    assert ok, msg
    # The numbers that the page shows for the three ways.
    step = lab["steps"][2]
    ok, _, msg = run_step(lab, step, step["solution"] + """
assert [load(h) for h in ("keep the old line", "replace the line", "replace the month")] == [(40, 21479), (40, 21489), (39, 21479)]
""", None, data_root(LABS))
    assert ok, msg
    # After the load the table equals the files, line by line.
    step = lab["steps"][4]
    ok, _, msg = run_step(lab, step, step["solution"] + """
table = set(db.execute("SELECT month, cost_center, account, amount FROM costs"))
assert table == {(m, c, a, to_number(n)) for path in evening.values() for m, c, a, n in rows_of(path)}
assert run(evening) == []
""", None, data_root(LABS))
    assert ok, msg


def test_mapping_brings_the_year_back_to_the_old_names(tmp_path):
    from labrunner.company import write_new_names

    fresh = write_new_names(tmp_path)
    for path in fresh:
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "mapping" / path.name).read_text(encoding="utf-8")
    lab = _lab("when-names-change")
    step = lab["steps"][2]
    code = step["solution"] + """
def total(accounts):
    return db.execute("SELECT SUM(amount) FROM costs JOIN center_map ON center_map.name = costs.cost_center "
                      f"JOIN {accounts} m ON m.name = costs.account").fetchone()[0]

mapped = {(m, c, a): n for m, c, a, n in db.execute(
    "SELECT month, center_map.report, account_map.report, SUM(amount) FROM costs "
    "JOIN center_map ON center_map.name = costs.cost_center JOIN account_map ON account_map.name = costs.account "
    "GROUP BY 1, 2, 3")}
with open("company/budget_vs_actual.csv", newline="") as f:
    source = {(r["month"], r["cost_center"], r["account"]): int(r["actual"]) for r in csv.DictReader(f)}
assert mapped == source
assert total("account_map") == 256158
assert total("account_map_new") - 256158 == 12368        # Travel counts twice, as the step says
assert db.execute("SELECT MIN(p), MAX(p) FROM (SELECT SUM(percent) p FROM split GROUP BY old)").fetchone() == (100, 100)
"""
    ok, _, msg = run_step(lab, step, code, None, data_root(LABS))
    assert ok, msg


def test_pipeline_holds_the_bad_files_and_ends_at_the_actuals(tmp_path):
    from labrunner.company import write_pipeline_files

    fresh = write_pipeline_files(tmp_path)
    for path in fresh:
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "pipeline" / path.name).read_text(encoding="utf-8")
    lab = _lab("files-to-report-table")
    # Each bad file is found by one check only, or by the month check first.
    ok, _, msg = run_step(lab, {}, """
rows = {m: read_rows(first_day[m]) for m in months}
assert [m for m in months if right_month(m, rows[m])] == ["2026-11"]
assert [m for m in months if is_complete(m, rows[m])] == ["2026-05", "2026-11"]
assert [m for m in months if known_names(m, rows[m])] == ["2026-08"]
assert all(not first_problem(m, read_rows(second_day[m])) for m in months if m != "2026-08")
""", None, data_root(LABS))
    assert ok, msg
    step = lab["steps"][3]
    ok, _, msg = run_step(lab, step, step["solution"] + """
table = {(m, c, a): n for m, c, a, n in db.execute("SELECT month, cost_center, account, SUM(amount) FROM costs GROUP BY 1, 2, 3")}
assert table == {(r["month"], r["cost_center"], r["account"]): int(r["actual"]) for r in table_of("company/budget_vs_actual.csv")}
""", None, data_root(LABS))
    assert ok, msg


def _runs(lab_id, step, code):
    """Run extra asserts after the solution of a step (step 0: after the setup only)."""
    lab = _lab(lab_id)
    first = lab["steps"][step - 1].get("solution") or lab["steps"][step - 1]["code"] if step else ""
    ok, _, msg = run_step(lab, {}, first + "\n" + code, None, data_root(LABS))
    assert ok, msg


def test_forecast_data_is_reproducible(tmp_path):
    from labrunner.company import write_forecast_data

    for path in write_forecast_data(tmp_path):
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "forecast" / path.name).read_text(encoding="utf-8")


def test_forecast_labs_report_what_the_data_shows():
    _runs("beat-the-simple-forecast", 4, """
assert [round(error(forecasts[n]), 1) for n in forecasts] == [8.0, 8.7, 7.3, 1.8]
assert history[36]["month"] == "2026-01" and revenue[36] == 59400
""")
    _runs("trend-and-season", 4, """
assert round(sum(model_errors) / 22, 2) == 1.66 and round(sum(simple_errors) / 22, 2) == 2.00
assert model_errors[12] > simple_errors[12]      # January to March 2026 alone says the opposite
""")


def test_invoice_model_uses_no_column_from_the_future():
    _runs("who-pays-late", 4, """
assert cost(calls, final) == 112 and cost(lambda r: True, final) == 225 and cost(lambda r: False, final) == 184
leaky = learn(["amount", "terms", "past_late", "new_customer", "reminders"], past)
assert cost(lambda r: leaky(r) > 0.5, final) == 25
""")
    _runs("know-the-past-by-heart", 4, """
assert min(cost(calls_with(n), final) for n in sizes) == 111 and report["model of lab 19"] == 110
assert not {r["invoice"] for r in past} & {r["invoice"] for r in final}
""")


def test_network_labs_report_what_the_data_shows(tmp_path):
    from labrunner.company import write_daily_costs

    path = write_daily_costs(tmp_path)[0]
    assert path.read_text(encoding="utf-8") == (DATA / "company" / "network" / path.name).read_text(encoding="utf-8")
    _runs("one-neuron", 4, "assert (round(price, 2), round(fixed)) == (38.04, 884)")
    _runs("a-line-that-bends", 2, """
assert abs(miss(energy_model(4, bend="none"), check_days) - miss(straight_line, check_days)) < 2
assert round(miss(model, check_days)) == 202 and round(model(48)) == 5996
assert round(miss(lambda t: 2400 + 210 * max(0, t - 24) + 160 * max(0, 16 - t), check_days)) == 179
""")
    _runs("network-against-the-simple-model", 3, """
assert round(sum(single) / 5, 2) == 2.09 and round(error(trend_and_season()), 2) == 1.41
assert round(error(last_year_times_growth()), 1) == 1.8
""")


def test_generative_labs_report_what_the_code_shows():
    _runs("a-tiny-language-model", 4, "assert (len(claims), len(wrong)) == (113, 55)")
    _runs("find-the-rule-first", 3, "assert right == 9 and sum(rank(q)[0][0] == n for q, n in tests.items()) == 8")
    _runs("find-the-rule-first", 0, "assert sum(max(bags, key=lambda n: len(set(words_of(q)) & bags[n])) == r for q, r in tests.items()) == 6")
    _runs("measure-the-prompt", 3, "assert (a, b) == (1, 4) and all(not failed(n, template(n)) for n in table if gap(n))")


def test_policy_answer_is_checked_against_its_source():
    lab = _lab("find-the-rule-first")
    step = lab["steps"][4]
    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict("| number | answer | rules |\n|---|---|---|\n" + "\n".join(f"| {r} |" for r in good.splitlines())) is True
    assert "9,500" in verdict(good.replace("9,000", "9,000 or 9,500"))
    assert "P3 and P6" in verdict(good.replace("P3, P6", "P3"))
    assert "question 2" in verdict(good.replace("2 | not in the rules | none", "2 | Yes, on Fridays. | P14"))
    assert "two lines" in verdict("Up to INR 9,000.")


def test_prompt_table_and_comment_checks():
    lab = _lab("measure-the-prompt")
    step = lab["steps"][4]
    good = step["paste"]["solution"]
    _runs("measure-the-prompt", 0, f"""
prompt = {step["prompt"]!r}
assert all(f"{{n:<30}}" in prompt and f"{{gap(n):>8,}}" in prompt for n in lines)
""")

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict(good.replace("2,319 below", "2,319 above")) is True              # one plain sentence steps in
    assert "3 of 5" in verdict(good.replace("2,319 below", "2,319 above").replace("721", "712"))
    assert "4 of 5 lines" in verdict("\n".join(good.splitlines()[:4]))


def test_agent_loop_accepts_a_real_conversation():
    lab = _lab("an-agent-is-a-loop")
    step = lab["steps"][4]
    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict("`by_center`\nby_account|Marketing\n" + good.split("\n", 1)[1]) is True      # a detour is fine
    assert "3,000" in verdict(good.replace("2,319", "3,000"))
    assert "did not work" in verdict(good.replace("by_center", "post_entry | IT | Software | 1"))
    assert "fewer than three" in verdict("by_center\nDONE | Software of IT, 2,309.")
    assert "Not done yet" in verdict("by_center\nby_account | IT")


def test_agent_report_has_evidence_for_every_sentence():
    lab = _lab("agent-that-investigates")
    _runs("agent-that-investigates", 0, """
assert {name(f) for f in evidence.values()} == key and evidence["E4"]["gap"] == 155
assert [len({name(f) for f in investigate(p)} & key) for p in (1, 3, 5, 10)] == [5, 7, 6, 5]
""")
    step = lab["steps"][4]
    good = step["paste"]["solution"]

    def verdict(text):
        ok, _, msg = run_step(lab, step, step["code"], text, data_root(LABS))
        return ok or msg

    assert verdict(good) is True
    assert verdict("\n".join(f"{i}. **{t}**" for i, t in enumerate(good.splitlines(), 1))) is True
    assert "185" in verdict(good.replace("155", "185"))
    assert "direction of E3" in verdict(good.replace("730 above", "730 below"))
    assert "reason" in verdict(good.replace("in March.", "in March because of the audit."))
    assert "E7" in verdict("\n".join(good.splitlines()[:6]))
    assert "unknown evidence" in verdict(good + "\nRent is on plan. [E9]")


def test_regression_from_scratch_agrees_with_random_systems():
    _runs("regression-without-a-library", 0, """
import random
dice = random.Random(3)
for _ in range(100):
    n = dice.randint(1, 8)
    a = [[dice.gauss(0, 1) for _ in range(n)] for _ in range(n)]
    want = [dice.gauss(0, 1) for _ in range(n)]
    got = solve(a, [times(want, row) for row in a])
    assert max(abs(g - w) for g, w in zip(got, want)) < 1e-5
assert solve([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0]) is None
""")


def test_tree_costs_on_the_pages_hold():
    _runs("grow-a-decision-tree", 0, """
got = {n: (leaves(t), cost(lambda r: ask(t, r) > LIMIT, past), cost(lambda r: ask(t, r) > LIMIT, check_set))
       for n in (1, 10, 40) for t in [grow(past, 8, n)]}
assert got == {1: (52, 180, 210), 10: (25, 219, 148), 40: (8, 308, 168)}, got
""")
    _runs("many-small-trees", 5, """
assert (min(forests), max(forests)) == (99, 126)
assert cost(lambda r: chance_after(many, r) > LIMIT, final) == cost(lambda r: chance(r) > 0.12, final) == 112
""")


def test_language_data_is_reproducible(tmp_path):
    from labrunner.company import CAUSE_WORDS, build_comments, write_language_data

    for path in write_language_data(tmp_path):
        assert path.read_text(encoding="utf-8") == (DATA / "company" / "language" / path.name).read_text(encoding="utf-8")
    for line in build_comments(300, 9):
        causes = [CAUSE_WORDS[w] for w in line.split() if w in CAUSE_WORDS]
        assert causes == ([] if "on plan" in line else [line.split(" is ")[1].split()[0]])


def test_engine_agrees_with_the_table_version():
    _runs("backpropagation-by-hand", 0, """
dice = random.Random(8)
for _ in range(20):
    start = [dice.gauss(0, 1) for _ in range(13)]
    x = dice.gauss(0, 1)
    w = [Number(v) for v in start]
    network(w, x).back()
    for j in range(4):
        t = math.tanh(start[2 * j] * x + start[2 * j + 1])
        assert abs(w[8 + j].slope - t) < 1e-12
        assert abs(w[2 * j].slope - start[8 + j] * (1 - t * t) * x) < 1e-12
    assert w[12].slope == 1
""")
    _runs("layers-and-depth", 0, """
for hidden in ([], [5], [6, 7, 8]):
    net = new_network(hidden, 1)
    for (w, b), (gw, gb) in zip(net, backward(net, forward(net, X), late)):
        for table_, g in ((w, gw), (b, gb)):
            at = tuple(0 for _ in table_.shape)
            old = table_[at]
            table_[at] = old + 1e-5; more = loss(net, X, late)
            table_[at] = old - 1e-5; less = loss(net, X, late)
            table_[at] = old
            assert abs((more - less) / 2e-5 - g[at]) < 1e-8
""")


def test_small_gpt_is_causal_and_its_slopes_are_right():
    _runs("assemble-a-small-gpt", 0, """
dice = np.random.default_rng(4)
m = {n: dice.normal(0, 0.3, w.shape) for n, w in new_model().items()}
x, y = batch(train_text[:6])
other = x.copy()
other[:, 7:] = 3
assert np.abs(forward(m, x)[0][:, :7] - forward(m, other)[0][:, :7]).max() < 1e-12
assert np.abs(forward(m, x)[0][:, 7:] - forward(m, other)[0][:, 7:]).max() > 1e-3
_, g = slopes(m, x, y)
for name, w in m.items():
    for _ in range(3):
        at = tuple(dice.integers(0, s) for s in w.shape)
        old = w[at]
        w[at] = old + 1e-5; more = loss(m, x, y)
        w[at] = old - 1e-5; less = loss(m, x, y)
        w[at] = old
        assert abs((more - less) / 2e-5 - g[name][at]) < 1e-7, name
""")


def test_trained_model_learns_the_rule_and_stays_above_the_floor():
    _runs("train-the-small-model", 1, """
nx, ny = batch(new_text)
m = train(new_model(), *batch(train_text), 400)
assert floor(new_text) < loss(m, nx, ny) < 0.55
dice = np.random.default_rng(2)
assert share_that_fits([write(m, dice) for _ in range(200)]) > 0.85
assert share_that_fits([write_by_counting(count_model(2), 2, dice) for _ in range(200)]) < 0.55
""")


def test_ranges_on_the_page_hold():
    _runs("is-it-really-better", 0, """
got = {name: interval([x - y for x, y in zip(costs[name], costs["regression"])]) for name in costs}
assert got["nobody"] == (16, 133) and got["rule by hand"] == (-11, 43) and got["tree"] == (-21, 46), got
""")
    _runs("many-tries-one-winner", 2, "assert honest < 0 < 0.2 < saved(guess(winner), check_set)")


def test_combination_formulas():
    _runs("reproduce-a-paper", 0, """
def known(t, f):
    keep, revenue[t:] = revenue[t:], [1e9] * (48 - t)
    try:
        return f(t)
    finally:
        revenue[t:] = keep
for f in (last_year, regression, smoothing):
    for t in (24, 30, 47):
        assert known(t, f) == f(t), "a forecast knows its own month"
""")
    _runs("a-finding-of-my-own", 0, """
a, b = draw(1, 1.5, 0.5, 400_000, 1)
for k in (0.2, 0.5, 0.9):
    assert abs(((k * a + (1 - k) * b) ** 2).mean() / next_error(k, 1.5, 0.5) - 1) < 0.02
a, b = draw(1, 1.5, 0.5, 400_000, 1, wild=True)
assert abs((a * a).mean() - 1) < 0.1 and 5 < months_needed(1.25, 0.5, False) < 8
""")
