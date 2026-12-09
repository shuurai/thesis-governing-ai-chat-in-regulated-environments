#!/usr/bin/env bash
# Rebuild the TikZ figures: thesis/figures/<name>.tex -> thesis/figures/<name>.pdf
# The PDFs are committed, so the thesis builds without running this.
# Run it only after editing a figure. Needs the TeX packages pgf and standalone
# (BasicTeX: sudo tlmgr install pgf standalone).
#
#   tools/figures.sh              all figures
#   tools/figures.sh architecture one figure
set -euo pipefail
cd "$(dirname "$0")/../thesis/figures"
ENGINE=xelatex; command -v xelatex >/dev/null 2>&1 || ENGINE=lualatex
OUT=../../build/figures
mkdir -p "$OUT"
if [[ $# -gt 0 ]]; then FILES=("$@"); else FILES=(*.tex); fi
for f in "${FILES[@]}"; do
  name="${f%.tex}"
  [[ "$name" == "style" ]] && continue
  echo "figure: $name"
  if ! "$ENGINE" -interaction=nonstopmode -halt-on-error -output-directory "$OUT" "$name.tex" >"$OUT/$name.out" 2>&1; then
    grep -A6 '^!' "$OUT/$name.out" || tail -20 "$OUT/$name.out"
    exit 1
  fi
  cp "$OUT/$name.pdf" "$name.pdf"
done
echo "done"
