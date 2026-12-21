# Lab 1: budget vs actual variance. Invented numbers.
budget = {"Salaries": 120000, "Travel": 15000, "Software": 30000, "Rent": 24000}
actual = {"Salaries": 123500, "Travel": 21000, "Software": 28000, "Rent": 24000}

print(f"{'Line':<10}{'Budget':>10}{'Actual':>10}{'Var %':>8}  Flag")
for line, b in budget.items():
    a = actual[line]
    pct = (a - b) / b * 100
    flag = "check" if abs(pct) >= 10 else ""
    print(f"{line:<10}{b:>10,}{a:>10,}{pct:>7.1f}%  {flag}")
total_b, total_a = sum(budget.values()), sum(actual.values())
print(f"Total variance: {total_a - total_b:,} ({(total_a - total_b) / total_b * 100:.1f}%)")
