---
name: fate-exact-restoration
description: Restore Fate-RE routines to readable C with pinned Watcom, exact instruction and LE relocation matching, whole-image validation and honest assembly coverage.
---

# Exact Fate C restoration

Read `AGENTS.md` once and work within the active request; bounded docs/config work
does not resume a paused restoration goal. Start with
`python tools/restore.py context <routine>` and follow only relevant source,
fixture and blocker paths. Use the [workflow](../../../docs/RESTORATION-WORKFLOW.md)
for commands/Ghidra/REA and [Watcom techniques](../../../docs/WATCOM-IDIOMS.md)
before repeating a compiler experiment.

- Prefer whole readable C, truthful register ABIs and defined arithmetic.
  Preserve exact ASM until replacements qualify. Behavior or source similarity
  alone never establishes instruction/LE equality.
- Probe in ignored `work/` against a pinned reference distinct from output.
  Compare bytes, LE classes/sites/targets and complete private context/fixups,
  including unplaced returns, wrappers and tables. Preserve branch/frame
  ownership and ordered memory effects through partial placements.
- Use the compiler-research skill for a novel hypothesis and coordination skill
  for useful delegation; [profiles](../../../docs/RESTORATION-AGENTS.md) define
  model, ownership, compiler lease and stop conditions. No worker quota.
- Default acceptance is `python tools/restore.py validate --build work/<batch>`.
  It builds current sources with checked provenance and verifies the pinned whole
  image including relocations. `--full --jobs 4` adds broad regressions for
  tooling/checkpoints; `--clean` needs a new build directory. Skip gameplay smoke.
  Focused `probe`/`validate --changed` require `--fixtures` to run fixtures;
  behavior-only diagnostics never qualify inventory.
- When registrations/inventories/coverage change, first compile current objects
  with `python tools/restoration_build.py work/<batch> --incremental`, then run
  `python tools/refresh_code_inventory.py work/<batch> <verified-reference.exe>`
  and await success before the production gate. Do not refresh for every
  source-only edit. Freeze source/tool inputs during gates; use `doctor --build`
  to check artifact/report freshness afterward.
- Serialize GPG-backed Git operations; assign one signer/pusher and do not run signing jobs concurrently. After the last Git/GPG operation, confirm no `gpg`, `gpgconf`, `gpgsm`, Git signing client or DOSBox job is active. Run `gpgconf --kill keyboxd` from its installation directory and verify the helper exited. If `gpgconf` cannot launch, stop `keyboxd.exe` only after confirming no client is active, then verify it exited. Never stop a daemon while a client is active; leave `gpg-agent` running.
- Report native instructions, inline ASM, standalone ASM and unknown/table bytes
  from a separate [attribution audit](../../../docs/RECONSTRUCTION.md#inline-assembly-audit).
  Mixed C-object coverage is not assembly-free C; only linked selections count.
  Preserve unknowns and distinguish new restoration from newly measured bytes.
- Keep one concise unresolved failure/next hypothesis in
  [attempts](../../../docs/C-RESTORATION-ATTEMPTS.md), current metrics/evidence in
  [progress](../../../docs/C-RESTORATION-PROGRESS.md), and detailed logs in scratch.
  Existing source, guards and fixtures hold completed-restoration detail.
