#!/usr/bin/env python3
"""The check registry Naturalizer scores against.

There is one counter, not three. The word lists live in `eight_checks.py`, which
quotes humanizer v2.9.1 section by section, and this module imports that file
rather than restating it. If a list has to change, it changes there and every
tool that counts changes with it.

`prose-audit/scripts/count.py` is a separate instrument with a separate job — the
Strunk padding and latinate lists. It is deliberately not merged in here: the two
mean different things by "filler" and averaging them would produce a number that
answers no question.
"""

import importlib.util
import os
from pathlib import Path

EIGHT_CHECKS_PATH = Path(
    os.environ.get(
        "NATURALIZER_EIGHT_CHECKS",
        Path.home() / ".claude/skills/prose-audit/scripts/eight_checks.py",
    )
).expanduser()


def _load_eight_checks():
    if not EIGHT_CHECKS_PATH.is_file():
        raise SystemExit(
            f"cannot find eight_checks.py at {EIGHT_CHECKS_PATH}\n"
            "set NATURALIZER_EIGHT_CHECKS to its path"
        )
    spec = importlib.util.spec_from_file_location("eight_checks", EIGHT_CHECKS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_eight = _load_eight_checks()

# (name, compiled pattern). Names carry the humanizer section number so every row
# in a report traces back to their definition rather than to ours.
CHECKS = [(name.strip(), pattern) for name, pattern in _eight.CHECKS]

CHECK_NAMES = [name for name, _ in CHECKS]

# The six that scored higher on Tom's published prose than on the machine sample
# (2026-08-10, 143,189 words against 4,529). They still count and still print;
# they may not convict. A larger machine sample decides whether they are rebuilt
# or dropped — 4,529 words is too thin to kill a check permanently.
QUARANTINED = {
    "AI vocabulary   §7",
    "copula avoidance §8",
    "filler phrases  §23",
    "stacked hedging §24",
    "hyphenated pairs §26",
    "signposting     §28",
}

SOURCE = str(EIGHT_CHECKS_PATH)


def count_text(text):
    """Raw hit counts per check for one string."""
    return {name: len(pattern.findall(text)) for name, pattern in CHECKS}


def words_in(text):
    return len(text.split())
