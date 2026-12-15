# Matching C restoration workflow

Run from the repository root with 64-bit Python 3.12 and pinned tools.
Use windowless DOSBox, serialize launches owned by this checkout, and confirm
exit before another launch. Leave isolated builds for other repos alone.
Skip gameplay smoke for the current restoration goal.

The build driver runs up to 192 pending Watcom units per DOSBox process.
Each process must exit with status zero and write a fresh `PASS` marker.
A stopped batch leaves pending objects unverified. Check `active.txt`,
`matrix.txt`, the named compiler log and the exit code before retrying.
The complete plan stays in `engine.bat` for the marker audit.

Keep the [historical linker experiments](HISTORICAL-LINKING.md) separate
from the accepted build. Spend roughly 80% of effort on source recovery
and 20% on toolchain research. Record provisional ABI scaffolding and
test natural unit boundaries before introducing new register constraints.

Before selecting a target, check its [component and original language](BINARY-DEPENDENCIES.md).
Prioritize game-specific source. Test original vendor members before
rewriting runtime or SDK routines. Preserve supported hand assembly and
assess real Build objects separately from the source track.

## Choosing a matching C implementation

Use historical source and the pinned binary as complementary evidence; current
assembly is not a required starting point. If source is missing or misleading,
decompile the target routine directly from the binary and recover its boundaries,
types, ABI and control flow from callers and data uses. Ghidra drafts are hypotheses;
production needs exact instructions and LE classes/sites/targets.

