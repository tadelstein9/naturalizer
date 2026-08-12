#!/usr/bin/env python3
"""Does clustering beat a single-check threshold?

The single-check rule accuses 10% of the author's own published files, and the
95th percentile puts a floor under that number no threshold can lift. This grid
asks whether K different checks inside W words does better: it counts the share
of control files holding at least one cluster, and the same share for the
machine sample, at every combination worth trying.

A rule is only interesting where the control column is near zero and the machine
column is not.

Usage:
    validate_cluster.py [--control DIR] [--machine DIR] [--include-constraints]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cluster  # noqa: E402
import constraints as constraints_mod  # noqa: E402

CONTROL = Path("/home/tom/Voice-corpus/tom-own-prose/linux-journal")
MACHINE = Path("/home/tom/Skills/eos/docs")

WINDOWS = (100, 150, 200, 300)
MIN_CHECKS = (3, 4, 5)


def load(directory, pattern, strip_code):
    out = []
    for path in sorted(Path(directory).expanduser().rglob(pattern)):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if strip_code:
            text = "\n".join(constraints_mod.strip_code(text.splitlines()))
        out.append((path, text))
    return out


def share_with_cluster(docs, window, min_checks, include_constraints):
    hit = 0
    for _, text in docs:
        result = cluster.analyse(text, window, min_checks, include_constraints)
        if result["clusters"]:
            hit += 1
    return hit, len(docs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--control", default=str(CONTROL))
    ap.add_argument("--machine", default=str(MACHINE))
    # The globs were hardcoded and the directories were not, so pointing --machine
    # at a corpus of .txt files matched nothing and the run died claiming the
    # corpus was empty. It was the pattern that was empty.
    ap.add_argument("--control-glob", default="*.txt")
    ap.add_argument("--machine-glob", default="USAGE-*.md")
    ap.add_argument("--include-constraints", action="store_true")
    args = ap.parse_args(argv)

    control = load(args.control, args.control_glob, strip_code=False)
    machine = load(args.machine, args.machine_glob, strip_code=True)
    for label, docs, where, pattern in (("control", control, args.control, args.control_glob),
                                        ("machine", machine, args.machine, args.machine_glob)):
        if not docs:
            raise SystemExit(f"the {label} corpus is empty: no {pattern} under {where}")

    print(f"control: {len(control)} files from {args.control}")
    print(f"machine: {len(machine)} files from {args.machine}")
    print(f"constraints joining clusters: {args.include_constraints}\n")
    print(f"{'window':>7}{'checks':>8}{'control flagged':>18}{'machine flagged':>18}")
    print("-" * 51)
    for window in WINDOWS:
        for k in MIN_CHECKS:
            c_hit, c_n = share_with_cluster(control, window, k, args.include_constraints)
            m_hit, m_n = share_with_cluster(machine, window, k, args.include_constraints)
            print(f"{window:>7}{k:>8}"
                  f"{f'{c_hit}/{c_n} ({c_hit / c_n * 100:.0f}%)':>18}"
                  f"{f'{m_hit}/{m_n} ({m_hit / m_n * 100:.0f}%)':>18}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
