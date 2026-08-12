#!/usr/bin/env python3
"""The cluster counter: several different tells inside a short span.

humanizer already says this in prose — "a single em dash means nothing; em
dashes plus rule-of-three plus vibrant tapestry plus a Conclusion section is a
confession" — and then counts nothing. This is that paragraph as arithmetic.

A cluster is K *different* checks firing inside a window of W words. Different
is the load-bearing word. Three hits of one check is a writer with a habit; the
Linux Journal corpus is full of those and they are not evidence of anything.
Three unrelated tells in the same two hundred words is a different claim.

Constraint hits (dashes, emoji, curly quotes) can join a cluster with
`--include-constraints`. It is off by default: on an author's own prose the dash
rule fires for reasons that have nothing to do with a machine, and letting it
seed clusters imports that error wholesale.

Usage:
    cluster.py DRAFT.md [--window 200] [--min-checks 3] [--include-constraints]
                        [--strip-code | --no-strip-code] [--json]
"""

import argparse
import bisect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
import constraints as constraints_mod  # noqa: E402

DEFAULT_WINDOW = 200
DEFAULT_MIN_CHECKS = 3
MARKUP_SUFFIXES = {".md", ".markdown", ".mdown"}


def word_index(text):
    """Character offset of the start of each word, so a hit can be placed in words."""
    starts, in_word = [], False
    for i, ch in enumerate(text):
        if ch.isspace():
            in_word = False
        elif not in_word:
            starts.append(i)
            in_word = True
    return starts


def line_index(text):
    starts, pos = [0], text.find("\n")
    while pos != -1:
        starts.append(pos + 1)
        pos = text.find("\n", pos + 1)
    return starts


def collect_hits(text, include_constraints):
    hits = []
    for name, pattern in checks.CHECKS:
        for m in pattern.finditer(text):
            hits.append({"check": name, "offset": m.start(), "found": m.group(0),
                         "kind": "signal"})
    if include_constraints:
        pairs = [
            ("§14 em or en dash", constraints_mod.EM_EN_DASH),
            ("§14 spaced double hyphen", constraints_mod.SPACED_DOUBLE_HYPHEN),
            ("§16 inline-header list item", constraints_mod.INLINE_HEADER_ITEM),
        ]
        for name, pattern in pairs:
            for m in pattern.finditer(text):
                hits.append({"check": name, "offset": m.start(), "found": m.group(0),
                             "kind": "constraint"})
        for i, ch in enumerate(text):
            if constraints_mod.is_emoji(ch):
                hits.append({"check": "§18 emoji", "offset": i, "found": ch,
                             "kind": "constraint"})
    hits.sort(key=lambda h: h["offset"])
    return hits


def find_clusters(text, hits, window, min_checks):
    words = word_index(text)
    lines = line_index(text)
    for h in hits:
        h["word"] = bisect.bisect_right(words, h["offset"])
        h["line"] = bisect.bisect_right(lines, h["offset"])

    clusters, i = [], 0
    while i < len(hits):
        j = i
        while j + 1 < len(hits) and hits[j + 1]["word"] - hits[i]["word"] <= window:
            j += 1
        members = hits[i:j + 1]
        distinct = {h["check"] for h in members}
        if len(distinct) >= min_checks:
            if clusters and clusters[-1]["end_word"] >= members[0]["word"]:
                prev = clusters[-1]
                prev["members"] = prev["members"] + [
                    m for m in members if m not in prev["members"]
                ]
                prev["end_word"] = max(prev["end_word"], members[-1]["word"])
                prev["end_line"] = max(prev["end_line"], members[-1]["line"])
                prev["distinct_checks"] = sorted(
                    {m["check"] for m in prev["members"]}
                )
            else:
                clusters.append({
                    "start_word": members[0]["word"],
                    "end_word": members[-1]["word"],
                    "start_line": members[0]["line"],
                    "end_line": members[-1]["line"],
                    "distinct_checks": sorted(distinct),
                    "members": list(members),
                })
        i += 1
    return clusters, len(words)


def analyse(text, window=DEFAULT_WINDOW, min_checks=DEFAULT_MIN_CHECKS,
            include_constraints=False):
    hits = collect_hits(text, include_constraints)
    clusters, total_words = find_clusters(text, hits, window, min_checks)
    return {
        "words": total_words,
        "hits": len(hits),
        "clusters": clusters,
        "clusters_per_1k": len(clusters) / total_words * 1000 if total_words else 0.0,
        "window": window,
        "min_checks": min_checks,
        "include_constraints": include_constraints,
    }


def render(path, result):
    print(f"draft: {path}  ({result['words']:,} words)")
    print(f"rule:  {result['min_checks']} different checks inside "
          f"{result['window']} words"
          f"{'; constraints may join' if result['include_constraints'] else ''}")
    print(f"hits:  {result['hits']}")
    print()
    if not result["clusters"]:
        print("no clusters")
        return
    print(f"{len(result['clusters'])} cluster(s) "
          f"({result['clusters_per_1k']:.2f} per 1,000 words)")
    for n, c in enumerate(result["clusters"], 1):
        span = f"lines {c['start_line']}–{c['end_line']}" if c["end_line"] > c["start_line"] \
            else f"line {c['start_line']}"
        print(f"\n  {n}. {span}, words {c['start_word']}–{c['end_word']} — "
              f"{len(c['distinct_checks'])} checks")
        for name in c["distinct_checks"]:
            found = [m["found"] for m in c["members"] if m["check"] == name]
            shown = ", ".join(repr(f) for f in found[:5])
            more = f" +{len(found) - 5}" if len(found) > 5 else ""
            print(f"       {name}: {shown}{more}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--window", type=int, default=DEFAULT_WINDOW,
                    help=f"span in words (default {DEFAULT_WINDOW})")
    ap.add_argument("--min-checks", type=int, default=DEFAULT_MIN_CHECKS,
                    help=f"different checks required (default {DEFAULT_MIN_CHECKS})")
    ap.add_argument("--include-constraints", action="store_true",
                    help="let dashes, emoji and inline-header bullets join a cluster")
    strip = ap.add_mutually_exclusive_group()
    strip.add_argument("--strip-code", dest="strip", action="store_true", default=None)
    strip.add_argument("--no-strip-code", dest="strip", action="store_false")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    path = Path(args.draft).expanduser()
    text = path.read_text(encoding="utf-8", errors="replace")
    strip_code = args.strip if args.strip is not None else (
        path.suffix.lower() in MARKUP_SUFFIXES
    )
    if strip_code:
        text = "\n".join(constraints_mod.strip_code(text.splitlines()))

    result = analyse(text, args.window, args.min_checks, args.include_constraints)
    result["code_stripped"] = strip_code

    if args.json:
        print(json.dumps({"draft": str(path), **result}, indent=2, ensure_ascii=False,
                         default=str))
    else:
        render(path, result)
    return 1 if result["clusters"] else 0


if __name__ == "__main__":
    sys.exit(main())