For a whole routine that misses under the bundled compiler, test ordinary
C with the [optional Watcom 10.0a kit](EXACT-BUILD.md#optional-watcom-100a-modules)
before splitting it into fragments. Keep the bundled implementation usable.
Credit only the measured change within the same range, with the previous
inputs excluded from the second link and a complete byte and fixup match.

At the first mismatch check load width/promotion, preceding live registers,
branch destinations and OMF symbol/addend. Distinguish allocation, scheduling
and encoding failures. Read [Watcom techniques](WATCOM-IDIOMS.md) and
[unresolved attempts](C-RESTORATION-ATTEMPTS.md) before another probe.
Never use undefined C, false clobbers or arbitrary opcode patches to force a match.
Only explicitly verified linker transformations may rebind relocations or
authorized shared tails.

## Discover and probe

For a fresh checkout, install the pinned wheels in scratch. Use the same Python
interpreter for the context command and marker reports.

```powershell
python -m pip install --no-index --no-deps --target work/deps --find-links tools/inputs/wheels capstone unicorn
$env:PYTHONPATH = (Resolve-Path work/deps).Path
```

```powershell
python tools/restore.py doctor
python tools/restore.py context <routine> --dependencies work/deps
python tools/restore.py doctor --build work/restoration-build
python tools/restore.py probe <routine> --build work/<batch> --reference <verified.exe> --fixtures
```

`context` accepts symbols, sources and DOS object names; it reports bounded
source, ABI, spans, flags, fixtures and blockers. `doctor --build` checks report
and artifact freshness. Follow those locations rather than reading all registries.

Keep probes in ignored `work/` and the hash-verified reference separate from
output. New candidates need a compiler-unit entry and supported bindings;
research spans can use `--symbol`, `--raw-offset` and `--size`. DATA-only objects
need whole-image validation. Source, flag and header changes invalidate the affected objects.
Register staged headers in the [header manifest](../tools/data/restoration-headers.txt).
Register included C sources and their DOS names in the
[include manifest](../tools/data/restoration-includes.txt). Keep the original
source paths and use the short aliases in the DOS branch. For example,
`menutext.obj` includes `draw_small_tile_text.c` as `drawsml.c` so Watcom
can share the return across both text functions.

Use unique DOS names across directories. The driver hashes each unit's
transitive includes and records the aliases it uses. Adding unrelated inputs
leaves cached units current. Swapping two consumed aliases invalidates the
affected units even when their input file hashes stay the same.
The [timestamp manifest](../tools/data/restoration-source-times.json) pins
DOS local times for objects whose initialized DATA hashes include them.
Use staged names, including headers. Only units depending on a changed
pin need recompilation. A compiler or driver change invalidates all units.

Use `validate --changed` against an existing provenance baseline for the edit
loop. It checks changed compiler units, not all assembler/tool changes. Both
focused modes run fixtures only with `--fixtures`. Inspect the first failure and
keep full logs in scratch.

## Ghidra tools

Prefer the [ghidra-bundle](https://github.com/felipe-dos-santos81/ghidra-bundle)
when available: it packages Ghidra 12.2 with `lx-loader`, GhidraDosToolbox,
GhidraMCP and ReVa. Load the hash-verified original `FATE.EXE` with `lx-loader`;
verify segment bases, object permissions and relocation sites/targets against
the mapped reference. Use DosToolbox for DOS stub/interrupt context. If the
bundle is unavailable, use installed headless Ghidra and `FateContext.java`;
use BinaryLoader only for extracted raw spans, not the LE executable.

Use GhidraMCP/ReVa for bounded function, caller, reference and data queries.
Keep their endpoints on localhost; script tools execute inside Ghidra. Export
only needed pseudocode, callers, relevant data and on-disk bytes to ignored
`work/`. Ghidra output guides hypotheses; Watcom and relocation-aware full-image
checks decide acceptance. Optional LLM/cloud decompilers are not required.

REA is optional and does not load LE/LX. Use it only for extracted raw x86 spans
or comparison inputs it supports; its decompilation and references are hints,
not LE-aware results. Do not use it to establish relocation classes, function
boundaries or byte matches. For unsupported inputs, use Ghidra on the original
LE file and the repository's relocation-aware context export. Verify every C
candidate with Watcom and the whole linked image as below.

For a headless mapped-image draft:

```powershell
python tools/restore.py context <routine> --reference <verified.exe> --dependencies <deps> --ghidra-dir work/<new-dir>
$packet = Get-Content work/<new-dir>/context.json -Raw | ConvertFrom-Json
& '<Ghidra>/support/analyzeHeadless.bat' work/<new-dir> fate-context `
  -import work/<new-dir>/fate-mapped.bin -loader BinaryLoader `
  -processor x86:LE:32:default -noanalysis -scriptPath tools/ghidra `
  -postScript FateContext.java $packet.ghidra.entry $packet.ghidra.span_bytes `
  -deleteProject *> work/<new-dir>/ghidra.log
```

The mapped image has LE relocations applied; Capstone listings retain on-disk
operands. Compare both views. Keep Ghidra drafts, REA output and guessed types
out of acceptance records until callers, bytes and typed fixups agree.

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
| `tools/data/restoration-includes.txt` | Included C sources and their DOS names |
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
not assembly-free C. Observe exact-SHA CI after authorized pushes.

After a default exact build, generate fresh marker inputs from the verified
reference and current objects. Keep these reports in the build directory.

```powershell
python tools/verify_c_suite.py <verified.exe> work/<batch> --output work/<batch>/c.json
python tools/verify_assembly_suite.py <verified.exe> work/<batch>/asm work/<batch>/c.json --output work/<batch>/assembly.json
```

### Mode X diagnostic builds

The standard marker staging command also builds `sxbyte.obj` and
`sxword.obj` from the same verified `setxmode.c` and flags. Adding
delimiters around every port operation widens the first width dispatch
and moves a block. The full marker build has 412 instructions instead of
413. Only when that instruction count changes, the reporter tries two
complementary probes. One marks byte reads and writes and one marks word
writes. Each must preserve the ordinary instruction stream, branches
and fixups. Their disjoint union must cover every decoded port operation
and no other instruction. The diagnostic objects never enter the link.

Mode X takes width and height in EAX and EDX, then reloads the globals.
Widths outside the switch return -1. The original requires a supported
height and otherwise uses an undefined scanline repeat value. The port
fixture checks all supported heights in CPU emulation. The vertical
timing helper retains a provisional zero-byte register constraint for
the first data write and a shared return.

## Artifacts

- `build-provenance.json`: identities, input/output hashes and cache decisions.
- `stages.json` and `logs/`: commands, diagnostics and timings.
- `targeted-validation.json`: focused scope only.
- `behavior-validation.json` / `behavior-failure.json`: nonexact results/replay input.
- `validation.json`: completed exact/full scope; check freshness before reuse.
- `engine.bat`: complete compiler plan, even after a focused probe.

Follow the [documentation rules](../AGENTS.md#documentation-rules) when saving findings.
