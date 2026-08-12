#!/usr/bin/env python3
"""Score a draft against an author baseline.

The table prints the draft's rate beside the control's, where the draft falls in
the control's own distribution, and a verdict. It does not say "AI tell". A
signal that scores higher on the author's published prose than on machine prose
has not earned that sentence, and six of these eight did exactly that on
2026-08-10 — they are marked `quarantined` and can report but not convict.

A finding needs two things at once: a rate above the top of the author's own
range, and enough raw hits that the rate is not an artifact of a short draft.
One instance in four hundred words is a rate of 2.5/1k and means nothing.

Usage:
    report.py DRAFT.md --baseline baselines/tom-linux-journal.json
    report.py DRAFT.md --baseline B.json --min-hits 3 --json
"""

import argparse
import bisect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402

SHORT_DRAFT_WORDS = 500


def percentile_rank(sorted_rates, value):
    """Share of control files at or below this rate, 0..100."""
    if not sorted_rates:
        return None
    return bisect.bisect_right(sorted_rates, value) / len(sorted_rates) * 100


def z_score(row, value):
    if not row.get("distribution_usable") or not row.get("stdev_per_1k"):
        return None
    return (value - row["mean_per_1k"]) / row["stdev_per_1k"]


def verdict_for(row, rate, hits, min_hits):
    """Two gates, both required: outside the author's range, and enough hits."""
    if hits < min_hits:
        return "within range" if rate <= row["p95_per_1k"] else "too few hits to call"
    if rate > row["max_per_1k"]:
        return "ABOVE the corpus maximum"
    if rate > row["p95_per_1k"]:
        return "above the 95th percentile"
    if rate > row["median_per_1k"]:
        return "within range, upper half"
    return "within range"


def score(draft_text, baseline, min_hits):
    words = checks.words_in(draft_text)
    if not words:
        raise SystemExit("the draft has no words in it")
    counted = checks.count_text(draft_text)

    rows = []
    for name in checks.CHECK_NAMES:
        row = baseline["checks"].get(name)
        if row is None:
            rows.append({"check": name, "unbaselined": True,
                         "hits": counted[name],
                         "draft_rate_per_1k": counted[name] / words * 1000})
            continue
        hits = counted[name]
        rate = hits / words * 1000
        rows.append({
            "check": name,
            "unbaselined": False,
            "hits": hits,
            "draft_rate_per_1k": rate,
            "control_rate_per_1k": row["pooled_rate_per_1k"],
            "control_p95_per_1k": row["p95_per_1k"],
            "control_max_per_1k": row["max_per_1k"],
            "percentile_rank": percentile_rank(row.get("rates_per_1k", []), rate),
            "z": z_score(row, rate),
            "quarantined": row.get("quarantined", False),
            "verdict": verdict_for(row, rate, hits, min_hits),
        })
    return words, rows


def render(draft_path, words, rows, baseline, min_hits, draft_suffix):
    print(f"draft:    {draft_path}  ({words:,} words)")
    print(f"baseline: {baseline['label']}  "
          f"({baseline['files']} files, {baseline['words']:,} words)")
    print(f"rule:     a finding needs a rate above the corpus range AND at least "
          f"{min_hits} hits")
    print()
    print(f"{'check':<24}{'hits':>5}{'draft/1k':>10}{'you/1k':>9}"
          f"{'pctile':>8}{'z':>7}  verdict")
    print("-" * 96)
    for r in rows:
        if r["unbaselined"]:
            print(f"{r['check']:<24}{r['hits']:>5}{r['draft_rate_per_1k']:>10.2f}"
                  f"{'—':>9}{'—':>8}{'—':>7}  no baseline — raw count only")
            continue
        pct = f"{r['percentile_rank']:.0f}" if r["percentile_rank"] is not None else "—"
        z = f"{r['z']:+.1f}" if r["z"] is not None else "—"
        mark = "· " if r["quarantined"] else "  "
        print(f"{r['check']:<24}{r['hits']:>5}{r['draft_rate_per_1k']:>10.2f}"
              f"{r['control_rate_per_1k']:>9.2f}{pct:>8}{z:>7}{mark}{r['verdict']}")
    print("-" * 96)

    quarantined = [r for r in rows if not r["unbaselined"] and r["quarantined"]]
    if quarantined:
        print("·  quarantined: scored higher on the author's published prose than on the")
        print("   machine sample (2026-08-10). Reports, never convicts.")
    no_z = [r for r in rows if not r["unbaselined"] and r["z"] is None]
    if no_z:
        print(f"   {len(no_z)} of {len(rows)} checks have no z: the control files are mostly")
        print("   zeros, so mean and sigma describe nothing. Read the percentile instead.")
    if words < SHORT_DRAFT_WORDS:
        print(f"⚠  {words} words is under {SHORT_DRAFT_WORDS}. Rates per thousand are noisy "
              "at this length; trust the raw hit counts.")
    corpus_suffixes = baseline.get("file_suffixes", [])
    if draft_suffix and corpus_suffixes and draft_suffix not in corpus_suffixes:
        print(f"⚠  the draft is {draft_suffix} and the control is "
              f"{', '.join(corpus_suffixes)}. Markup-sensitive checks (curly quotes, and "
              "boldface once it exists) are not comparable across that line.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--min-hits", type=int, default=3,
                    help="hits required before a high rate can be called (default 3)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    draft_path = Path(args.draft).expanduser()
    baseline = json.loads(Path(args.baseline).expanduser().read_text(encoding="utf-8"))
    if baseline.get("checks_source") != checks.SOURCE:
        print(f"⚠  baseline was built from {baseline.get('checks_source')}, this run uses "
              f"{checks.SOURCE}", file=sys.stderr)

    text = draft_path.read_text(encoding="utf-8", errors="replace")
    words, rows = score(text, baseline, args.min_hits)

    if args.json:
        print(json.dumps({"draft": str(draft_path), "words": words,
                          "baseline": baseline["label"], "min_hits": args.min_hits,
                          "rows": rows}, indent=2, ensure_ascii=False))
    else:
        render(draft_path, words, rows, baseline, args.min_hits, draft_path.suffix.lower())
    return 0


if __name__ == "__main__":
    sys.exit(main())
