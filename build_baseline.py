#!/usr/bin/env python3
"""Build an author baseline from a control corpus.

A baseline is not one number per check. The control is 105 separate files, so
each check has a distribution across them, and the spread is what tells you
whether a draft's rate is unusual. A mean alone cannot: it says 0.64 is normal
and leaves you guessing about 0.90.

For every check this records the pooled rate (all hits over all words), the
per-file mean and sample standard deviation, the median, the 90th and 95th
percentiles, the maximum, and the share of files that never hit it at all. That
last figure is the honesty check — where most files score zero, the mean and the
standard deviation describe nothing, and `report.py` refuses to compute a z from
them.

`--compare LABEL=PATH` prints a second corpus beside the baseline, pooled, and
writes nothing for it. PATH may be a directory or a quoted glob.

Usage:
    build_baseline.py <corpus-dir> --label tom-linux-journal [--out FILE]
                      [--ext .txt] [--min-words 200]
                      [--compare machine='docs/USAGE-*.md']
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402

SCHEMA = 1


def percentile(sorted_values, q):
    """Linear-interpolated percentile. q in 0..1."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = q * (len(sorted_values) - 1)
    low = int(pos)
    high = min(low + 1, len(sorted_values) - 1)
    frac = pos - low
    return float(sorted_values[low] * (1 - frac) + sorted_values[high] * frac)


def candidates(corpus_dir):
    """A directory, or a glob such as docs/USAGE-*.md. Quote the glob so the
    shell hands it over whole."""
    target = Path(corpus_dir).expanduser()
    if any(ch in str(target) for ch in "*?["):
        return sorted(target.parent.glob(target.name))
    return sorted(target.rglob("*"))


def gather(corpus_dir, exts, min_words):
    files, skipped = [], []
    for path in candidates(corpus_dir):
        if not path.is_file():
            continue
        if exts and path.suffix.lower() not in exts:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            skipped.append((str(path), f"unreadable: {err}"))
            continue
        words = checks.words_in(text)
        if words < min_words:
            skipped.append((str(path), f"{words} words, under --min-words"))
            continue
        files.append((path, text, words))
    return files, skipped


