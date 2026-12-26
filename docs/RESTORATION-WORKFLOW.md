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

Keep the [conventional build experiments](HISTORICAL-LINKING.md#conventional-build-migration) separate
from the accepted build. Spend roughly 80% of effort on source recovery
and 20% on toolchain research and build migration. Adjust as needed.
Record provisional ABI scaffolding and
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
output. New candidates need a compiler-unit entry and supported bindings.
Research spans can use `--symbol`, `--raw-offset` and `--size`.
Focused checks accept the single-segment DATA objects `animdefs`, `mousedef`,
`framedat`, `navdata`, `svtext` and `sprdefs` alongside CODE. They use the same payload, public
layout and relocation checks as full validation. The targeted report
lists them under `initialized_data` and keeps them out of the CODE totals.
Use whole-image validation for other DATA-only objects. Source, flag and
header changes invalidate the affected objects.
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

## Plan a batch

The checkpoint uses two profile names. `bundled` is **Default (10.5)**,
built with the included compiler.
`historical` is **Mixed (10.5 + 10.0a)**. It switches the
[registered units](../tools/build_watcom100a.py) to 10.0a, reuses 10.5
objects elsewhere and retains the source assembly. Neither profile selects
precompiled CODE. Keep [library comparisons](EXACT-BUILD.md#watcom-105-without-precompiled-code)
outside the validated output directories.
Both must reproduce the same demo. Report their percentages separately.
The [separate CRT experiment](BINARY-DEPENDENCIES.md#optional-historical-crt-build)
can select other library members and has its own report.

Select work from a [measured component inventory](BINARY-DEPENDENCIES.md#component-inventory).
Use the latest verified build and its paired marker report. Include `--watcom100a`
only for an accepted second image. Without it, the queue describes the bundled
build and can include routines already restored under the historical compiler.
For two profiles, use the active matching-decomp release (2.5.201 or later).
Generate both inventories once after full validation and a fresh marker audit.
Swap the inventory arguments to find opportunities in the other direction.
The comparison prioritizes assembly ranges with compiler evidence in the
other profile. Verify the source and ABI before claiming any recovery.
For one profile, omit `--compare-profile` and its path.

```powershell
$rekit = "$HOME/.codex/plugins/cache/decomp-tools/matching-decomp/2.5.206/scripts/rekit.py"
$b = "work/restoration-build"
python tools/checkpoint_report.py $b "$b/markers.json"
python $rekit plan work/reference.exe "$b/bundled-ownership.json" --compare-profile "$b/historical-ownership.json" --step "review for C restoration" --lane Fate --lane Build --minutes 26 --gap-seconds 10 --limit 8
python tools/restore.py context src/engine/nextpage.c
python tools/restore.py context nextpage_ --reference work/reference.exe --dependencies work/deps
```

Keep Fate as the first choice. Review a [large Build unit](BUILD-SOURCE-REFERENCES.md#whole-unit-controls)
alongside it when further variants stop improving the game code. The queue
alternates components, counts only eligible assembly instructions and assumes
a whole-unit trial unless an estimate specifies a partial trial. The
26-minute budget uses 12 gains in measured compiler instructions over
311 elapsed minutes from `9c8a99d4` to `c522962f`. Ten seconds per extra
range is an adjustable review allowance. These are planning assumptions. The
default rates are ceilings. The first eligible offset can be inside a function.
Confirm full bounds from public symbols or a verified enclosing routine.
Use the queued source path with `context` to see retained spans, existing C
with the same path stem, registered mixed routines and previous trials.
`assembly_source.interleaved` lists the largest C objects filling complete
gaps between retained ranges in the same assembly binary. These byte counts
can include inline assembly. Check the source and marker evidence before
reusing them. Physical proximity does not establish shared ownership or
extend the selected routine.
Use a specific symbol for `--reference` and Ghidra exports.

The inventory keeps [verified Build helpers](BUILD-SOURCE-REFERENCES.md#original-inline-helpers)
in the assembly totals and excludes those bytes from C recovery. Add
`--review-inline 6` to the plugin plan command to inspect repeated inline
spans of at least six bytes. Verify each new pattern against its historical
source and object before changing the queue. The command itself leaves
ownership and ranking unchanged.

The `retain verified dependency` step includes the default link's three
verified Watcom libraries. Keep those ranges out of the provider search.
For the optional link, the same providers are alternatives. Check the
member and role in the ownership report before attempting to replace a
range. For a read-only table change, `batch bmpmasks packcols gfplanes
fpufrac fpuctbl --reuse-checks` checks all five complete table objects.

For measured estimates, add `--estimates work/costs.json` to the plan command.
For example, a source with 651 eligible bytes and 501 promising probe
bytes could use
`{"src/fate/draw_map_overlays.asm":{"minutes":30,"expected_bytes":501,"scope":"partial"}}`.
An explicit time replaces the default and gap allowance. Partial trials
follow whole-unit trials. Set expected bytes to zero to defer a source. Edit
scratch estimates as evidence changes. Recheck ownership after acceptance.

### Find reusable compiler spans

Search fresh C objects for straight-line instruction sequences in retained assembly.
The results are research leads and require review of register meaning and exact placement.
The search excludes relocation fields and control-flow instructions.

```powershell
python tools/find_reusable_code.py work/reference.exe work/restoration-build --source "runtime/graphics*" --target "src/runtime/graphics_*"
```

### Bound compiler searches

Use one source family per sweep. Start with the complete function under
the likely compiler and the bundled control. Test a partial placement only
after investigating the remaining whole-function mismatch. These commands
use the trusted local plugin for research. Normal builds have no plugin dependency.

```powershell
python tools/restore.py sweep src/fate/collect_input.c --build work/input-search --rekit $rekit --watcom100a work/historical-kit --reference work/reference.exe --symbol collect_input_ --raw-offset 0x52b1a --size 3097
python tools/restore.py sweep src/engine/wall_projection.c --build work/clip-search --rekit $rekit --watcom100a work/historical-kit --control work/restoration-build/wallclip.obj
python tools/restore.py sweep work/variants --build work/variant-search --rekit $rekit --chunk 16 --patience 32
python $rekit omf-groups work/previous-objects --segment CODE --summary
```

- Supply trusted, self-contained C files or flat directories, control first.
  Keep sources with includes or time macros in the registered build. Use one
  flag string per run. Without the optional kit, only 10.5 runs.
  After comparing both compilers, use `--watcom100a-only work/historical-kit`
  for follow-up variants that target 10.0a alone. This skips the second
  compiler pass. The exact build and its validation still cover both versions.
- The driver deduplicates source contents before compiling. It pins each
  compiler, runner, flags, driver, source and staged name and checks cached
  source, object and log hashes. Each windowless batch exits before the next.
- Only one representative per CODE byte sequence, public layout and ordered
  fixup set is scored per profile. The executable check expects one complete
  public at offset zero and verifies LE sites, classes and targets when the
  length matches. By default the OMF control compares CODE only. Neither
  comparison qualifies production or proves source quality.
- With matching-decomp 2.5.197 or later, use `--all-code` for Watcom
  `/zm` sweeps. The group key keeps each nonempty CODE segment, its
  publics and its ordered fixups. Use `--control` for another whole
  object. Verify LE placements separately with the WLINK map.
- With matching-decomp 2.5.161 or later, add `--include-bss` when testing
  uninitialized storage. This separates objects with identical CODE but
  different BSS segments or public offsets. With `--control` the report
  uses `same_code_and_bss`. Omit the flag to regroup cached objects by CODE
  alone. The executable check still requires a single CODE public. Use the
  historical link and reference checks to establish actual DATA placement.
- For independent probes with matching-decomp 2.5.156 or later, add
  `--keep-going` to finish the group when Watcom rejects one source.
  Each profile lists rejected paths, digests and compiler diagnostics.
  Only successful objects enter the cache or the repeat count. A rerun
  retries rejections. Any rejection makes the command exit 1, even if
  every input was visited. A missing result, unexpected banner or
  unexplained failure stops the sweep. Production batches always stop
  on the first compiler failure.
- Check `sweep.json` for representatives, source paths, cache hits and
  unvisited input hashes. After a chunk ends with at least the requested
  number of consecutive repeated outputs, that compiler stops and the next
  profile still runs. A stopped sweep exits 1. Check the report and change
  the hypothesis or rerun with `--patience 0` for exhaustive coverage.
  Keep search directories separate from validation directories.

In a 123-source Watcom 10.5 trial, `--chunk 8 --patience 12` stopped after
24 inputs with six distinct CODE results. An exhaustive resume reused all
24 objects and found another 12 distinct outputs. Repeating the complete
trial needed zero launches. The 10.0a control also had 18 groups, yet all
123 typed CODE results differed between compilers. Compare actual outputs
within each profile. Disable early stopping when ruling out a hypothesis.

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

On Windows builds 19041 and later, `Machine.run` requests a one-millisecond
timer period while Unicorn is running and releases it on exit. This cuts the
delay when the timeout thread finishes. Both execution limits remain active.
Use `memory_digests` when reporting both final memory images. It hashes one
copy after byte equality and retains distinct hashes for differing images.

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

When a complete function matches, compare its compiler and inline offsets
against the previous placements. Keep any earlier compiler-generated
instructions that the whole build emits as inline assembly. The [board
and polygon examples](../tools/tests/test_placement_controls.py) check
that the ranges cover the function exactly once. `CONTROL_LEAVES` keeps
displaced fragments under the same byte and relocation checks without
adding them to the image or the coverage totals.

Compile current objects after changing registration, inventories or coverage.
When a change also moves initialized DATA between providers, append
`--initialized` to the refresh command. The verifier checks the new objects
and rejects changes in file ranges or relocation count. An exact-link failure
restores the previous inventories. Run each command only after its predecessor
succeeds.

```powershell
python tools/restoration_build.py work/<batch> --incremental
python tools/refresh_code_inventory.py work/<batch> <verified-reference.exe>
# Optional development check after refresh, when more edits are likely
python tools/restore.py validate --reuse-checks --build work/<batch> --reference <verified-reference.exe>
# For tooling changes without an open batch, run the full gate directly
python tools/restore.py validate --full --jobs 4 --build work/<batch> --reference <verified-reference.exe>
python tools/restore.py doctor --build work/<batch>
```

Default validation builds current sources and verifies the pinned whole image,
including relocations. Pinned Capstone is required by linker guards; Unicorn
is installed only for full validation. `--full` adds tests, idioms, inventories and fixtures.

For a private candidate, compile with the production unit's manifest flags.
Use a fresh directory under `work/`, then compare its object before integration.

```powershell
python tools/probe_unit.py monodet work/candidate.c work/probe-monodet-01
```

The probe records flags and tool hashes in `probe.json`. Its output remains
diagnostic until the production build and full image checks pass.

`--clean --build work/<new-name>` forces an uncached build. Freeze source/tool
inputs during gates. Game smoke requires explicit `--full --smoke`; skip it here.

Refresh updates the generated coverage block in `RECONSTRUCTION.md`. Run separate
[marker attribution](RECONSTRUCTION.md#inline-assembly-audit) for native C,
inline assembly and unresolved bytes. The saved marker inventory includes
standalone fallbacks. Use the checkpoint for the providers selected at link
time. Observe exact-SHA CI after authorized pushes.

After a default exact build, generate fresh marker inputs from the verified
reference and current objects. Keep these reports in the build directory.

```powershell
python tools/verify_c_suite.py <verified.exe> work/<batch> --output work/<batch>/c.json
python tools/verify_assembly_suite.py <verified.exe> work/<batch>/asm work/<batch>/c.json --output work/<batch>/assembly.json
```

After an authorized push, run `python tools/watch_push.py <full-pushed-sha>`
in a separate terminal while doing independent work. Confirm success for
that commit before the next push. A timeout or network error leaves CI
unconfirmed. Inspect the run or restart the watcher for the same SHA.
Use `checkpoint.json` for fixture counts, link coverage and each verified
profile's CODE percentages. Report `combined` as remaining assembly, with
`standalone` and `inline` as its two parts. Report `precompiled` separately.
The denominator stays the entire CODE segment. Only ranges supplied by
the selected libraries move out of standalone assembly. Candidate matches,
font DATA and the DOS stub do not count as precompiled CODE.

### Check several changes together

Use one checkpoint for several successful integrations. Aim for 500–1,000
new compiler bytes, one coherent module or linker milestone, or 60–90 minutes
of productive work. These are planning guides. Close sooner for risky edits,
owner requests or a quota boundary. Avoid repeated full checks between edits.

Use the same build directory and reference throughout a batch. Each focused
command rechecks the union of selected units and runs their registered
fixtures once per command. With the kit, selecting a replaced bundled object
also checks its historical replacement. Use a historical object name such
as `inp100` to check that module directly. For a bundled-only run, omit
`--watcom100a` and historical-only names throughout.

```powershell
$common = @('--build', 'work/restoration-build', '--reference', 'work/reference.exe', '--jobs', '4', '--watcom100a', 'work/historical-kit')
python tools/restore.py batch numboard wallproj --reuse-checks @common
python tools/restore.py batch heldspr heldproj helddx inp100 --reuse-checks @common
```

Choose `--jobs` using the complete fixture set. On the six-core development
PC, eight workers took 153 seconds and six took 174 seconds for all 569
fixtures after reducing repeated setup. The previous four-worker baseline
took 269 seconds. These are wall times for fixtures alone. All 226 output
reports and all fixture logs agreed after normalizing build paths. Start
with four workers on smaller runners. Keep exclusive checks serial and
wait for each windowless DOSBox to terminate before the next launch.

With two or more jobs, full validation runs the Python tooling tests in
one worker while the foreground build checks compiler output and inventories.
The tests use isolated directories and mock compiler launches. Only the
foreground build runs DOSBox. Both tasks must finish successfully before
any fixture starts. A failed build still waits for the worker. Use one job
for strict serial order. On this PC, the same eleven stages with warm
caches took 46.45 seconds in serial order and 24.80 seconds with overlap.
These timings exclude fixtures and the separate historical compiler pass.

Allow Python to cache imports between fixture processes. If bytecode
writes are disabled during checks, precompile the large verifier once
after editing it with `python -m compileall -q -f --invalidation-mode checked-hash tools/verify_c_leaf.py`.
Python then checks the source hash on import. This saves recompilation
without reusing any test result. Keep assertions enabled.

The actor, weapon, menu and encounter checks give each side a separate
guest. A repeated case restores the CPU context and DATA and stack contents.
Actor slices restore their recorded DATA writes and compare the full DATA
image. Mutated code still runs in fresh guests. Never skip a reference or
candidate execution just because the final bytes already match.

`--reuse-checks` is optional for focused checks and resumed validation.
The local fixture cache checks the validation snapshot, environment, image,
arguments, object dependencies, logs and declared outputs. Ambiguous inputs
run again. Changes to tracked validation inputs invalidate the entire set.
A matching link from inventory refresh or development validation can skip
another link after checking build inputs and the pinned executable hash.
Even with `--full`, this mode writes only `iteration.json` for validation.
Never use it for publication. Finish, ordinary full validation and clean CI
run the link and fixtures afresh. Resumed builds can reuse historical compiler
objects and logs with matching input and output hashes. Clean builds bypass
that cache. Historical binding and image checks still run.

Each link, C verification or focused check uses a fresh [binder](../tools/leaf_batch.py).
For eligible single-public actor objects it validates the complete object
once, then selects ranges from the same bound bytes. The shortcut is limited
to address-independent DATA fixups. A changed blob needs fresh validation.
Slice boundaries, individual hashes or reference bytes and placement-specific
LE checks still apply. Test new cases against the ordinary binder as in the
[actor batch tests](../tools/tests/test_board_actor_batch.py).

Fix a failed check before adding more work. If registration or coverage
changed, compile and refresh inventories as shown above. Freeze sources,
registries and tools. Finish once at the checkpoint without listing selectors.

```powershell
python tools/restore.py batch --finish @common
python tools/restore.py doctor --build work/restoration-build
```

Only a successful full validation closes the batch. Inspect the receipt
and rerun the failed step if interrupted. The next selection after closure
starts a new batch. A focused result never establishes whole-image coverage.
Group reusable plugin fixes into one tested release per checkpoint. Record
the installed version with the research results. Keep the game build and CI
independent of the plugin.

### Mode X diagnostic builds

Mode X uses Watcom's `outp` and `outpw` intrinsics. They emit the 15 byte
writes and 92 word writes directly. Only the 13 byte reads still need
inline instructions because Watcom's `inp` clears EAX before reading AL.
A single marker object now preserves all 413 instructions. The reporter
checks that the markers cover every decoded read exactly once and no
writes. This replaces the two separate byte and word probes.

Mode X takes width and height in EAX and EDX, then reloads the globals.
Widths outside the switch return -1. The original requires a supported
height and otherwise uses an undefined scanline repeat value. The port
fixture checks all supported heights in CPU emulation. The vertical
timing helper retains a provisional zero-byte register constraint for
the first data write and a shared return.

## Artifacts

- `build-provenance.json`: identities, input/output hashes and cache decisions.
- `stages.json` and `logs/`: commands, diagnostics and timings.
- `batch-validation.json` records pending, focused or closed status and the final validation hash on closure.
- `sweep.json` records research comparisons and unvisited inputs separately for each compiler.
- `targeted-validation.json`: focused scope only.
- `behavior-validation.json` / `behavior-failure.json`: nonexact results/replay input.
- `validation.json`: completed exact/full scope; check freshness before reuse.
- `engine.bat`: complete compiler plan, even after a focused probe.

Follow the [project instructions](../AGENTS.md) when saving findings.

## Reusing compiler fragments

`tools/find_reusable_code.py` searches fresh Watcom objects against retained
assembly. Use `--attribution <marker-report> --attribution-sha256 <sha256>`
with a report generated for the current `build/c.json` to exclude inline and
unresolved bytes. Without a supplied hash the repository audit pin is used.
`--skip-unsupported` warns about and skips LIDATA objects. The default remains
strict. Search results still require register, flag, relocation and exact-build
review before changing ownership.

For a small source selection, use `--marker-directory <dir>` instead of
`--attribution`. Put separately compiled, instrumented objects in that directory
under the ordinary object names. The search compares each public and excludes
inline instructions. Unmeasurable publics are skipped with a warning. Compile
with the same flags and dependencies as the ordinary build. Never link the
marker objects. This mode produces diagnostic candidates only.

### Historical runtime ownership

After refreshing CODE inventories, run `python tools/sync_historical_crt_owners.py` to check historical ownership. Review changes from `--write` before updating the pinned selected-byte test. The tool only trims existing historical selections.
