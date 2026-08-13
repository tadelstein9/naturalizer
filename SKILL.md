---
name: naturalizer
description: >
  Score a draft against the author's own measured rates instead of against zero, and check
  it for the mechanical rules that need no measurement at all. Use when someone asks whether
  a document reads like a machine wrote it, when a detector has flagged prose and the flag
  has to be judged, or before a machine-drafted chapter goes to a reader. Runs bundled
  counters so the same text always returns the same figures. It reports constraint breaks,
  rates beside a control, and clusters; it never rewrites the author's prose, and it never
  says a document was written by a machine.
license: Apache-2.0
metadata:
  author: Tom Adelstein
  version: "0.1.0"
---

# Naturalizer — measured against the writer, not against zero

Run the programs. Report what they return. Do not rewrite the draft, and do not
count by hand.

Humanizer's defect is not its word lists. It is that the lists fire against zero:
every hit is called an AI tell, whoever wrote it. Measured against 143,189 words
of one author's published prose, six of its eight countable checks scored *higher*
on the human than on the machine. This skill keeps the useful halves and adds the
control.

## What it will not do

- **It will not say a document was written by a machine.** No run of these
  programs supports that sentence. Say what fired, at what rate, against whose
  baseline.
- **It will not rewrite the author's prose.** Findings go to the writer; the
  writer writes the sentences.
- **It will not convict on a quarantined check.** Six checks scored backwards on
  the only paired measurement available. They count, they print, they carry the
  label, and they stop there.

## Three outputs, in this order

### 1. Constraints — rules, not evidence

```
python3 constraints.py DRAFT.md
python3 constraints.py DRAFT.md --profile author-prose
python3 constraints.py DRAFT.md --allow-dashes
python3 constraints.py DRAFT.md --json
```

Em dashes and en dashes (§14), emoji (§18) and curly quotation marks (§19) as
hard failures with line and column. Inline-header list items (§16) and title case
in headings (§17) as structural. Boldface (§15) prints its count and no verdict,
because overuse is a rate and a plain-text control cannot hold markdown.

Code is excluded before counting: fenced blocks, indented blocks, inline spans.
Exit status is 1 when a hard rule breaks, so a pipeline can gate on it.

**Pick the profile by whose rules apply.** `machine-draft` (default) enforces
everything and is right for a model's draft. `author-prose` demotes §19 and §17,
because a curly quote in a published article is a copy desk's decision. Run over
one author's 105 published files, the default fails 15 of them and `author-prose`
fails 11 — and what remains is the dash ban, which his unedited prose breaks on
nearly every page. `--allow-dashes` waives it, which is humanizer's own Voice
Calibration exception.

### 2. Signals — rates beside a control

```
python3 report.py DRAFT.md --baseline baselines/tom-linux-journal.json
python3 report.py DRAFT.md --baseline baselines/tom-substack.json --min-hits 5
```

Each check prints the draft's rate, the control's rate, the draft's percentile in
the control's own distribution, a z where one is meaningful, and a verdict.

A finding needs two things at once: a rate above the top of the author's range,
and enough raw hits that the rate is not an artifact of a short draft. One
instance in four hundred words is 2.5 per thousand and means nothing.

**Match the baseline to the genre or the numbers lie.** The same author runs 0.54
curly quotes per thousand in a magazine and 14.61 on Substack, whose composer
curls everything. Scored against the wrong control, every post he has ever
published reads at the 98th percentile on that check alone.

### 3. Clusters — several different tells, close together

```
python3 cluster.py DRAFT.md
python3 cluster.py DRAFT.md --window 150 --min-checks 3
python3 cluster.py DRAFT.md --include-constraints
```

K *different* checks inside W words. Different is load-bearing: three hits of one
check is a writer with a habit, and a published corpus is full of those.

This is the one rule that clears the false-positive floor. A 95th percentile flags
five per cent of files per check by construction, so eight checks unite to about
ten per cent of the author's own writing. Clustering at K=3, W=100 takes the same
corpus to zero.

## Building a baseline

```
python3 build_baseline.py CORPUS_DIR --label NAME --ext .txt
python3 build_baseline.py CORPUS_DIR --label NAME --compare 'machine=DIR/*.md'
```

Writes `baselines/NAME.json`: pooled rate, per-file mean and standard deviation,
minimum, quartiles, p90, p95, maximum, the share of files that never hit the
check, and every per-file rate.

**Read the state column before trusting a z.** Most of these distributions are
spikes at zero — 84% of the control files never hit copula avoidance, 99% never
hit signposting — and a mean over a column of zeros describes nothing. Those
checks print `sparse, no z` and are ranked by percentile instead.

## Checking the instrument

```
python3 selftest.py CORPUS_DIR --ext .txt --strict
python3 validate_cluster.py --machine SAMPLES_DIR --machine-glob '0[1-6]-*.txt'
```

`selftest.py` scores every control file against a baseline built from the others,
so nothing is graded against itself. The author's own prose is the negative
control: anything flagged is a false positive by definition. Run before changing
a threshold, and report what the change cost.

`validate_cluster.py` runs the K and W grid over a control corpus and a machine
corpus together. A rule is only interesting where the control column is near zero
and the machine column is not.

## What the measurements say so far

- Six checks are quarantined. On 143,189 words of published prose against 4,529
  words of machine prose, every one scored higher on the human.
- Unsteered machine prose does not rescue them. Four documents, 3,418 words, from
  a model given no instruction about sounding human: filler, hedging, hyphenated
  pairs and signposting all still zero, while the author's corpus carries all
  four.
- The em dash is the one check with real separation: 0.15 per thousand in the
  author's edited corpus against 2.42 to 7.19 across the machine samples.
- The machine samples are small. Nothing about the kill list should be settled on
  them.

## Companions

`prose-audit` counts a different set and stays the engine for "how many".
`concision` and `strunk-and-white` read the draft. This one asks a narrower
question: how does this compare to what this writer actually publishes, and does
it break a rule someone drew.

Written by **Tom Adelstein**. Apache-2.0. Word lists quoted from
`blader/humanizer` v2.9.1, MIT, section by section.
