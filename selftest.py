#!/usr/bin/env python3
"""Leave-one-out check on a control corpus: how often does the harness accuse
the author of writing like a machine?

Every file is scored against a baseline built from the other files, so nothing
is graded against itself. The author's own published prose is the negative
control — a verdict above the corpus range is a false positive by definition,
and the rate of them is what the flagging rule costs.

Usage:
    selftest.py <corpus-dir> [--ext .txt] [--min-words 200] [--min-hits 3]
"""

import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
from build_baseline import gather, percentile  # noqa: E402
from report import verdict_for  # noqa: E402

ACCUSING = ("ABOVE the corpus maximum", "above the 95th percentile")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus_dir")
    ap.add_argument("--ext", action="append", default=[])
    ap.add_argument("--min-words", type=int, default=200)
    ap.add_argument("--min-hits", type=int, default=3)
    ap.add_argument("--strict", action="store_true",
                    help="count only rates above the corpus maximum, not above the 95th "
                         "percentile — the p95 rule flags 5%% of files per check by "
                         "construction, which sets a floor no threshold can beat")
    args = ap.parse_args(argv)
    accusing = ("ABOVE the corpus maximum",) if args.strict else ACCUSING

    exts = {e if e.startswith(".") else "." + e for e in (x.lower() for x in args.ext)}
    files, _ = gather(args.corpus_dir, exts, args.min_words)
    if len(files) < 3:
        raise SystemExit("not enough files for a leave-one-out")

    counts = []
    for path, text, words in files:
        counts.append((path, words, checks.count_text(text)))

    flagged = {name: 0 for name in checks.CHECK_NAMES}
    worst = {name: (0.0, None) for name in checks.CHECK_NAMES}
    any_flag_files = set()

    for i, (path, words, counted) in enumerate(counts):
        for name in checks.CHECK_NAMES:
            others = sorted(c[name] / w * 1000 for j, (_, w, c) in enumerate(counts) if j != i)
            row = {
                "median_per_1k": statistics.median(others),
                "p95_per_1k": percentile(others, 0.95),
                "max_per_1k": others[-1],
            }
            rate = counted[name] / words * 1000
            v = verdict_for(row, rate, counted[name], args.min_hits)
            if v in accusing:
                flagged[name] += 1
                any_flag_files.add(path)
                if rate > worst[name][0]:
                    worst[name] = (rate, path)

    n = len(counts)
    print(f"leave-one-out over {n} files from {args.corpus_dir}")
    print(f"min-hits = {args.min_hits}\n")
    print(f"{'check':<24}{'files flagged':>15}{'rate':>8}   worst file")
    print("-" * 88)
    for name in checks.CHECK_NAMES:
        rate, path = worst[name]
        where = f"{path.name} at {rate:.2f}/1k" if path else "—"
        print(f"{name:<24}{flagged[name]:>15}{flagged[name] / n * 100:>7.0f}%   {where}")
    print("-" * 88)
    print(f"{len(any_flag_files)} of {n} files ({len(any_flag_files) / n * 100:.0f}%) draw at "
          "least one accusation against the author's own published prose.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
