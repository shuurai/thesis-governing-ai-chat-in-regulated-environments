#!/usr/bin/env bash
# Build the thesis from Markdown with Pandoc.
#
#   tools/build.sh                 draft PDF  -> dist/thesis-draft.pdf
#   tools/build.sh --final         final PDF  -> dist/thesis-final.pdf (fails while markers remain)
#   tools/build.sh --format docx   Word file for reviewers (same content, no LaTeX styling)
#
# Options: --draft | --final | --allow-markers | --format pdf|docx|tex | -o <path>
set -euo pipefail
cd "$(dirname "$0")/.."

MODE=draft
FORMAT=pdf
ALLOW=false
OUT=""

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --draft) MODE=draft ;;
    --final) MODE=final ;;
    --allow-markers) ALLOW=true ;;
    --format) FORMAT="$2"; shift ;;
    -o) OUT="$2"; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown option: $1" >&2; usage 2 ;;
  esac
  shift
done

if ! command -v pandoc >/dev/null 2>&1; then
  echo "pandoc not found. macOS: 'brew install pandoc' and 'brew install --cask basictex (see README)'. See README." >&2
  exit 1
fi

mkdir -p build dist
[[ -n "$OUT" ]] || OUT="dist/thesis-${MODE}.${FORMAT}"

# ---- Build stamp: ties every PDF to the exact commit it was built from
REV=$(git describe --tags --always --dirty 2>/dev/null || echo "uncommitted")
DATE=$(date -u +%Y-%m-%d)
STAMP="${MODE} \\textperiodcentered{} ${REV} \\textperiodcentered{} built ${DATE}"
{
  echo "\\newcommand{\\thesisbuild}{${STAMP}}"
  echo "\\newif\\ifthesisdraft"
  if [[ "$MODE" == "draft" ]]; then echo "\\thesisdrafttrue"; else echo "\\thesisdraftfalse"; fi
} > build/buildinfo.tex

# ---- Inputs: chapters in file-name order, then appendices
printf '```{=latex}\n\\appendix\n```\n' > build/appendix-start.md
# A blank separator goes between files, so a chapter that does not end in a
# newline cannot swallow the next chapter's heading.
printf '\n' > build/sep.md
INPUTS=(thesis/metadata.yaml)
for f in thesis/chapters/*.md; do INPUTS+=("$f" build/sep.md); done
if compgen -G "thesis/appendices/*.md" >/dev/null; then
  INPUTS+=(build/appendix-start.md)
  for f in thesis/appendices/*.md; do INPUTS+=("$f" build/sep.md); done
fi

# ---- Citations: --citeproc on pandoc >= 2.11, pandoc-citeproc filter before that
PV=$(pandoc --version | head -1 | awk '{print $2}')
IFS=. read -r PMAJ PMIN _ <<<"$PV"
CITE=()
if (( PMAJ > 2 || (PMAJ == 2 && PMIN >= 11) )); then
  CITE=(--citeproc)
elif command -v pandoc-citeproc >/dev/null 2>&1; then
  CITE=(--filter pandoc-citeproc)
else
  echo "warning: pandoc $PV has no citeproc; citations will appear as [@keys]. Upgrade pandoc." >&2
fi

ARGS=(
  --from markdown+raw_tex+fenced_divs+bracketed_spans
  --lua-filter tools/filters/thesis.lua
  --metadata "mode=${MODE}"
  --metadata "date=${DATE}"
  --resource-path ".:thesis:thesis/figures"
  ${CITE[@]+"${CITE[@]}"}
)
[[ "$ALLOW" == true ]] && ARGS+=(--metadata "allow-markers=true")
# The author's full name is not kept in the repository: set THESIS_AUTHOR to put it on the
# title page and in the PDF metadata (on GitHub, a repository secret of the same name).
[[ -n "${THESIS_AUTHOR:-}" ]] && ARGS+=(--metadata "author=${THESIS_AUTHOR}")

case "$FORMAT" in
  pdf|tex)
    ENGINE=xelatex
    command -v xelatex >/dev/null 2>&1 || ENGINE=lualatex
    ARGS+=(
      --pdf-engine "$ENGINE"
      --top-level-division=chapter
      --include-in-header build/buildinfo.tex
      --include-in-header tools/latex/header.tex
    )
    [[ "$FORMAT" == tex ]] && ARGS+=(--standalone)
    ;;
  docx) ;;
  *) echo "unsupported format: $FORMAT" >&2; exit 2 ;;
esac

echo "pandoc $PV -> $OUT ($MODE)"
pandoc "${ARGS[@]}" "${INPUTS[@]}" -o "$OUT"
echo "built $OUT"
