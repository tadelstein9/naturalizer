#!/usr/bin/env python3
"""Tests for mood-lint. Run: python3 tests/test-mood-lint.py

mood-lint needs the Warriner norms. Without them these tests skip rather
than fail — see data/fetch-valence-arousal.sh.
"""
import importlib.machinery
import importlib.util
import os
import statistics
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_loader(
    "moodlint",
    importlib.machinery.SourceFileLoader(
        "moodlint", os.path.join(HERE, "..", "scripts", "mood-lint")),
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

pass_n = fail_n = 0


def ok(name, got, want):
    global pass_n, fail_n
    if got == want:
        pass_n += 1
        print(f"  ok    {name}")
    else:
        fail_n += 1
        print(f"  FAIL  {name}\n        got  {got!r}\n        want {want!r}")


print("prose extraction")
with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
    fh.write("# A heading\n\n")
    fh.write("The clerk opened the drawer.\n")
    fh.write('<div class="scene-break"></div>\n')
    fh.write("| a | table |\n")
    fh.write("https://example.com/link\n")
    fh.write("```\ncode block here\n```\n")
    fh.write("Rain came down the window.\n")
    path = fh.name
try:
    text = m.prose(path)
    ok("keeps the sentences", "clerk opened" in text and "Rain came" in text, True)
    ok("drops the heading", "A heading" in text, False)
    ok("drops markup", "scene-break" in text, False)
    ok("drops the table", "table" in text, False)
    ok("drops the url", "example.com" in text, False)
    ok("drops the code block", "code block here" in text, False)
finally:
    os.remove(path)

table = m.norms()
if not table:
    print("\nthe Warriner norms are not fetched — skipping the measurement tests.")
    print("  bash data/fetch-valence-arousal.sh")
else:
    print(f"\nnorms loaded ({len(table):,} lemmas)")
    ok("known warm word", table.get("joy", (0, 0))[0] > 7.0, True)
    ok("known cold word", table.get("murder", (9, 0))[0] < 3.0, True)

    print("\nwindows and modulation")
    warm = "The garden was full of light and laughter and gentle music. " * 40
    cold = "The prisoner faced hunger and terror and the cruelty of the guards. " * 40
    flat = "The clerk opened the drawer and filed the paper in the folder. " * 250

    wins, total = m.windows(warm + cold, table, 250)
    vs = [w[1] for w in wins]
    ok("a text that swings has spread", statistics.stdev(vs) > 0.3, True)

    wins2, _ = m.windows(flat, table, 250)
    vs2 = [w[1] for w in wins2]
    ok("a text that repeats has none", statistics.stdev(vs2) < 0.05, True)
    ok("windows are counted", len(wins2) >= 10, True)
    ok("warm reads warmer than cold",
       statistics.mean(m.windows(warm, table, 250)[0][0][1:2]) >
       statistics.mean(m.windows(cold, table, 250)[0][0][1:2]), True)

print("\nrefuses to judge a short text")
ok("MIN_WINDOWS guards a chapter", m.MIN_WINDOWS >= 100, True)

print(f"\n{pass_n} passed, {fail_n} failed")
raise SystemExit(1 if fail_n else 0)