def build(corpus_dir, label, exts, min_words):
    files, skipped = gather(corpus_dir, exts, min_words)
    if len(files) < 2:
        raise SystemExit(
            f"only {len(files)} usable files in {corpus_dir} — a distribution needs more"
        )

    total_words = sum(w for _, _, w in files)
    per_file_rates = {name: [] for name in checks.CHECK_NAMES}
    totals = {name: 0 for name in checks.CHECK_NAMES}

    for _, text, words in files:
        counted = checks.count_text(text)
        for name, hits in counted.items():
            totals[name] += hits
            per_file_rates[name].append(hits / words * 1000)

    out_checks = {}
    for name in checks.CHECK_NAMES:
        rates = sorted(per_file_rates[name])
        zero_share = sum(1 for r in rates if r == 0) / len(rates)
        stdev = statistics.stdev(rates) if len(rates) > 1 else 0.0
        # A z-score needs spread, and it needs most files to actually be in play.
        # Where four files in five score nothing, the distribution is a spike at
        # zero and its mean and sigma are arithmetic, not description.
        usable = stdev > 0 and zero_share <= 0.80
        out_checks[name] = {
            "pooled_rate_per_1k": totals[name] / total_words * 1000,
            "total_hits": totals[name],
            "mean_per_1k": statistics.fmean(rates),
            "stdev_per_1k": stdev,
            "min_per_1k": rates[0],
            "p25_per_1k": percentile(rates, 0.25),
            "median_per_1k": statistics.median(rates),
            "p75_per_1k": percentile(rates, 0.75),
            "p90_per_1k": percentile(rates, 0.90),
            "p95_per_1k": percentile(rates, 0.95),
            "max_per_1k": rates[-1],
            "files_with_hit": sum(1 for r in rates if r > 0),
            "zero_file_share": zero_share,
            "distribution_usable": usable,
            "quarantined": name in checks.QUARANTINED,
            # Every per-file rate, sorted. Kept so a report can rank a draft
            # against the real distribution instead of against a summary of it,
            # and so a later tool can recompute any statistic without the corpus.
            "rates_per_1k": [round(r, 4) for r in rates],
        }

    suffixes = sorted({p.suffix.lower() or "(none)" for p, _, _ in files})
    return {
        "schema": SCHEMA,
        "label": label,
        "corpus_dir": str(Path(corpus_dir).expanduser()),
        "files": len(files),
        "words": total_words,
        "file_suffixes": suffixes,
        "min_words_per_file": min_words,
        "checks_source": checks.SOURCE,
        "checks": out_checks,
        "skipped": skipped,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus_dir")
    ap.add_argument("--label", required=True, help="name for this baseline, e.g. tom-linux-journal")
    ap.add_argument("--out", help="write JSON here (default: baselines/<label>.json)")
    ap.add_argument("--ext", action="append", default=[],
                    help="restrict to this extension; repeatable (default: every file)")
    ap.add_argument("--min-words", type=int, default=200,
                    help="skip files shorter than this; short files make wild rates (default 200)")
    ap.add_argument("--compare", action="append", default=[], metavar="LABEL=PATH",
                    help="print this corpus beside the baseline, pooled; repeatable. "
                         "Nothing is written for it")
    args = ap.parse_args(argv)

    exts = {e if e.startswith(".") else "." + e for e in (x.lower() for x in args.ext)}
    baseline = build(args.corpus_dir, args.label, exts, args.min_words)

    out = Path(args.out).expanduser() if args.out else (
        Path(__file__).resolve().parent / "baselines" / f"{args.label}.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"{baseline['label']}: {baseline['files']} files, {baseline['words']:,} words")
    print(f"  suffixes: {', '.join(baseline['file_suffixes'])}")
    if baseline["skipped"]:
        print(f"  skipped {len(baseline['skipped'])} file(s); see 'skipped' in the JSON")
    print()
    print_distribution(baseline)
    print()
    print(f"written to {out}")

    for spec in args.compare:
        label, _, target = spec.partition("=")
        if not target:
            raise SystemExit(f"--compare wants LABEL=PATH, got {spec!r}")
        # the primary --ext filter is not imposed on a comparison corpus:
        # the control is plain text and the suspect is usually markdown
        other = build(target, label, set(), args.min_words)
        print()
        print_compare(baseline, other)
    return 0


def print_distribution(baseline):
    """The per-file spread, one row per check.

    Ported from Grok's `baseline_harness.py`, which reached the same numbers by a
    separate route: min, quartiles, p90, max, mean, sd, and the share of files
    that hit the check at all. The state column is what this harness adds — a
    mean and a sigma over a column of zeros describe nothing, and the report
    refuses to compute a z from them.
    """
    print(f"per-file rates /1k — {baseline['label']}")
    print(f"{'check':<24}{'min':>7}{'p25':>7}{'med':>7}{'p75':>7}{'p90':>7}"
          f"{'max':>8}{'mean':>7}{'sd':>7}{'hit%':>7}  state")
    print("-" * 108)
    for name, row in baseline["checks"].items():
        state = "usable" if row["distribution_usable"] else "sparse, no z"
        if row["quarantined"]:
            state += ", quarantined"
        hit_pct = row["files_with_hit"] / baseline["files"] * 100
        print(f"{name:<24}{row['min_per_1k']:>7.2f}{row['p25_per_1k']:>7.2f}"
              f"{row['median_per_1k']:>7.2f}{row['p75_per_1k']:>7.2f}"
              f"{row['p90_per_1k']:>7.2f}{row['max_per_1k']:>8.2f}"
              f"{row['mean_per_1k']:>7.2f}{row['stdev_per_1k']:>7.2f}"
              f"{hit_pct:>6.1f}%  {state}")


def print_compare(*baselines):
    """Two or more corpora side by side, pooled counts and rates."""
    head = f"{'check':<24}" + "".join(f"{b['label']:>22}" for b in baselines)
    print(head)
    print("-" * len(head))
    for name in checks.CHECK_NAMES:
        cells = ""
        for b in baselines:
            row = b["checks"][name]
            cells += f"{row['total_hits']:>8} {row['pooled_rate_per_1k']:>11.2f}/k"
        print(f"{name:<24}{cells}")
    print("-" * len(head))
    for b in baselines:
        print(f"  {b['label']}: {b['files']} files, {b['words']:,} words")


if __name__ == "__main__":
    sys.exit(main())
