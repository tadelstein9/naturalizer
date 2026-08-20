#!/usr/bin/env bash
#
# fetch-valence-arousal.sh — get the affective norms mood-lint reads.
#
# Warriner, A.B., Kuperman, V., & Brysbaert, M. (2013). Norms of valence,
# arousal, and dominance for 13,915 English lemmas. Behavior Research
# Methods, 45(4), 1191-1207. https://doi.org/10.3758/s13428-012-0314-x
#
# The norms are not redistributed here. They belong to their authors and
# this fetches them from the archive the research community maintains.
# Cite the paper wherever you report a figure that came out of them.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$HERE/valence-arousal.tsv"
SRC="https://raw.githubusercontent.com/JULIELab/XANEW/master/Ratings_Warriner_et_al.csv"

echo "fetching the Warriner norms ..."
tmp="$(mktemp)"
curl -sSL --max-time 120 "$SRC" -o "$tmp"

python3 - "$tmp" "$OUT" <<'PY'
import csv, sys
src, out = sys.argv[1], sys.argv[2]
n = 0
with open(src, encoding="utf-8", errors="ignore") as fh, open(out, "w", encoding="utf-8") as w:
    w.write("# Warriner, Kuperman & Brysbaert (2013), Behavior Research Methods 45(4), 1191-1207\n")
    w.write("# Valence and arousal, 1-9. Fetched by fetch-valence-arousal.sh\n")
    w.write("# word\tvalence\tarousal\n")
    for row in csv.DictReader(fh):
        try:
            w.write(f"{row['Word'].lower()}\t{float(row['V.Mean.Sum']):.2f}\t{float(row['A.Mean.Sum']):.2f}\n")
            n += 1
        except (ValueError, KeyError):
            pass
print(f"wrote {n:,} lemmas to {out}")
PY
rm -f "$tmp"
