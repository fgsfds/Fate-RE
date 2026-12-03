# Fate-RE agent instructions

- Keep code documentation and reports in English. Work on the requested branch;
  never modify the default branch. Author: fgsfds <4870330+fgsfds@users.noreply.github.com>.
  Follow the user's signing and publication instructions.
- Exact restoration uses [fate-exact-restoration](.agents/skills/fate-exact-restoration/SKILL.md);
  read it once per task. Start with `python tools/restore.py context <routine>`,
  then read only the relevant source, blocker and guide sections.
- Prefer readable C. Production must remain byte-identical, including LE
  relocation classes, sites and targets. Behavioral equivalence alone is insufficient.
- Use pinned Watcom in windowless DOSBox, serialize launches owned by this checkout,
  and confirm exit before another launch. Do not interfere with isolated builds in
  other repos. Skip gameplay smoke tests for the current restoration goal.
- Keep probes and full logs in ignored `work/`. Freeze source/tool inputs during
  gates. Follow [workflow](docs/RESTORATION-WORKFLOW.md) for exact/full validation,
  inventory refresh and separate inline-assembly attribution.
- [Research/review profiles](docs/RESTORATION-AGENTS.md) are for independent questions.
  Default to 0–2 useful children with bounded fresh context. The integrator owns
  production edits, registries, gates, small docs updates, commits and CI observation.
  Use the coordination/compiler-research skills only when applicable.
- After an authorized push, observe all checks for the exact SHA to completion.
  Pending or missing required checks are unverified; preserve live handles across waits.
- Follow the [documentation rules](#documentation-rules) below; do not grow docs
  as a side effect of every restoration commit.
- Consult the [pinned Build sources](docs/BUILD-SOURCE-REFERENCES.md) before repeating
  source research. Preserve attribution/licenses; source similarity never overrides
  Fate's instructions or relocations.
- A bounded docs/configuration request does not resume a paused restoration goal.

## Documentation rules

- Default to no tracked docs change for a code batch. Add a fact only when it
  changes a future restoration decision, prevents a known failed probe, or is
  needed to reproduce/verify the build. A progress report belongs in chat unless
  updating the existing snapshot is required; it does not justify a new document.
- Give each fact one home: current metrics/evidence in
  [progress](docs/C-RESTORATION-PROGRESS.md), unresolved failures in
  [attempts](docs/C-RESTORATION-ATTEMPTS.md), reusable methods in the relevant guide,
  and implementation/ABI contracts beside source or verifiers. Link to existing
  source, tests, commands or docs instead of restating them, including in skills.
- Replace snapshots instead of appending batch histories. Keep chat updates,
  plans, handoffs, session chronology, temporary environment issues, successful
  probe sequences and full logs in ignored `work/`. Omit generic advice,
  speculative tips, long instruction dumps, exhaustive case lists, rolling test
  counts, per-batch byte totals and workflow benchmark narratives.
- Record a failed attempt only when it rules out a plausible future approach or
  gives a reproducible mismatch and an evidenced next probe. Keep inconclusive
  trials, routine compile errors and superseded variants in ignored `work/`.
- Keep each unresolved attempt to roughly 2–4 sentences: target, nondefault flags
  or variant, first meaningful mismatch, next evidenced probe and one evidence
  path if needed. Merge equivalent failures; update only when evidence changes
  the next probe. Check current source/attribution before calling a gap unresolved.
- When a blocker is resolved, remove its temporary note in the same change.
  Preserve only constraints that still affect future work, in their proper home;
  omit successful-fix stories and previously failed variants that are now solved.
- Edit existing sections before creating documents or appendices. Do not add
  per-batch reports, duplicate checklists or summaries of summaries. Preserve
  essential ABI/domain constraints, reproducible commands, pinned provenance and
  licenses. Keep generated inventory schemas unchanged; add no narrative fields.
- Apply the same filter to agent output: request actionable findings and evidence
  paths, then distill them. Never paste handoffs into tracked docs. Commit messages
  cover the change, reason, material validation and remaining limitations, without
  intermediate probes, resolved failures, repeated rules or prior accomplishments.
- Before committing, review every added docs paragraph: what future decision or
  reproducibility need does it serve, and is that information already available?
  Delete additions without a concrete answer, stale claims and duplicate text;
  check affected links. Unchanged decisions, instructions and metrics need no update.
- Do not satisfy a docs checklist by adding boilerplate: no “no changes” entries,
  repeated validation summaries or new rules restating existing policy. A docs-only
  cleanup should reduce total narrative text unless preserving a missing constraint.
