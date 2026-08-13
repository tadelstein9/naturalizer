#!/usr/bin/env python3
"""The eight humanizer patterns that ran backwards on 2026-08-09, rebuilt from
humanizer v2.9.1's own word lists, and measured again.

Every list below is quoted from ~/.claude/skills/humanizer/SKILL.md — the section
number is given so each check traces to their definition rather than to ours.

Usage: eight_checks.py <label>=<path-or-dir> [<label>=<path-or-dir> ...]
"""

import re
import sys
from pathlib import Path

# §7 Overused "AI Vocabulary" Words — their "High-frequency AI words" list, verbatim.
AI_VOCAB = """actually additionally align crucial delve delves delving emphasizing enduring
enhance enhances fostering garner garnered highlight highlights interplay intricate
intricacies key pivotal showcase showcases showcasing tapestry testament underscore
underscores valuable vibrant""".split()

# §8 Avoidance of "is"/"are" (Copula Avoidance) — their "Words to watch".
COPULA_DODGE = ["serves as", "serve as", "stands as", "stand as", "marks a", "marks the",
                "represents a", "represents the", "boasts", "features a", "offers a"]

# §23 Filler Phrases — taken from their Before → After pairs.
FILLER = ["in order to", "due to the fact that", "at this point in time",
          "in the event that", "has the ability to", "have the ability to",
          "it is important to note"]

# §24 Excessive Hedging — the hedges stacked in their Before example.
HEDGES = ["could potentially", "potentially possibly", "it could be argued",
          "it might be argued", "may possibly", "might possibly", "somewhat",
          "arguably", "relatively", "fairly"]

# §26 Hyphenated Word Pair Overuse — their "Words to watch", verbatim.
HYPHENATED = ["third-party", "cross-functional", "client-facing", "data-driven",
              "decision-making", "well-known", "high-quality", "real-time",
              "long-term", "end-to-end"]

# §28 Signposting and Announcements — their "Phrases to watch", verbatim.
SIGNPOSTING = ["let's dive in", "let's explore", "let's break this down",
               "here's what you need to know", "now let's look at", "without further ado"]

# §32 Aphorism Formulas — their "Words to watch", verbatim.
APHORISM = ["the language of", "the currency of", "the architecture of",
            "is not a tool but", "becomes a trap"]


def phrase_re(items):
    return re.compile(r"(?<!\w)(" + "|".join(re.escape(i) for i in items) + r")(?!\w)", re.I)


def word_re(items):
    return re.compile(r"\b(" + "|".join(re.escape(i) for i in items) + r")\b", re.I)


CHECKS = [
    ("AI vocabulary   §7", word_re(AI_VOCAB)),
    ("copula avoidance §8", phrase_re(COPULA_DODGE)),
    ("filler phrases  §23", phrase_re(FILLER)),
    ("stacked hedging §24", phrase_re(HEDGES)),
    ("hyphenated pairs §26", phrase_re(HYPHENATED)),
    ("signposting     §28", phrase_re(SIGNPOSTING)),
    ("aphorism formulas §32", phrase_re(APHORISM)),
    ("curly quotes    §18", re.compile("[‘’“”]")),
]


def load(target):
    path = Path(target).expanduser()
    files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
    text, used = [], 0
    for f in files:
        try:
            text.append(f.read_text(encoding="utf-8", errors="replace"))
            used += 1
        except OSError:
            continue
    return "\n".join(text), used


def main(targets):
    corpora = []
    for spec in targets:
        label, _, target = spec.partition("=")
        text, files = load(target)
        words = len(text.split())
        if not words:
            print(f"BROKEN: {label} read {files} files and {words} words", file=sys.stderr)
            return 2
        corpora.append((label, text, words, files))

    head = "".join(f"{c[0]:>22}" for c in corpora)
    print(f"{'check':<24}{head}")
    for label, _, words, files in corpora:
        pass
    print("-" * (24 + 22 * len(corpora)))

    for name, pattern in CHECKS:
        cells = ""
        for _, text, words, _ in corpora:
            n = len(pattern.findall(text))
            cells += f"{n:>8} {n / words * 1000:>11.2f}/k"
        print(f"{name:<24}{cells}")

    print("-" * (24 + 22 * len(corpora)))
    for label, _, words, files in corpora:
        print(f"  {label}: {files} files, {words:,} words")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
