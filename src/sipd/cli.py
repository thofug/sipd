"""Command line entry point: ``sipd run <case-dir> [--out DIR] [--no-plots]``."""
from __future__ import annotations

import argparse
from pathlib import Path

from .model import run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sipd", description="Sector-integrated Portfolio Decarbonisation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run all five phases on a case directory")
    r.add_argument("case", type=Path)
    r.add_argument("--out", type=Path, default=None, help="output directory (default: results/<case>)")
    r.add_argument("--no-plots", action="store_true")
    args = ap.parse_args(argv)

    res = run(args.case)
    out = args.out or Path("results") / args.case.name
    res.save(out)
    if not args.no_plots:
        from .plots import all_figures
        all_figures(res, out)

    print(f"{res.case.name}")
    print(f"  base year {res.case.base_year}: {res.base_total / 1e9:,.1f} Mt CO2eq")
    print(f"  dynamic sectors: {', '.join(res.dynamic_sectors)}")
    for note in res.notes:
        print(f"  note: {note}")
    counts = (res.feasibility.groupby(["ambition", "year", "category"]).size()
              .unstack(fill_value=0).reindex(columns=[1, 2, 3], fill_value=0))
    print("  feasibility (count of scenario combinations per category):")
    for (amb, year), row in counts.iterrows():
        cats = "  ".join(f"cat{c}: {n}" for c, n in row.items())
        print(f"    {amb} {year}: {cats}")
    print(f"  results written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
