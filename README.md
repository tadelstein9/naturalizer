# Naturalizer

Detectors for machine-written prose fire against zero: every hit is a tell, whoever wrote
it. Run one against your own published work and see what happens.

Here is what happened. Eight countable checks, quoted from `blader/humanizer` section by
section, run over 105 articles one writer published in *Linux Journal* between 2003 and
2005, 143,189 words, the last of them seventeen years before ChatGPT. Then the same eight
over machine prose.

**Six of the eight scored higher on the human.** Ninety-two instances of the AI-vocabulary
list in the human's writing and none in the machine's.

This is the harness built afterwards. It keeps the half of that catalogue that works,
scores the other half against the writer's own measured rates instead of against zero, and
refuses to say a document was written by a machine, because nothing it measures supports
that sentence.

## Running it

Python 3, no dependencies.

```
git clone https://github.com/tadelstein9/naturalizer
cd naturalizer

python3 constraints.py DRAFT.md
python3 report.py DRAFT.md --baseline baselines/tom-linux-journal.json
python3 cluster.py DRAFT.md
```

The shipped baselines measure one writer. They are there so the tool runs out of the box
and so the numbers below can be checked, not because anyone else should be scored against
them. Build your own from your own published work:

```
python3 build_baseline.py ~/my-published-writing --label me --ext .txt
python3 report.py DRAFT.md --baseline baselines/me.json
```

`vendor/eight_checks.py` carries the word lists. If you already run `prose-audit`, its copy
is used instead, so the two tools cannot drift apart on one machine.

## What is here

| file | job |
|---|---|
| `checks.py` | the check registry. Imports `eight_checks.py`; it does not restate the word lists |
| `build_baseline.py` | walk a control corpus, write a baseline JSON |
| `report.py` | score one draft against a baseline |
| `selftest.py` | leave-one-out: how often the rule accuses the author's own prose |
| `constraints.py` | the rules that need no baseline, pass or fail with line numbers |
| `cluster.py` | K different checks inside W words |
| `validate_cluster.py` | the grid: control flagged against machine flagged, at every K and W |
| `baselines/tom-linux-journal.json` | 105 files, 143,189 words |

## Running it

```
python3 build_baseline.py ~/Voice-corpus/tom-own-prose/linux-journal \
        --label tom-linux-journal --ext .txt \
        --compare 'machine-USAGE=~/Skills/eos/docs/USAGE-*.md'

python3 report.py DRAFT.md --baseline baselines/tom-linux-journal.json

python3 selftest.py ~/Voice-corpus/tom-own-prose/linux-journal --ext .txt --strict
```

## One counter, not three

`checks.py` imports `~/.claude/skills/prose-audit/scripts/eight_checks.py` and reads its
`CHECKS` list. Override the path with `NATURALIZER_EIGHT_CHECKS`. Nothing here copies a
word list, because there are already four identical copies of that file on this machine
and a second, different counter beside it: `prose-audit/scripts/count.py` carries
Strunk's padding list (*"owing to the fact that"*), `eight_checks.py` carries humanizer's
§23 (*"in order to"*). Both are called filler and they share no strings. A third
implementation would produce a third answer.

## What a baseline holds

Per check, across the control files: the pooled rate, the per-file mean and sample
standard deviation, the median, the 90th and 95th percentiles, the maximum, the share of
files that never hit the check, and every per-file rate. The rates are kept so a report
can rank a draft against the real distribution rather than a summary of it.

## Two harnesses agreed, then became one

Grok built its own step-1 harness the same afternoon, at
`~/Projects/naturalizer/baseline_harness.py`. Every number matched: the eight pooled
rates, §7's mean of 0.60 with a standard deviation of 0.82 and a maximum of 3.34, the
22.32 curly-quote outlier, and its 47.6% hit rate against this one's 52.4% of files at
zero. Both imported `eight_checks.py` instead of restating the lists, which is why they
could agree.

Its distribution table was the better display and is now `print_distribution` here; its
side-by-side corpus view is `--compare`. That harness has been deleted, so there is one
program again. Two implementations agreeing is worth knowing once and not worth
maintaining twice.

## The distributions mostly do not support a z-score

Built against the Linux Journal corpus:

| check | pooled/1k | mean/1k | sd | p95/1k | files at zero | distribution |
|---|---|---|---|---|---|---|
| AI vocabulary §7 | 0.64 | 0.60 | 0.82 | 2.44 | 52% | usable |
| copula avoidance §8 | 0.17 | 0.15 | 0.38 | 1.00 | 84% | sparse |
| filler phrases §23 | 0.13 | 0.13 | 0.33 | 0.68 | 84% | sparse |
| stacked hedging §24 | 0.13 | 0.10 | 0.27 | 0.70 | 86% | sparse |
| hyphenated pairs §26 | 0.16 | 0.14 | 0.31 | 0.71 | 82% | sparse |
| signposting §28 | 0.01 | 0.01 | 0.10 | 0.00 | 99% | sparse |
| aphorism formulas §32 | 0.00 | 0.00 | 0.00 | 0.00 | 100% | sparse |
| curly quotes §18 | 0.54 | 0.64 | 2.58 | 3.31 | 88% | sparse |

