# Matching C restoration workflow

Run from the repository root with 64-bit Python 3.12 and pinned tools.
Use windowless DOSBox, serialize launches owned by this checkout, and confirm
exit before another launch. Leave isolated builds for other repos alone.
Skip gameplay smoke for the current restoration goal.

## Choosing a matching C implementation

Use historical source and the pinned binary as complementary evidence; current
assembly is not a required starting point. If source is missing or misleading,
decompile the target routine directly from the binary and recover its boundaries,
types, ABI and control flow from callers and data uses. Ghidra drafts are hypotheses;
production needs exact instructions and LE classes/sites/targets.

At the first mismatch check load width/promotion, preceding live registers,
branch destinations and OMF symbol/addend. Distinguish allocation, scheduling
and encoding failures. Read [Watcom techniques](WATCOM-IDIOMS.md) and
[unresolved attempts](C-RESTORATION-ATTEMPTS.md) before another probe.
Never use undefined C, false clobbers or arbitrary opcode patches to force a match.
Only explicitly verified linker transformations may rebind relocations or
authorized shared tails.

## Discover and probe

```powershell
python tools/restore.py doctor
python tools/restore.py context <routine>
python tools/restore.py doctor --build work/restoration-build
python tools/restore.py probe <routine> --build work/<batch> --reference <verified.exe> --fixtures
```

`context` accepts symbols, sources and DOS object names; it reports bounded
source, ABI, spans, flags, fixtures and blockers. `doctor --build` checks report
and artifact freshness. Follow those locations rather than reading all registries.

Keep probes in ignored `work/` and the hash-verified reference separate from
output. New candidates need a compiler-unit entry and supported bindings;
research spans can use `--symbol`, `--raw-offset` and `--size`. DATA-only objects
need whole-image validation. Source/flag/header keys control cache reuse.

Use `validate --changed` against an existing provenance baseline for the edit
loop. It checks changed compiler units, not all assembler/tool changes. Both
focused modes run fixtures only with `--fixtures`. Inspect the first failure and
keep full logs in scratch. Delegate independent questions using the
[agent profiles](RESTORATION-AGENTS.md).

## Ghidra and REA

