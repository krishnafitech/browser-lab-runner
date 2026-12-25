"""Command line entry point: list, check and run labs."""
from __future__ import annotations

import argparse
import sys

from .company import write_claims_and_balance, write_csv, write_daily_costs, write_forecast_data, write_group, write_invoices, write_language_data, write_later_files, write_ledgers, write_meaning_data, write_monthly_files, write_new_names, write_pipeline_files, write_positions
from .labs import check_labs, data_root, is_step_lab, load_lab, load_manifest, run_lab, run_step
from .notebooks import write_notebooks
from .worksheets import write_worksheets


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="labrunner")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "check", "run"):
        s = sub.add_parser(name)
        s.add_argument("labs_dir")
        if name == "run":
            s.add_argument("--id", help="run one lab; default runs all")
    d = sub.add_parser("data", help="write the shared company data")
    d.add_argument("--out", default="data/company")
    n = sub.add_parser("notebooks", help="write every step lab as a Jupyter notebook")
    n.add_argument("labs_dir")
    n.add_argument("--out", default="notebooks")
    w = sub.add_parser("worksheets", help="write the Excel worksheets (needs openpyxl and LibreOffice)")
    w.add_argument("--data", default="data/company")
    w.add_argument("--out", default="worksheets")
    a = p.parse_args(argv)
    if a.cmd == "data":
        print(write_csv(a.out))
        print(write_positions(a.out))
        print(write_invoices(a.out))
        for path in write_ledgers(a.out) + write_monthly_files(a.out) + write_later_files(a.out) + write_new_names(a.out) + write_pipeline_files(a.out) + write_forecast_data(a.out) + write_daily_costs(a.out) + write_language_data(a.out) + write_claims_and_balance(a.out) + write_meaning_data(a.out) + write_group(a.out):
            print(path)
        return 0
    if a.cmd == "notebooks":
        print(len(write_notebooks(a.labs_dir, a.out)), "notebooks written")
        return 0
    if a.cmd == "worksheets":
        for path in write_worksheets(a.out, a.data):
            print(path)
        return 0
    labs = load_manifest(a.labs_dir)

    if a.cmd == "list":
        for lab in labs:
            title = load_lab(a.labs_dir, lab)["title"] if is_step_lab(lab) else lab["title"]
            print(f"{lab['id']}: {title}")
        return 0
    if a.cmd == "check":
        issues = check_labs(a.labs_dir)
        for i in issues:
            print(f"{i.lab}: {i.message}")
        print(f"{len(labs)} labs, {len(issues)} issues")
        return 1 if issues else 0
    failed = 0
    for lab in labs:
        if a.id and lab["id"] != a.id:
            continue
        if is_step_lab(lab):
            # A step lab is run by playing each step's solution through its check.
            body = load_lab(a.labs_dir, lab)
            bad = 0
            for n, step in enumerate(body["steps"], 1):
                paste = step.get("paste") or {}
                ok, _, msg = run_step(body, step, step.get("solution") or step.get("code"),
                                      paste.get("solution", paste.get("sample")), data_root(a.labs_dir))
                bad += not ok
                print(f"--- {lab['id']} step {n} {'ok' if ok else 'failed: ' + msg}")
            failed += bad > 0
            continue
        r = run_lab(a.labs_dir, lab)
        status = "ok" if r.returncode == 0 else "failed"
        failed += r.returncode != 0
        print(f"--- {lab['id']} {status}")
        print(r.stdout.rstrip() or r.stderr.rstrip())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
