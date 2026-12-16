# Authorship, provenance and AI use

This repository is meant to show, publicly and verifiably, how this thesis was written and when.

## What serves as evidence

| Evidence | How it is produced | How anyone can check it |
|---|---|---|
| Commit history | Small, frequent commits of the chapter sources | `git log --stat -- thesis/chapters/` |
| Signed commits and tags | Commits and milestone tags signed with the author's key | GitHub shows *Verified*; `git verify-tag v0.1-outline` |
| Server-side timestamps | GitHub records each push and release independently of the author's clock | Repository activity, release dates |
| Release fingerprints | CI publishes `SHA256SUMS.txt` beside every release | `sha256sum -c SHA256SUMS.txt` |
| Build stamp | Each PDF page footer names the tag/commit and build date | Compare the footer with the tag |
| *Optional* independent timestamp | `ots stamp SHA256SUMS.txt` (OpenTimestamps) anchors a release hash in the Bitcoin chain | `ots verify SHA256SUMS.txt.ots` |

### Turn on signing (once)

```sh
# SSH signing, using the key you already push with
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

Then add the same public key on GitHub under *Settings → SSH and GPG keys* as a **Signing key**.

### Habits that make the record convincing

- Commit as you write (at least once per writing session) rather than in large drops.
- Write the commit message about the thinking: "Ch. 7: argue tier thresholds instead of a single pass mark".
- Never rewrite published history (`git push --force` on `main`). Correct with new commits.

## AI-use disclosure

Kept current as the thesis develops. Check your institution's rules on AI assistance and cite them here.

| Date | Tool | Used for | Not used for |
|---|---|---|---|
| 2026-12-07 | AI assistant (LLM) | The chapter outline in `thesis/chapters/` (shown in *guide* blocks) and the draft abstract (marked for rewriting) | Thesis prose outside guide blocks |
| 2026-12-07 | Claude (Anthropic) | Repository scaffolding and build tooling (`tools/`, CI) | Thesis prose |
| 2026-12-07 | — | The AI-assisted draft abstract was replaced by the author's own abstract (commit `88b69af`) | — |
| 2026-12-07 | Claude (Anthropic) | A draft of Chapter 1 (Introduction), written from the author's abstract and kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-07 | Claude (Anthropic) | A draft of Chapter 2 (Background and Related Work) and 19 references, each checked against its source; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 3 (Problem Statement and Research Questions), written from the author's Chapters 1 and 2; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | Revised the guide outlines of Chapters 4–14 to match the author's Chapters 1–3 (outlines only, no thesis prose) | Thesis prose |
| 2026-12-09 | Claude (Anthropic) | Proposed the success criteria for H1–H4 (Chapter 3, *Success criteria*); reviewed and confirmed by the author before commit | The decision to adopt them |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 4 (Architecture), written from the author's Chapters 1–3 and the author's implementation work; kept in guide blocks for the author to rewrite | Final thesis prose; the design itself |
| 2026-12-09 | Claude (Anthropic) | Figures 4.1 and 4.2 drawn in TikZ to the author's design and review (`thesis/figures/`) | The design shown |
| 2026-12-09 | Claude (Anthropic) | Wording for the two-contexts decision (edge and services context) in Chapters 1, 3 and 4, including P8 and R10, to the author's decision; figures updated | The decision itself; review of the wording is the author's |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 5 (PII Governance), written from the author's Chapters 1–4, with six references checked against their sources; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 6 (Memory and Context Management), written from the author's Chapters 1–5; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 7 (Output Governance), written from the author's Chapters 1–6; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 8 (Auditability and Compliance Evidence), written from the author's Chapters 1–7; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 9 (Case Applications), written from the author's Chapters 1–8; kept in guide blocks for the author to rewrite | Final thesis prose; the account of the product and of the author's experience |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 10 (methods only; results left for the experiments), the experiment plan in `docs/experiments-plan.md` and `.env.example` | Results; final thesis prose |
| 2026-12-07 | AI assistant (LLM) | A sourced draft of one paragraph in Chapter 1 (the two ways the compliance tension ends), plus four bibliography entries, for the author to rewrite | The rest of the thesis |
| 2026-12-10 to 2026-12-16 | Claude (Anthropic) | The experiment code in `experiments/` (toolkit, data generation, runners and analyses for Experiments A to E, the second judge, the omission check and the later analyses of Experiment C), written to the author's decisions recorded in `docs/experiments-plan.md`. The author ran every experiment; Claude read the logs and results | The hypotheses, the success criteria and the decisions (D1 to D17), which are the author's; the review of Experiment C's answers, done by the author |
| 2026-12-16 | Claude (Anthropic) | The non-retention test harness (kept with the product, not in this repository) and the public summary of its method and counts in `experiments/f-non-retention/`; the phone test page for Experiment D (`experiments/d-latency/web/`) | Running the tests; the product itself |
| 2026-12-16 | Claude (Anthropic) | Drafts of the results in Chapter 10, with Figures 10.1 and 10.2 and the tables, and drafts of Chapter 11 (Threats to Validity), Chapter 12 (Discussion), Chapter 13 (Future Work) and Chapter 14 (Conclusion), written from the recorded results and the author's Chapters 1 to 9. Placed in guide blocks; the author reviewed them, edited them and removed the guide markers of the parts accepted. Parts of the final text of these chapters therefore originate in AI drafts | The results themselves; the verdicts on H1 to H4, including the decision to report H4 as supported; the acceptance of each passage |
| 2026-12-16 | Claude (Anthropic) | The abstract shortened to about 370 words from the author's longer abstract, with the results paragraphs written from Chapter 10; a paragraph in Chapter 7 on what Experiment C found; rewording of single passages in Chapters 10 and 11 at the author's request | The author's review of each |
| 2026-12-16 | Claude (Anthropic) | A review of the chapters for consistency and for passages that still read like AI drafts, with a description of the author's own writing style drawn from the commit history and proposed rewordings for the author to accept, change or reject (working files, not published) | The final wording, which the author sets |

Guide blocks are removed from the final PDF, and the final build refuses to run while any `[YOU WRITE]` marker remains, so AI-drafted scaffolding cannot pass for finished text by accident. Where the author accepted an AI draft, with or without edits, the commit that removed its guide markers shows what was accepted and when; commits made with AI assistance carry a `Co-Authored-By` line.

## Confidentiality

This repository is **public**. The case study (Chapter 9) draws on the author's work at **The CareVoice Limited** on **CareVoiceOS** and **PATH**. The company has given permission for itself and these products to be named. That permission covers the names, not internal material, so:

- Describe architecture, principles and publicly shareable behaviour. Keep a record of the permission, and check with the company before a release that describes something new about the products.
- No customer, patient or employee data, internal identifiers, credentials, hostnames, internal document names or unreleased plans.
- Put such terms in `.private-terms` (gitignored); `make lint`, the pre-commit hook and CI refuse any file that contains one.
- Keep private working notes outside this repository.
