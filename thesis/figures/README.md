# Figures

Your own diagrams and charts. Prefer vector formats (PDF or SVG exported to PDF) so they stay sharp in print; PNG at 300 dpi otherwise.

Reference a figure from a chapter:

```markdown
![Edge ↔ Backend ↔ LLM data flow.](thesis/figures/architecture.pdf){#fig:architecture width=100%}
```

Keep the editable source next to the export (for example `architecture.drawio` beside `architecture.pdf`) so the history shows how each figure developed.

Planned:

- `architecture.*` — Edge ↔ Backend ↔ LLM data flow (Chapter 4)
- `threshold-knee.*` — safety violation rate vs. quality per tier (Experiment C)
