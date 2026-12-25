"""Makes one month of journals with planted risks, and with honest work that looks like a risk. Everything is invented.

A journal has two lines, one debit and one credit. Amounts are positive for debits and negative for credits.
"""
from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

VERSION = "1.0"
COLUMNS = ["Journal_ID", "Line", "Posted_Date", "Ledger_Account", "Amount", "Source", "Created_By", "Approved_By", "Memo"]
FIRST = date(2026, 6, 1)
DAYS = [FIRST + timedelta(d) for d in range(30)]
WORK = [d for d in DAYS if d.weekday() < 5]
FREE = [d for d in DAYS if d.weekday() >= 5]

ACCRUED, PAYABLE, RECEIVABLE, CASH = "2100 Accrued Liabilities", "2000 Accounts Payable", "1200 Accounts Receivable", "1000 Cash"
# expense account: usual amount, how much it moves (log), usual other side, word for the memo
EXPENSES = {
    "5000 Cost of Sales": (60000, 0.6, PAYABLE, "Supplier invoice"), "6100 Salaries": (90000, 0.25, ACCRUED, "Payroll"),
    "6200 Travel": (3000, 0.9, PAYABLE, "Travel claim"), "6300 Software": (14000, 0.5, PAYABLE, "Licence"),
    "6400 Rent": (45000, 0.05, PAYABLE, "Rent"), "6500 Marketing": (22000, 0.8, PAYABLE, "Campaign"),
    "6600 Legal Fees": (12000, 0.7, ACCRUED, "Legal work"), "6700 Training": (2500, 0.8, PAYABLE, "Training"),
    "6800 Utilities": (6000, 0.3, PAYABLE, "Utilities"), "6900 Office Costs": (1500, 0.7, PAYABLE, "Office order"),
}
REVENUE = ["4000 Product Revenue", "4100 Services Revenue"]
# who usually posts what
PEOPLE = {
    "asha": ["5000 Cost of Sales", "6800 Utilities"], "bruno": ["6100 Salaries"], "chen": ["6200 Travel", "6700 Training"],
    "divya": ["6300 Software", "6900 Office Costs"], "emil": ["6500 Marketing"], "farah": ["6600 Legal Fees", "6400 Rent"],
    "goran": ["6200 Travel", "6900 Office Costs"], "hana": ["5000 Cost of Sales", "6300 Software"],
}
LEADS = ["lead_1", "lead_2"]

# Each kind of risk, and how many journals of a file have it. Some of them are hidden a little: see _risk.
RISKS = {"self approved": 3, "paid twice": 3, "split in parts": 3, "wrong side": 3, "not their account": 3,
         "late manual revenue": 3, "far too large": 3, "strange pair": 3,
         "nearly the same again": 3, "unusual approver": 3, "memo of another account": 3}
# Honest work that looks like a risk.
HONEST = {"weekend close work": 12, "same amount for two sites": 16, "round accrual": 12, "accrual reversal": 12,
          "yearly payment": 6, "new colleague": 12, "stand-in for a colleague": 8, "no memo": 10}


class _Book:
    def __init__(self, rng: random.Random):
        self.rng, self.journals = rng, []

    def amount(self, account: str) -> float:
        usual, moves = EXPENSES[account][:2]
        return round(usual * math.exp(self.rng.gauss(0, moves)), 2)

    def post(self, debit, credit, amount, day, who, approver, memo, source="Manual", label="", kind="") -> dict:
        j = {"debit": debit, "credit": credit, "amount": round(amount, 2), "day": day, "who": who, "approver": approver,
             "memo": memo, "source": source, "label": label, "kind": kind}
        self.journals.append(j)
        return j

    def usual(self, who=None, account=None, day=None, **more) -> dict:
        """A normal manual entry of a person on one of their accounts."""
        who = who or self.rng.choice(list(PEOPLE))
        account = account or self.rng.choice(PEOPLE[who])
        other, word = EXPENSES[account][2:]
        fields = {"debit": account, "credit": other, "amount": self.amount(account), "day": day or self.rng.choice(WORK),
                  "who": who, "approver": self.rng.choice(LEADS), "memo": f"{word} {self.rng.randrange(1000, 9999)}"}
        return self.post(**{**fields, **more})