For LE/DOS analysis, optionally use the
[Ghidra bundle](https://github.com/felipe-dos-santos81/ghidra-bundle), which packages
an LE/LX loader, GhidraDosToolbox segmentation/interrupt analyzers, Ghidra MCP,
and REA. Import the hash-verified original LE executable and compare its segment
bases, permissions and relocations with the existing relocated flat-image context.
Use direct binary decompilation to propose C when that exposes clearer control flow;
still verify every credited span and full linked image with the pinned Watcom gate.
Keep bundle projects and exports in ignored `work/`; the existing headless workflow
remains available when the bundle or its loader does not fit the host.

Export a new scratch directory containing a relocated flat image and packet:

```powershell
python tools/restore.py context <routine> --reference <verified.exe> --dependencies <deps> --ghidra-dir work/<new-dir>
$packet = Get-Content work/<new-dir>/context.json -Raw | ConvertFrom-Json
& '<Ghidra>/support/analyzeHeadless.bat' work/<new-dir> fate-context `
  -import work/<new-dir>/fate-mapped.bin -loader BinaryLoader `
  -processor x86:LE:32:default -noanalysis -scriptPath tools/ghidra `
  -postScript FateContext.java $packet.ghidra.entry $packet.ghidra.span_bytes `
  -deleteProject *> work/<new-dir>/ghidra.log
```

Use Ghidra with its required JDK. The mapped image starts at zero with LE
relocations applied; Capstone listings retain on-disk operands. Check flags,
partial registers, frames and tables against callers and bytes. For Windows
Felix failures, temporarily add
`-Dapplication.settingsdir=<scratch>/settings -Dapplication.cachedir=<scratch>/cache`
to `JAVA_TOOL_OPTIONS` and restore the previous value afterward.

REA is optional on a host supporting raw 32-bit x86. Add `--rea-span` to export:

```text
rea instructions <rea-span.bin> <entry> --target-format raw-binary --architecture x86 --entry-point <entry> --provider ghidra --json
```

Both entry arguments come from `rea.entry_point`. The span excludes surrounding
code/data; use the full mapped image for cross-references. The documented
[Windows Ghidra provider](https://github.com/morluto/rea/blob/main/docs/providers/windows-ghidra-p0.md)
excludes raw x86, and its DOS MZ provider excludes LE; use headless Ghidra there.
See the [raw-binary guide](https://github.com/morluto/rea/blob/main/docs/providers/raw-binary.md).

## Research patterns from Harvester

[ReverseApoc](https://github.com/ayrtondenner/ReverseApoc/blob/main/docs/workflow.md)
and the [Harvester series](https://alexbevi.com/blog/2026/03/14/reverse-engineering-a-dos-game-with-ghidra-and-codex/)
inform discovery, not exact acceptance. Follow strings/filenames/interrupts
through callers before naming code. Derive formats from readers and consumers;
keep byte/sample units distinct. Trace script lookup, deferred actions and timer
transitions. For versions, compare normalized signatures then verify each image's
hash and call paths. Keep drafts/projects in scratch; save only durable findings.

## Behavioral diagnosis

```powershell
python tools/restore.py behavior copytilepiece --object work/candidate/tilecopy.obj --build work/behavior --reference <verified.exe>
python tools/restore.py behavior copytilepiece --object work/candidate/tilecopy.obj --build work/behavior --reference <verified.exe> --case-file work/behavior/behavior-failure.json
```

Also supported: `move_actor` and `run_mouse_button_menu`. Without `--object`,
the current unit is compiled/reused. Behavior-only results are not inventory
eligible; exact span and whole-image checks must follow.

Use `Machine`, `Contract` and `Region` from `tools/differential.py`, independent
expected behavior, bounded execution and declared memory effects. Check callback
arguments/order, preserved state and stack cleanup with real CALL/RET/RET-n,
not manual ESP edits. Seed runtime tables when mapped BSS is empty and poison
callback-clobbered state. State modeled bodies/input limits. Test mutations with
valid objects that reach the intended diagnostic.

Two regression lessons: byte-identical signed arithmetic can still have overflow/
shift UB; equal numeric offsets do not prove CODE/DATA relocation classes.
Check semantics and typed bindings separately. Selected phase agreement does
not establish whole-private trace equivalence.

## Integrate and accept

| File/API | Purpose |
| --- | --- |
| `tools/data/restoration-units.txt` | Sources, object names, compiler flags |
| `tools/data/restoration-fixtures.txt` | Fixtures and object dependencies |
| `verify_c_leaf.py` / `verify_c_suite.py` | Typed C placements and guards |
| `verify_assembly_suite.py` | Remaining ASM, pointer classes, separated ranges |
| `restoration_registry.switch_groups()` / `section_binders()` | Whole groups versus private-context sections |

Freeze complete private CODE/public/fixup context, including unplaced wrappers,
tails and returns. Prove owner-frame handoffs, incoming edges, access order,
branches and each placement. Keep retained ASM at original addresses.
See [guard techniques](WATCOM-IDIOMS.md#partial-placements-and-context-guards).

After registration/inventory/coverage changes, compile current objects, then
refresh before the production gate; await each successful result:

```powershell
python tools/restoration_build.py work/<batch> --incremental
python tools/refresh_code_inventory.py work/<batch> <verified-reference.exe>
python tools/restore.py validate --build work/<batch>
# Tooling changes or broad checkpoints:
python tools/restore.py validate --full --jobs 4 --build work/<batch>
python tools/restore.py doctor --build work/<batch>
```

Default validation builds current sources and verifies the pinned whole image,
including relocations. Pinned Capstone is required by linker guards; Unicorn
is installed only for full validation. `--full` adds tests, idioms, inventories and fixtures.
`--clean --build work/<new-name>` forces an uncached build. Freeze source/tool
inputs during gates. Game smoke requires explicit `--full --smoke`; skip it here.

Refresh updates the generated coverage block in `RECONSTRUCTION.md`. Run separate
[marker attribution](RECONSTRUCTION.md#inline-assembly-audit) for native C,
inline ASM, standalone ASM and unknown/data bytes; mixed C-object coverage is
not assembly-free C. Observe exact-SHA CI after authorized pushes:
[CI procedure](RESTORATION-AGENTS.md#ci-observation).

## Artifacts

- `build-provenance.json`: identities, input/output hashes and cache decisions.
- `stages.json` and `logs/`: commands, diagnostics and timings.
- `targeted-validation.json`: focused scope only.
- `behavior-validation.json` / `behavior-failure.json`: nonexact results/replay input.
- `validation.json`: completed exact/full scope; check freshness before reuse.
- `engine.bat`: complete compiler plan, even after a focused probe.

Follow the [documentation rules](../AGENTS.md#documentation-rules) when saving findings.
