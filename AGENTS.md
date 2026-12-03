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

- Add a fact only if it changes a future restoration decision, prevents a known
  failed probe, or is needed to reproduce/verify the current build. Otherwise omit it.
  Identify the concrete future question it answers; if source, tests or an existing
  command already answer it, link there instead of adding explanatory prose.
- Do not copy chat updates, plans, agent handoffs, session chronology, temporary
  environment issues or successful probe sequences into tracked docs. Keep them in
  ignored scratch when needed. Record hypotheses only as a brief next probe tied
  to an evidenced unresolved blocker; omit speculative tips and generic advice.
- Give each fact one home: current metrics/evidence in
  [progress](docs/C-RESTORATION-PROGRESS.md), unresolved failures in
  [attempts](docs/C-RESTORATION-ATTEMPTS.md), reusable methods in the relevant guide.
  Link to that home from skills and other docs instead of copying the text.
- Replace the progress snapshot; never append batch histories. Put completed-work
  summaries and validation results in commits, detailed logs/replays in ignored
  `work/`, and implementation/ABI contracts beside the source or verifier.
- Keep each failed-attempt note to roughly 2–4 sentences: target, nondefault flags
  or variant, first meaningful mismatch, next useful hypothesis and one evidence
  path when needed. Merge related failures; do not enumerate equivalent spellings.
- Update an attempt only when evidence changes the next probe. Check current
  source/attribution before calling a gap unresolved; delete resolved notes.
  Preserve exact constraints that still matter, not their successful-fix history.
- Omit rolling test/fixture counts, per-batch byte totals, long instruction dumps,
  exhaustive case lists, repeated acceptance caveats and workflow benchmark
  narratives. Refer to executable tests, inventories and reports for those details.
- Prefer editing an existing section over adding a document or appendix. Do not
  update docs on every commit when the decisions, instructions and metrics are unchanged.
- Default to no tracked documentation change for a code batch. Add only the
  smallest durable rule or blocker delta; a request to report progress does not
  authorize storing the report in docs. Generated inventories retain their
  required schema; do not add narrative fields to them.
- Keep commit messages to the change, its reason and material validation or
  remaining limitations. Omit resolved failures, intermediate probes, repeated
  project rules and previously reported accomplishments.
- Apply these rules to agent outputs too: request evidence paths and actionable
  findings, and distill handoffs before integrating them. Do not paste agent
  reports into tracked docs or create a new summary of an existing summary.
- Before committing, review the docs diff for duplication, stale claims and
  unnecessary growth; check affected links. Keep essential ABI/domain constraints,
  reproducible commands, pinned provenance and licenses even when shortening.
