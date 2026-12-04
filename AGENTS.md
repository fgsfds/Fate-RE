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

- Default to no tracked docs change for a code batch. Save only facts that change
  a future restoration decision, prevent a known failed probe, or are necessary
  to reproduce/verify the build. Routine progress belongs in chat. A batch needs
  no docs entry unless it changes such a fact or a required generated snapshot.
- Give each fact one home: current metrics/evidence in
  [progress](docs/C-RESTORATION-PROGRESS.md), unresolved failures in
  [attempts](docs/C-RESTORATION-ATTEMPTS.md), reusable methods in the relevant guide,
  and implementation/ABI contracts beside source or verifiers. Link instead of
  repeating facts, including in skills. Prefer executable checks to prose that
  restates tested behavior. Keep inventory schemas free of narrative.
- Replace snapshots; never append batch histories. Keep plans, handoffs, session
  chronology, temporary environment issues, probe sequences and full logs in
  ignored `work/`; never copy chat transcripts or compaction summaries into tracked
  docs. Omit generic advice, speculation, exhaustive case lists,
  rolling test counts, per-batch byte totals and workflow benchmark narratives.
- Record a failed attempt only if it rules out a plausible approach or provides
  a reproducible mismatch and an evidenced next probe. Use 2-4 sentences: target,
  nondefault flags/variant, first meaningful mismatch, next probe and one evidence
  path if needed. Merge equivalent failures. Check current source/attribution
  before retaining a gap; inconclusive trials and routine errors stay in `work/`.
- Remove resolved blocker notes in the same change; do not archive success stories
  or failed variants that are now solved. Preserve only still-relevant constraints
  in their proper home. Update an unresolved note only when its next probe changes.
- Edit existing sections before creating files or appendices. A new finding should
  normally fit within 100 words; exceed this only for necessary commands, ABI/domain
  constraints, pinned provenance or licenses. Never add per-batch reports, duplicate
  checklists, summaries of summaries, or boilerplate entries saying nothing changed.
- Apply these rules to READMEs, skills, generated docs, code comments and subagent
  assignments/output. Do not hide batch reports in comments or script docstrings.
  Request actionable findings and evidence paths; allow "no durable finding"
  instead of requiring filler.
  Distill useful findings instead of pasting handoffs. Commit messages
  cover the change, reason, material validation and remaining limitations, without
  intermediate probes, resolved failures, repeated rules or prior accomplishments.
- Before committing, inspect the docs diff: every addition must answer a concrete
  future question unavailable in existing source/tests/docs. Remove stale or
  duplicate text and check affected links. Leave unchanged decisions and metrics
  alone. Docs-only cleanup should reduce narrative text; any net growth must supply
  missing actionable information, not additional policy or reporting ceremony.
  Delete any sentence whose removal would not change a future action, constraint
  or reproducible check.