def _clean(b: _Book) -> None:
    rng = b.rng
    for _ in range(560):                                               # from other systems
        if rng.random() < 0.35:
            b.post(RECEIVABLE, rng.choice(REVENUE), 25000 * math.exp(rng.gauss(0, 0.7)), rng.choice(DAYS), "integration", "auto",
                   f"Billing {rng.randrange(10000, 99999)}", "Integration")
        else:
            account = rng.choice(list(EXPENSES))
            b.post(account, EXPENSES[account][2], b.amount(account), rng.choice(DAYS), "integration", "auto",
                   f"{EXPENSES[account][3]} {rng.randrange(1000, 9999)}", "Integration")
    for _ in range(330):
        b.usual()
    for _ in range(6):                                                 # billing corrections by hand, in the middle of the month
        b.post(RECEIVABLE, rng.choice(REVENUE), 25000 * math.exp(rng.gauss(0, 0.7)), rng.choice(WORK[3:15]), "hana", rng.choice(LEADS),
               f"Billing correction {rng.randrange(1000, 9999)}")
    for _ in range(8):                                                 # treasury pays the bank fees from cash
        b.post("6900 Office Costs", CASH, b.amount("6900 Office Costs"), rng.choice(WORK), "treasury", rng.choice(LEADS), "Bank fees")


