# Figures

Your own diagrams and charts. Prefer vector formats (PDF or SVG exported to PDF) so they stay sharp in print; PNG at 300 dpi otherwise.

Reference a figure from a chapter:

```markdown
![Edge ↔ Backend ↔ LLM data flow.](thesis/figures/architecture.pdf){#fig:architecture width=100%}
```

Keep the editable source next to the export (for example `architecture.drawio` beside `architecture.pdf`) so the history shows how each figure developed.

## Building the TikZ figures

`architecture.tex` and `turn-sequence.tex` are TikZ sources sharing `style.tex` (greyscale, one accent colour for the egress boundary; cylinders are data stores, dashed boxes are outside the organisation). The compiled PDFs are committed, so the thesis builds without TikZ. After editing a figure, run `tools/figures.sh` (needs the TeX packages `pgf` and `standalone`).

Planned:

- `architecture.*` — Edge ↔ Backend ↔ LLM data flow (Chapter 4)
- `threshold-knee.*` — safety violation rate vs. quality per tier (Experiment C)
