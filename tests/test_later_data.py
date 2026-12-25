"""The data for the labs on expenses, cash, and search by meaning."""
import csv
from collections import Counter

from labrunner import company


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_files_are_the_ones_in_the_repo(tmp_path):
    for path in company.write_claims_and_balance(tmp_path) + company.write_meaning_data(tmp_path):
        kept = "data/company/" + path.relative_to(tmp_path).as_posix()
        assert path.read_bytes() == open(kept, "rb").read(), kept


def test_claims_have_the_mistakes_that_the_answers_name():
    claims = {r["claim"]: r for r in read("data/company/expenses/claims_2026.csv")}
    mistakes = [r["claim"] for r in read("data/company/expenses/claims_2026_mistakes.csv")]
    assert len(claims) == 1200 and len(set(mistakes)) == company.CLAIM_MISTAKES == 18
    halves = Counter(claims[c]["month"] <= "2026-06" for c in mistakes)
    assert halves == {True: 9, False: 9}
    assert all(int(claims[c]["amount"]) % 10 == 0 for c in mistakes)


def test_opening_balance_balances():
    assert sum(int(r["balance"]) for r in read("data/company/balance/opening_balance.csv")) == 0


def test_both_names_of_a_thing_are_in_the_notes_and_only_one_in_the_policy():
    notes = " ".join(company.build_plain_notes()).lower().split()
    policy = open("data/company/text/policy.txt", encoding="utf-8").read().lower()
    rules = {line.split(" | ")[0] for line in policy.upper().splitlines()}
    for thing, (everyday, _) in company.TWO_NAMES.items():
        assert notes.count(thing) > 20 and notes.count(everyday.split()[0]) > 20
        assert everyday not in policy, everyday
    assert {rule for _, rule in company.PLAIN_QUESTIONS} <= rules