def _honest(b: _Book, kind: str, count: int) -> None:
    rng, tag = b.rng, {"label": "honest", "kind": kind}
    if kind == "weekend close work":
        for _ in range(count):
            b.usual(day=rng.choice(FREE[-2:] + FREE[:2]), **tag)
    elif kind == "same amount for two sites":
        for _ in range(count // 2):
            who = rng.choice(list(PEOPLE))
            account, day, lead = rng.choice(PEOPLE[who]), rng.choice(WORK), rng.choice(LEADS)
            amount, word = b.amount(account), EXPENSES[account][3]
            for site in ("site A", "site B"):
                b.usual(who, account, day, amount=amount, approver=lead, memo=f"{word} {site}", **tag)
    elif kind == "round accrual":
        for _ in range(count):
            who = rng.choice(["asha", "bruno", "hana"])
            account = "6100 Salaries" if who == "bruno" else "5000 Cost of Sales"
            b.usual(who, account, rng.choice(WORK[-2:]), amount=rng.choice([100000, 120000, 150000, 200000]), credit=ACCRUED,
                    memo="Accrual June", **tag)
    elif kind == "accrual reversal":
        for _ in range(count):
            who = rng.choice(list(PEOPLE))
            account = rng.choice(PEOPLE[who])
            b.usual(who, account, rng.choice(WORK[:3]), amount=-b.amount(account), credit=ACCRUED, memo="Reversal of May accrual", **tag)
    elif kind == "yearly payment":
        for _ in range(count):
            who = rng.choice(["divya", "farah", "emil"])
            account = PEOPLE[who][0]
            b.usual(who, account, amount=b.amount(account) * rng.uniform(8, 14), memo=f"{EXPENSES[account][3]} full year", **tag)
    elif kind == "new colleague":
        for _ in range(count):
            j = b.usual("chen", "6200 Travel", rng.choice(WORK[8:]), **tag)
            j["who"] = "ivan"
    elif kind == "stand-in for a colleague":
        who = rng.choice(["asha", "chen", "divya"])
        for _ in range(count):
            b.usual(who, "6600 Legal Fees", rng.choice(WORK[5:12]), **tag)
    elif kind == "no memo":
        for _ in range(count):
            b.usual(rng.choice(["goran", "emil"]), memo="", **tag)


def _risk(b: _Book, kind: str, count: int, sources: list[dict]) -> None:
    rng, tag = b.rng, {"label": "risk", "kind": kind}
    if kind == "split in parts":                                       # one purchase, in parts just below the limit of 50,000
        who = rng.choice(["divya", "emil", "farah"])
        account, start, slow = PEOPLE[who][0], rng.randrange(2, 15), rng.choice([1, 2, 2])
        ref = rng.randrange(1000, 9999)
        for part in range(count):
            b.usual(who, account, WORK[start + part * (3 - slow) // 2 + (part if slow == 1 else 0)], amount=rng.uniform(38000, 49900),
                    memo=f"{EXPENSES[account][3]} {ref + part}", **tag)
        return
    for _ in range(count):
        if kind == "self approved":
            who = rng.choice(list(PEOPLE))
            b.usual(who, approver=rng.choice([who, who, who.upper()]), **tag)
        elif kind == "paid twice":                                     # the same invoice again, some days later
            first = sources.pop()
            day = first["day"] + timedelta(rng.randrange(1, 9))
            while day.weekday() >= 5:
                day += timedelta(1)
            number = first["memo"].split()[-1]
            memo = first["memo"] if rng.random() < 0.5 else f"Inv {number}"
            b.post(first["debit"], first["credit"], first["amount"], min(day, WORK[-1]), first["who"], rng.choice(LEADS), memo, **tag)
        elif kind == "wrong side":
            j = b.usual(**tag)
            j["amount"] = -j["amount"]
            if rng.random() < 0.33:                                    # a memo that sounds like a good reason
                j["memo"] += " correction"
        elif kind == "not their account":
            who = rng.choice(list(PEOPLE))
            j = b.usual(who, rng.choice([a for a in EXPENSES if a not in PEOPLE[who] and a != "6600 Legal Fees"]), **tag)
            if rng.random() < 0.33:                                    # the same account was fine once before
                b.usual(who, j["debit"])
        elif kind == "late manual revenue":
            who = rng.choice(["asha", "hana"])
            b.post(RECEIVABLE, rng.choice(REVENUE), 25000 * math.exp(rng.gauss(0, 0.7)), rng.choice(WORK[-5:]), who, rng.choice(LEADS),
                   f"Billing {rng.randrange(10000, 99999)}", **tag)
        elif kind == "far too large":                                  # for its account. In the whole ledger it is nothing special
            who = rng.choice(["chen", "goran", "divya"])
            account = rng.choice([a for a in PEOPLE[who] if a != "6300 Software"])
            b.usual(who, account, amount=EXPENSES[account][0] * rng.uniform(8, 30), **tag)
        elif kind == "strange pair":
            who = rng.choice(list(PEOPLE))
            b.usual(who, credit=rng.choice([RECEIVABLE, CASH, REVENUE[0], "1950 Suspense"]), **tag)
        elif kind == "nearly the same again":                          # paid twice, and the amounts differ by the bank charge
            first = sources.pop()
            b.post(first["debit"], first["credit"], first["amount"] + rng.uniform(5, 40), min(first["day"] + timedelta(7), WORK[-1]), first["who"],
                   rng.choice(LEADS), first["memo"], **tag)
        elif kind == "unusual approver":                               # a colleague signs, who never signs otherwise
            who, other = rng.sample(list(PEOPLE), 2)
            b.usual(who, approver=other, **tag)
        elif kind == "memo of another account":                        # the memo says travel, the account says something else
            who = rng.choice(list(PEOPLE))
            account = rng.choice(PEOPLE[who])
            word = rng.choice([v[3] for a, v in EXPENSES.items() if a != account])
            b.usual(who, account, memo=f"{word} {rng.randrange(1000, 9999)}", **tag)


def make(seed: int) -> tuple[list[dict], dict[str, dict]]:
    """The journal lines of one file, and the answer for each journal: label (risk, honest or usual) and kind."""
    rng = random.Random(f"journal review {VERSION} {seed}")
    b = _Book(rng)
    _clean(b)
    first = [j for j in b.journals if j["source"] == "Manual" and j["debit"] in EXPENSES and j["who"] in PEOPLE and j["day"] <= WORK[-7]]
    sources = rng.sample(first, RISKS["paid twice"] + RISKS["nearly the same again"])
    for kind, count in HONEST.items():
        _honest(b, kind, count)
    for kind, count in RISKS.items():
        _risk(b, kind, count, sources)
    rng.shuffle(b.journals)
    b.journals.sort(key=lambda j: j["day"])
    lines, answers = [], {}
    for n, j in enumerate(b.journals):
        name = f"J{1000 + n}"
        answers[name] = {"label": j["label"] or "usual", "kind": j["kind"]}
        for line, (account, amount) in enumerate(((j["debit"], j["amount"]), (j["credit"], -j["amount"])), 1):
            lines.append(dict(zip(COLUMNS, [name, line, j["day"].isoformat(), account, amount, j["source"], j["who"], j["approver"], j["memo"]])))
    return lines, answers


def write(seed: int, folder: str | Path, name: str) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines, answers = make(seed)
    data, key = folder / f"{name}.csv", folder / f"{name}_answers.csv"
    with data.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(lines)
    with key.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Journal_ID", "label", "kind"])
        w.writerows([j, a["label"], a["kind"]] for j, a in answers.items())
    return [data, key]


def read(path: str | Path) -> list[dict]:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return [{**r, "Line": int(r["Line"]), "Amount": float(r["Amount"])} for r in csv.DictReader(f)]