The pooled column reproduces the 2026-08-10 measurement exactly, which is the harness
agreeing with the run it was built from.

Seven of the eight are spikes at zero: four files in five never hit the check at all. A
mean and a sigma computed on that shape are arithmetic without description, so
`build_baseline.py` marks the distribution unusable and `report.py` prints no z for it.
Percentile rank against the stored rates carries those checks instead — it assumes
nothing about the shape.

## The flagging rule, and what it costs

A finding needs both gates: a rate above the top of the author's range, and at least
`--min-hits` raw hits. The second gate exists because one instance in four hundred words
is 2.5/1k and means nothing.

Leave-one-out over the 105 files, each scored against a baseline built from the other
104:

| rule | files accused of writing like a machine |
|---|---|
| above the 95th percentile, min-hits 3 | 11 of 105 (10%) |
| above the 95th percentile, min-hits 5 | 7 of 105 (7%) |
| above the corpus maximum, min-hits 3 | 2 of 105 (2%) |

The p95 rule cannot do better than about this. A 95th percentile flags five per cent of
files per check by construction, and eight checks each flagging their own top five per
cent unite to roughly ten. Raising `--min-hits` trims the short files and then stops
paying. Only the above-maximum rule, or a cluster requirement, gets below it.

The instrument still fires: a 124-word probe stuffed with §7 vocabulary reads 185.48/1k,
z +226, above the corpus maximum on six checks. The zeros above are real zeros.

## The constraint pack

Build step 2. A constraint is a line someone drew, so it reports pass or fail with a
location and no percentile beside it.

| rule | level |
|---|---|
| §14 em dashes, en dashes, spaced double hyphens | hard |
| §18 emoji | hard |
| §19 curly quotation marks | hard |
| §16 inline-header list items | structural |
| §17 title case in headings | structural |
| §15 boldface | reported, no verdict |

§15 is not a constraint. Overuse is a rate, a rate needs a control, and the control is
plain text that cannot hold markdown. It prints its count and says so. Curly apostrophes
are counted apart from §19 for the same reason in miniature: every editor curls a
contraction, and `’` between two letters is not the same character as `”` around a
sentence.

Code is excluded before anything is counted — fenced blocks, indented blocks, inline
spans. A `--min-hits` in a shell line is not a dash violation, and a technical draft is
mostly shell lines. Exit status is 1 on a hard violation, so `grok-audit.sh` can gate on
it.

### Whose rule is it

Run over the 105 Linux Journal files, the pack fails the author's own published prose:

| profile | files breaking a hard rule |
|---|---|
| `machine-draft` (all rules) | 15 of 105 (14%) |
| `author-prose` (§19 and §17 demoted) | 11 of 105 (10%) |

The remaining 10% is the dash rule: 21 em dashes and 10 spaced double hyphens got past a
copy desk that ran the corpus at 0.15/1k. The same author's unedited prose runs 3.8, so
on his own narrative the rule would fail nearly every file. That is not a defect in the
counting. It is the rule belonging to the machine's draft and not to him, which is what
the profiles and humanizer's own Voice Calibration exception (`--allow-dashes`) are for.

## The cluster counter, and what it found

Build step 4. A cluster is K *different* checks inside a window of W words. Different is
the load-bearing word: three hits of one check is a writer with a habit, and the control
corpus is full of those.

It works. The 124-word probe returns one cluster holding seven distinct checks.

It also settles the false-positive question. Control files holding at least one cluster,
signals only:

| window | checks | control flagged | machine flagged |
|---|---|---|---|
| 100 | 3 | 0 of 105 | 0 of 5 |
| 150 | 3 | 0 of 105 | 0 of 5 |
| 200 | 3 | 2 of 105 (2%) | 0 of 5 |
| 200 | 4 | 0 of 105 | 0 of 5 |
| 300 | 3 | 6 of 105 (6%) | 0 of 5 |

The left column is the win: clustering takes the author's own prose to zero, where no
single-check threshold got below about ten per cent.

The right column is the problem. **The machine sample never clusters, because it never
fires anything.** With code excluded, all five files return zero signal hits between
them:

| file | words | signal hits |
|---|---|---|
| USAGE-american-usage.md | 734 | 0 |
| USAGE-concision.md | 616 | 0 |
| USAGE-prose-audit.md | 423 | 0 |
| USAGE-quote-check.md | 727 | 0 |
| USAGE-session-writeup.md | 1,046 | 0 |

So the combining rule is not the bottleneck. The word lists are. Eight checks quoted
from humanizer's own catalogue of machine tells find nothing in 3,546 words of machine
prose, and the six curly quotes counted on 2026-08-10 turn out to sit inside indented
examples, which is markup rather than writing.

