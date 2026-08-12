# Unsteered Gemini sample — Naturalizer run 2026-08-12

Four docs, 3,418 words (05/06 not collected).

## Signal checks (report vs Tom LJ baseline)

Pooled: no check convicted under "above range + min 3 hits."
- §7 AI vocab: 3 hits, 0.88/1k (control 0.64) — within range, upper half
- §8 copula dodge: 3 hits, 0.88/1k — within range, upper half
- Filler, hedge, hyphen, signpost, aphorism: zero
- Curly quotes: 8 hits, 2.34/1k — within range

Unsteered Gemini is slightly louder than steered USAGE (which was zero on the six),
but not a clean separator from Tom's distribution.

## Constraints (machine-draft on pooled text)

16 em/en dashes — hard fails. Dash constraint works; signal catalogue barely does.

## Cluster grid (after --machine-glob fix, commit c024c45)

```
python3 validate_cluster.py \
  --machine samples/unsteered-gemini \
  --machine-glob '0[1-6]-*.txt'
```

| window | K | Tom | Gemini |
|--------|---|-----|--------|
| 100–150 | 3 | 0/105 | 1/4 (03-wifi) |
| 200 | 3 | 2/105 | 1/4 |
| 300 | 3 | 6/105 | 1/4 |
| any | 4–5 | 0/105 | 0/4 |

One of four files clustering is a first separation signal, not a detector.
Do not settle quarantine lists on four files / 3.4k words.

## Provenance

Generated via Gemini from PROMPTS-to-paste.txt (unsteered protocol).
Do not pass through humanizer before scoring.
