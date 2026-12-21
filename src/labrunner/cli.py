"""Command line entry point: list, check and run labs."""
from __future__ import annotations

import argparse
import sys

from .labs import check_labs, load_manifest, run_lab


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="labrunner")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "check", "run"):
        s = sub.add_parser(name)
        s.add_argument("labs_dir")
        if name == "run":
            s.add_argument("--id", help="run one lab; default runs all")
    a = p.parse_args(argv)
    labs = load_manifest(a.labs_dir)

    if a.cmd == "list":
        for lab in labs:
            print(f"{lab['id']}: {lab['title']}")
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
        r = run_lab(a.labs_dir, lab)
        status = "ok" if r.returncode == 0 else "failed"
        failed += r.returncode != 0
        print(f"--- {lab['id']} {status}")
        print(r.stdout.rstrip() or r.stderr.rstrip())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