One caveat against reading that as proof: those five documents were written under an
author's own prose rules, which forbid most of this vocabulary by name. They are machine
prose that was steered. A neutral sample — a model writing unconstrained — is what item
C in the proposal asks for, and until it exists neither the quarantine nor the kill list
can be settled.

## Quarantine

Six checks scored higher on the author's published prose than on the machine sample on
2026-08-10. They count and they print. They may not convict, and `report.py` labels them
in every table. A 4,529-word machine sample is too thin to retire a check permanently;
the kill list waits for a larger one.

## mood-lint — does the prose modulate, or sit flat?

```
scripts/mood-lint FILE
scripts/mood-lint --windows FILE
```

The same argument as the rest of this repository, pointed at atmosphere.
A writer asked to judge machine prose says the mood does not fit the
scene. Measured, the fault is usually not a wrong mood. It is no weather:
a clerk facing a deadline and a county losing its revenue arrive at the
same emotional altitude, because the prose never changes altitude.

mood-lint walks the text in 250-word windows, takes each window's mean
valence from the Warriner norms, and asks how far those means move. It
never asks whether a window is correct. Valence SD across windows,
measured 2026-08-20:

| | |
|---|---|
| Douglass, *Narrative* | 0.267 |
| Joyce, *Dubliners* | 0.217 |
| Twain, *Huckleberry Finn* | 0.213 |
| Austen, *Pride and Prejudice* | 0.211 |
| Dickens, *Great Expectations* | 0.209 |
| Thoreau, *Walden* | 0.206 |
| one author's journalism, 137k words | 0.163 |
| a finished novel by the same author | 0.153 |
| machine analysis, 6.8k words | 0.105 |

Six writers, two centuries, four genres, inside a hair of each other.

### A chapter cannot be judged

Twelve chapters of one finished novel — six revisions, beta readers,
done — ran from 0.073 to 0.179 while the whole book ran 0.153. A verdict
therefore needs 100 windows, about 25,000 words. Below that the figure
prints and no judgment is made. Compare whole works, or compare a
chapter only against the same writer's other chapters.

### What it will not do

It will not tell you what mood a page should have had. That judgment
belongs to whoever knows the scene, and no counter will ever reach it.
The program can tell you a page has no weather. What weather it needed is
yours.

### The norms

`data/valence-arousal.tsv`, 13,915 lemmas. From Warriner, A.B.,
Kuperman, V., & Brysbaert, M. (2013). Norms of valence, arousal, and
dominance for 13,915 English lemmas. *Behavior Research Methods*, 45(4),
1191-1207. Cite the paper when you report a figure that came out of it.
`data/rebuild-valence-arousal.sh` regenerates the file from the source
release.

```
python3 tests/test-mood-lint.py
```

## The canon as a second control

The argument of this repository is that a check firing against zero says
nothing, because the author fires too. That was measured against one
living writer. Six more now sit beside him, and they were not chosen for
convenience: they are the writers people name when they name good English
prose.

`baselines/canon-six-writers.json`, and one apiece for each writer. 237
chapters, 638,056 words, two centuries, four genres — Austen, Twain,
Dickens, Thoreau, Douglass, Joyce, split by chapter so every check has a
distribution rather than a single number.

Pooled rate per 1,000 words:

| check | canon | Linux Journal | Substack | machine |
|---|---|---|---|---|
| AI vocabulary §7 | 0.18 | 0.64 | **1.01** | 0.88 |
| copula avoidance §8 | 0.01 | 0.17 | 0.11 | **0.88** |
| filler phrases §23 | 0.04 | **0.13** | 0.03 | 0.00 |
| stacked hedging §24 | 0.13 | **0.13** | 0.02 | 0.00 |
| hyphenated pairs §26 | 0.01 | **0.16** | 0.00 | 0.00 |
| signposting §28 | 0.00 | 0.01 | 0.00 | 0.00 |
| aphorism formulas §32 | 0.00 | 0.00 | 0.00 | 0.00 |

One check of seven separates a machine from a person in the direction
anyone expects: copula avoidance, 0.88 against the canon's 0.01. Three
run backwards — the living author scores above the machine on AI
vocabulary, filler phrases, stacked hedging and hyphenated pairs. Two
never fire at all: **signposting does not occur once in 638,056 words of
canonical English prose**, and neither does an aphorism formula.

That is the same result this repository found against one writer,
reproduced against six who have been read for two hundred years. A word
list pointed at zero is not measuring what it claims to measure.

The machine control here is thin — 3,418 words across four files — and it
deserves a larger one. The canon baselines do not depend on it: the
backwards checks run backwards against the canon alone.

### Building your own

```
python3 build_baseline.py --label yourname --ext .txt path/to/your/corpus
```

Split long works so each check gets a spread. A single novel is one file
and one number; the same novel by chapter is sixty files and a
distribution, and the distribution is what tells you whether a draft's
rate is unusual.
