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
- Keep docs small: current metrics and evidence in
  [progress](docs/C-RESTORATION-PROGRESS.md), reusable techniques in the relevant guide,
  and one brief entry per unresolved issue in
  [attempts](docs/C-RESTORATION-ATTEMPTS.md). Record the failed shape and next useful
  hypothesis; remove resolved entries. Do not append successful batch narratives,
  historical test counts or redundant logs.
- Consult the [pinned Build sources](docs/BUILD-SOURCE-REFERENCES.md) before repeating
  source research. Preserve attribution/licenses; source similarity never overrides
  Fate's instructions or relocations.
- A bounded docs/configuration request does not resume a paused restoration goal.
