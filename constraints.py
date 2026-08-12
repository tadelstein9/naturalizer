#!/usr/bin/env python3
"""The constraint pack: humanizer's rules that need no baseline.

A constraint is not a signal. Nothing here claims a draft was written by a
machine — each rule is a line someone drew, and the only question is whether the
text crosses it. An em dash is an em dash in anyone's prose. That is why these
report pass or fail with a location and no percentile beside them.

Fenced code, indented code and inline code spans are excluded before anything is
counted. A shell line holding `--` is not a dash violation, and a technical
draft is mostly shell lines.

Rules, with their humanizer section numbers:

    §14  em dashes, en dashes, spaced double hyphens          hard
    §18  emoji                                                hard
    §19  curly quotation marks (apostrophes counted apart)    hard
    §16  inline-header list items (`- **Thing:** text`)       structural
    §17  title case in headings                               structural
    §15  boldface density                                     reported, not judged

§15 is deliberately not a constraint. Overuse is a rate, a rate needs a control,
and the control corpus is plain text that cannot contain markdown at all. It
prints its count and says so.

Two profiles decide whose rules apply. `machine-draft` enforces all of them.
`author-prose` demotes §19 and §17 to reported, because a curly quote in a
published article is a copy desk's decision and not a confession.

Exit status is 1 when a hard rule is broken, so a pipeline can gate on it.

Usage:
    constraints.py DRAFT.md [--profile author-prose] [--allow-dashes]
                            [--json] [--quiet]
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HARD = "hard"
STRUCTURAL = "structural"
REPORTED = "reported"

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
INDENTED_CODE = re.compile(r"^(?: {4,}|\t)\S")

EM_EN_DASH = re.compile(r"[—–]")
SPACED_DOUBLE_HYPHEN = re.compile(r"(?<=\s)--(?=\s)")
HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
INLINE_HEADER_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*[^*\n]+\*\*\s*:")
BOLD = re.compile(r"\*\*[^*\n]+\*\*")
CURLY_QUOTES = re.compile(r"[“”‘]")
# ’ is a quote mark at a word boundary and an apostrophe between letters.
RIGHT_SINGLE_AS_QUOTE = re.compile(r"(?<![A-Za-z])’|’(?![A-Za-z])")
RIGHT_SINGLE_AS_APOSTROPHE = re.compile(r"(?<=[A-Za-z])’(?=[A-Za-z])")

# Words a heading in sentence case leaves lowercase unless they open it.
MINOR_WORDS = {
    "a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "nor",
    "of", "on", "onto", "or", "over", "per", "the", "to", "up", "via", "with",
}

EMOJI_RANGES = [
    (0x1F300, 0x1FAFF), (0x1F000, 0x1F2FF), (0x2600, 0x27BF),
    (0x2B00, 0x2BFF), (0xFE0F, 0xFE0F), (0x1F1E6, 0x1F1FF),
]


def is_emoji(ch):
    cp = ord(ch)
    if any(lo <= cp <= hi for lo, hi in EMOJI_RANGES):
        # ™ © ® and the dingbat arrows live in these blocks and are not decoration.
        return unicodedata.category(ch) in {"So", "Sk", "Cf"} and ch not in "™©®"
    return False


def strip_code(lines):
    """Blank out code so its punctuation is never counted. Returns same-length list."""
    out, in_fence, fence_marker = [], False, None
    for line in lines:
        fence = FENCE.match(line)
        if fence:
            marker = fence.group(1)
            if not in_fence:
                in_fence, fence_marker = True, marker
            elif marker == fence_marker:
                in_fence, fence_marker = False, None
            out.append("")
            continue
        if in_fence or INDENTED_CODE.match(line):
            out.append("")
            continue
        out.append(INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line))
    return out


def snippet(line, col, width=48):
    start = max(0, col - width // 2)
    text = line[start:start + width].strip()
    return ("…" if start else "") + text + ("…" if start + width < len(line) else "")


def find_pattern(lines, pattern, rule, level, note):
    hits = []
    for n, line in enumerate(lines, 1):
        for m in pattern.finditer(line):
            hits.append({"rule": rule, "level": level, "line": n,
                         "col": m.start() + 1, "found": m.group(0),
                         "text": snippet(line, m.start()), "note": note})
    return hits


def find_emoji(lines):
    hits = []
    for n, line in enumerate(lines, 1):
        for i, ch in enumerate(line):
            if is_emoji(ch):
                hits.append({"rule": "§18 emoji", "level": HARD, "line": n,
                             "col": i + 1, "found": ch, "text": snippet(line, i),
                             "note": "decoration on a heading or bullet"})
    return hits


def title_case_headings(lines):
    hits = []
    for n, line in enumerate(lines, 1):
        m = HEADING.match(line)
        if not m:
            continue
        words = m.group(2).split()
        offenders = [w for w in words[1:]
                     if w.strip(".,:;!?").lower() in MINOR_WORDS
                     and w[:1].isupper()]
        if offenders:
            hits.append({"rule": "§17 title case in heading", "level": STRUCTURAL,
                         "line": n, "col": 1, "found": " ".join(offenders),
                         "text": m.group(2),
                         "note": "minor words capitalised mid-heading"})
    return hits


# Whose rule is it? On a machine's draft every line above is the tool's to enforce.
# On an author's own prose, curly quotes are a typesetter's decision — the Linux
# Journal corpus runs 0.54 of them per thousand words, set by a copy desk twenty
# years ago — so the rule reports instead of failing.
PROFILES = {
    "machine-draft": set(),
    "author-prose": {"§19 curly quotation mark", "§17 title case in heading"},
}


def check(text, allow_dashes=False, profile="machine-draft"):
    raw_lines = text.splitlines()
    lines = strip_code(raw_lines)

    hits = []
    if not allow_dashes:
        hits += find_pattern(lines, EM_EN_DASH, "§14 em or en dash", HARD,
                             "replace with a period, comma, colon or parentheses")
        hits += find_pattern(lines, SPACED_DOUBLE_HYPHEN, "§14 spaced double hyphen",
                             HARD, "a dash wearing a disguise")
    hits += find_emoji(lines)
    hits += find_pattern(lines, CURLY_QUOTES, "§19 curly quotation mark", HARD,
                         "straight quotes")
    hits += find_pattern(lines, RIGHT_SINGLE_AS_QUOTE, "§19 curly quotation mark", HARD,
                         "straight quotes")
    hits += find_pattern(lines, INLINE_HEADER_ITEM, "§16 inline-header list item",
                         STRUCTURAL, "bolded label plus colon opening a bullet")
    hits += title_case_headings(lines)

    demoted = PROFILES.get(profile)
    if demoted is None:
        raise SystemExit(f"unknown profile: {profile} (try {', '.join(PROFILES)})")
    for h in hits:
        if h["rule"] in demoted:
            h["level"] = REPORTED
            h["note"] += " — demoted by the author-prose profile"

    hits.sort(key=lambda h: (h["line"], h["col"]))

    words = len(" ".join(lines).split())
    reported = {
        "§15 boldface": {
            "level": REPORTED,
            "count": sum(len(BOLD.findall(l)) for l in lines),
            "per_1k": (sum(len(BOLD.findall(l)) for l in lines) / words * 1000)
            if words else 0.0,
            "note": "density, not a constraint: the plain-text control corpus cannot "
                    "contain markdown, so there is no rate to compare against",
        },
        "curly apostrophes": {
            "level": REPORTED,
            "count": sum(len(RIGHT_SINGLE_AS_APOSTROPHE.findall(l)) for l in lines),
            "per_1k": (sum(len(RIGHT_SINGLE_AS_APOSTROPHE.findall(l)) for l in lines)
                       / words * 1000) if words else 0.0,
            "note": "counted apart from §19: every editor on earth curls a contraction",
        },
    }
    return {"words": words, "violations": hits, "reported": reported}


def render(path, result, allow_dashes, profile):
    hard = [h for h in result["violations"] if h["level"] == HARD]
    structural = [h for h in result["violations"] if h["level"] == STRUCTURAL]
    demoted = [h for h in result["violations"] if h["level"] == REPORTED]

    print(f"draft: {path}  ({result['words']:,} words, code excluded)")
    print(f"profile: {profile}")
    if allow_dashes:
        print("       §14 waived: the author's sample uses dashes (Voice Calibration)")
    print()

    if not result["violations"]:
        print("no constraint violations")
    for label, group in (("HARD", hard), ("STRUCTURAL", structural)):
        if not group:
            continue
        print(f"{label} — {len(group)}")
        by_rule = {}
        for h in group:
            by_rule.setdefault(h["rule"], []).append(h)
        for rule, items in by_rule.items():
            print(f"  {rule}  ({len(items)}) — {items[0]['note']}")
            for h in items[:12]:
                print(f"    {h['line']:>5}:{h['col']:<4} {h['text']}")
            if len(items) > 12:
                print(f"    … {len(items) - 12} more")
        print()

    print("REPORTED — no verdict")
    if demoted:
        by_rule = {}
        for h in demoted:
            by_rule.setdefault(h["rule"], []).append(h)
        for rule, items in by_rule.items():
            print(f"  {rule}: {len(items)} "
                  f"(line{'s' if len(items) > 1 else ''} "
                  f"{', '.join(str(h['line']) for h in items[:8])}"
                  f"{'…' if len(items) > 8 else ''})")
            print(f"    {items[0]['note']}")
    for name, row in result["reported"].items():
        print(f"  {name}: {row['count']} ({row['per_1k']:.2f}/1k)")
        print(f"    {row['note']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--allow-dashes", action="store_true",
                    help="waive §14 when the author's own sample uses dashes")
    ap.add_argument("--profile", default="machine-draft", choices=sorted(PROFILES),
                    help="machine-draft enforces every rule; author-prose demotes the "
                         "ones that are a typesetter's choice rather than a tell")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="exit code only")
    args = ap.parse_args(argv)

    path = Path(args.draft).expanduser()
    result = check(path.read_text(encoding="utf-8", errors="replace"),
                   args.allow_dashes, args.profile)

    if args.json:
        print(json.dumps({"draft": str(path), "profile": args.profile, **result},
                         indent=2, ensure_ascii=False))
    elif not args.quiet:
        render(path, result, args.allow_dashes, args.profile)

    return 1 if any(h["level"] == HARD for h in result["violations"]) else 0


if __name__ == "__main__":
    sys.exit(main())
