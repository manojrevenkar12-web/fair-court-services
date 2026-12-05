"""fcs dev | heldout --confirm | serving | report | check"""
from __future__ import annotations

import argparse
import json
import sys

from .paths import REPORTS


def _write(name: str, data: dict) -> None:
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / name).write_text(json.dumps(data, indent=1, default=float) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fcs", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="run every design on the development seeds")
    h = sub.add_parser("heldout", help="run once on the held-out seeds and lock the result")
    h.add_argument("--confirm", action="store_true")
    sub.add_parser("serving", help="export the integrity model and benchmark both services over HTTP")
    sub.add_parser("report", help="regenerate README.md and the console data from reports/")
    sub.add_parser("check", help="check the claims and the held-out lock")
    args = ap.parse_args(argv)
    if args.cmd == "dev":
        from .lab.study import run_split
        _write("dev.json", run_split("dev"))
    elif args.cmd == "heldout":
        from .lab import lock
        from .lab.study import run_split
        if (REPORTS / "heldout.lock").exists():
            print("held-out already ran; see docs/HELDOUT_LOG.md", file=sys.stderr)
            return 1
        if not args.confirm:
            print("held-out runs once. Re-run with --confirm after configs/evals.yml is final.", file=sys.stderr)
            return 1
        _write("heldout.json", run_split("heldout"))
        lock.write()
    elif args.cmd == "serving":
        from .serving.bench import bench, export_model
        meta = export_model()
        res = bench()
        res["model"] = meta
        _write("serving.json", res)
        print(json.dumps({k: res[k] for k in ("one_at_a_time", "under_load")}, indent=1))
    elif args.cmd == "report":
        from .lab.report import render
        render()
    elif args.cmd == "check":
        from .lab.report import check
        return check()
    return 0


if __name__ == "__main__":
    sys.exit(main())
