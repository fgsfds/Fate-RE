# Executable layout and verification

The reconstructed target is the October 18, 1996 demo. The
[fingerprint inventory](../tools/data/reconstruction-fingerprints.json) identifies the original
inputs. [Build instructions](EXACT-BUILD.md) reproduce the complete executable.

## Measured executable layout

| Property | Measured value |
| --- | --- |
| DOS stub / LE header start | 0x2A50 (10,832-byte prefix) |
| LE module flags | 0x200 |
| CPU / OS fields | 2 / 1 |
| Module version | 0 |
| Entry | object 1 + 0x4FF08 = logical address 0x5FF08 |
| Stack top | object 2 + 2,663,168 |
| Objects | code at 0x10000; data/BSS at 0x80000 |
| Code virtual size | 414,639 bytes |
| Data/BSS virtual size | 2,663,168 bytes |
| Pages | 128 total, size 4,096; last page 2,531 bytes |
| Code/data page allocation | 102 / 26 pages |
| Physical CODE page start | 0x35600 |
| Code page padding before data | 3,153 bytes |
| Physical DATA page start | 0x9B600 |
| Stored DATA span | 104,931 bytes |
| Declared fixup section size | 206,632 bytes |
| Decoded relocation records | 23,359, from the earlier validated LE loader |
| Imported modules | 0; do not infer absence of runtime-loaded drivers |
| Resident module name | `fate`, ordinal 0 |
| Nonresident name table | absent |
| Declared debug offset/size | 0 / 0 |
| End of declared page data | 741,347, exactly EOF; no appended symbol block |
| Loader/fixup checksums | both 0 |

The 23,359 fixup records cover 23,350 distinct sites, with nine cross-page
duplicates. The [relocation inventory](../tools/data/le-relocation-order.json) records source
positions and target object numbers in page order. Target offsets are generated
from reconstructed operands.

## Build inventories and evidence

<!-- restoration-coverage:start -->
- **Restored C** accounts for 375,344 instruction bytes (90.523% of CODE).
  It excludes precompiled libraries, assembly, tables and alignment.
- The [Watcom object inventory](../tools/data/matching-routines.json) covers 8,130 routines
  and tables totaling 395,228 bytes (95.32% of CODE).
  These mixed C/inline-assembly objects include 14,553 inline bytes
  and 5,331 bytes of compiler tables and alignment.
- [Assembly CODE inventory](../tools/data/matching-assembly.json) lists the assembled source.
  The default build uses 19,411 bytes (4.681% of CODE)
  from standalone assembly, including its tables and alignment.
- [Precompiled libraries](BINARY-DEPENDENCIES.md#complete-library-matches) supply
  0 bytes (0.000% of CODE) in the default build.
- [Source DATA inventory](../tools/data/matching-initialized.json) covers
  95,525 stored bytes. C objects supply 91,445 bytes
  and assembled blocks supply 4,080 bytes.
- [Watcom font dependency](../tools/data/matching-graphics-font-dependency.json) supplies
  9,406 stored bytes from the pinned `GRAPH.LIB`.
<!-- restoration-coverage:end -->

The [lifecycle check](../tools/check_subsystem_lifecycle.py) verifies
tile preload, subsystem setup, cleanup, level choice and the frame loop.
The [linked menu check](../experiments/conventional/check_menus.py)
locates the eight zeroed shutdown flags using references from both
CODE objects. The archive state has 20 possible byte matches before
the verifier checks the consumers of all five fields.

The largest groups of initialized C data are
56,008 bytes of board navigation layouts, 4,112 bytes of [interaction state
and sprite templates](../src/fate/interaction_sprite_templates.c), 3,864 bytes of [terminal and inventory
defaults](../src/fate/terminal_and_inventory_defaults.c), 2,431 bytes of
[actor state and waypoints](../src/fate/actor_initial_state.c), 1,076 bytes of
[board scripts and animation tables](../src/fate/level_animation_data.c),
384 bytes of [aligned diagnostics](../src/fate/sequence_messages.c)
and 280 bytes of [interaction defaults](../src/fate/interaction_configuration.c).
The [actor state check](../tools/verify_actor_initial_state.py) verifies 13 C
symbols, 190 incoming LE references and both GAMEDATA transfer layouts.
The board loader and initializer share one packed 29-byte template type.

The [sprite creator and two lookups](../src/fate/sprite_creation.c) share a
separate [31-byte type](../src/fate/sprtmpl.h). All 129 entries participate in
the searches, including 40 initially empty slots. The [test](../tools/verify_sprite_defaults.py)
checks the first matching key, missing keys and slot 128. It verifies 299
incoming LE references and 110 symbolic OMF fields from six objects.
The [configuration check](../tools/verify_interaction_configuration.py)
covers 28 public offsets, 140 incoming LE references and 34 symbolic operands
across five compiler objects. The replay keys refer to elements 14 and 15
of one 19-byte array.
The [terminal check](../tools/verify_terminal_defaults.py) verifies eleven
public offsets and all 56 references into the block. The first four bytes
hold the counter shared by animation and board saving.
The [diagnostic check](../tools/verify_sequence_messages.py) verifies all ten
array starts, nine compiler objects and one LE reference per message.

The [complete save and load routines](../src/fate/save_game.c) share
the packed [five-byte input](../src/fate/syncin.h) with frame processing.
Each transfers the components separately. The two copies of the slot format
and basename, modes and status messages occupy [63 bytes](../src/fate/save_game_strings.c).
The [slot check](../tools/check_game_save.py) verifies all eight OMF bindings,
237 transfers per direction, failure paths and partial transfers.

The [GAMEDATA declarations](../src/fate/svfields.h) give all 465 fixed-size
read and write operations a named buffer. Both compiler versions emitted
the same CODE, public layouts and ordered fixups. The 443 wider transfers
use the size of their C object. The 22 byte transfers share the register
that holds the count and size. The [field check](../tools/check_save_field_io.py)
verifies the read and write order, partial transfers, private cursors and
loader targets. Five opaque fields have only two direct LE references each,
one read and one write. Their lengths are known and their purpose is open.

The [sized transfers](../src/fate/save_sized_transfer.c) share one Watcom
compilation for sectors and walls. They and the [animation pointer
conversion](../src/fate/save_restore_steps.c) refer to the actual geometry
symbols. This migration replaced 468 image-base operands including private
tails. It adds no CODE credit. The outer procedures still depend on the
existing placement and exact-link pipeline.

The animation offsets start at the final board 7 trigger sector.
The object stores that shared word once. [Verification](../tools/verify_animation_defaults.py) checks all ten
public offsets. It accepts bounded, single-byte Watcom LIDATA fills in this
object and requires every byte to have an explicit initializer. No BSS
bytes enter the total. Three pinned `GRAPH.LIB` members supply the fonts.
Full validation generates `components.json` with disjoint coverage of the
entire file. See the [component inventory](BINARY-DEPENDENCIES.md#component-inventory)
for the optional measured attribution, dependencies and outstanding work.

- The DOS prefix matches the first 10,832 bytes of the demo's `EDITART.EXE` and
  the June 6, 1996 archive copy. Its SHA-256 is
  `b852ae395b9ad04503fc907ad03fa28ea6a17bf5f6c2be045bf96f7177592699`.

The C, assembly, and source DATA inventories prescribe placement and pin the
hashes of generated spans. The font report records the provenance of data
read from GRAPH.LIB. The final size and SHA-256 checks cover the DOS prefix,
LE metadata, relocation encoding, page padding, and object bytes. The exact
original compiler version, translation-unit boundaries, and linker invocation
remain unidentified.

## Timer, audio and slideshow

One [Watcom compilation](../src/fate/presentation_group.c) covers 3,657
consecutive bytes from the two slide arrays through `dispatch_poll`.
Watcom 10.5 and 10.0a both produced the same bytes, 23 public offsets and
299 ordered OMF references with `/4r /s /or /bt=dos`. The 60 bytes before
the first public are initializers for local arrays in the last function.
Watcom also shares the final return of `shutdown_game_audio` with an empty
sample callback. These observations support grouping the sources together.
The original source file boundaries remain uncertain.

[Playback](../src/fate/play_sound.c) takes four register arguments and
compiles into one 755-byte function. This replaces nine partial compilations,
including the separate signed limit check, reordered queue instructions and
adjusted branches. The [fixture](../tools/check_play_sound.py) checks all
57 loader targets, the stack and data effects of 60 cases, the archive guard
and deliberate changes to the object. It models file and sound driver calls.
The complete executable still uses the exact build described above.

## Near-heap growth

WCC386 10.5 compiles [nine heap routines](../src/runtime/near_heap_growth.c)
together with `/4r /ms /r /s /or /bt=dos /fpc /zl /zld /zp1 /nm=grownear /ol`.
The 1,439-byte CODE segment matches DOS Watcom 10.0a `CLIB3R.LIB` member 3,
including the four public and five local entries, 33 data references and
16 relative calls. The [replays](../tools/heap_fixture.py) bind and check
the entire object, covering release, resizing, allocation, growth and
extender dispatch. The library provides no bytes to the exact build.

The [exact placement](../tools/heap_growth_unit.py) retains 61 bytes
of earlier compiler-generated register transfers in seven ranges inside
four service wrappers. The new object supplies the other 1,378 bytes.
The audit checks complete functions, relocation targets and instruction
boundaries on both sides of each cut. This leaves 1,357 compiler bytes
and 82 inline service bytes, with no overlap. The [WMAKE front end](../experiments/conventional/README.md#source-built-heap)
links the entire object.

The historical member establishes the bytes. Later Open Watcom
[grownear.c](https://github.com/open-watcom/open-watcom-v2/blob/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/clib/heap/c/grownear.c)
and [tinyio.h](https://github.com/open-watcom/open-watcom-v2/blob/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/watcom/h/tinyio.h)
corroborate the segment-limit and DOS, DPMI and CodeBuilder service sequences.
The recovered control flow follows the demo. In particular, the resize
path marks the largest free block as unknown before freeing a split tail.

The [break handler](../src/runtime/adjust_break.c) and [shared services](../src/runtime/rtbreak.h)
adapt [Deer-RE's program break](https://github.com/fgsfds/Deer-RE/tree/e82f4c099c3fed977e5de50074e8a3bf67bd05fd/src/runtime).
That code originated in Fate's earlier `adjust_break.c`. Fate needs byte
comparisons on the extender type and subtype, the unprefixed DS read
and the shared return sequence. Keep the full query status in EDI until
the sign test. Only DI passes to ES for the optional parent resize.

WCC386 produces `sbrk_` and `__brk_` together in 385 bytes, matching
DOS CLIB3R member 308 with 12 data references and four calls. The
[491-case replay](../tools/check_adjust_break.py) exercises both complete
entries. It checks the stack floor, page and paragraph rounding, DPMI
handle, parent and DS failures, errno, preserved registers and stack.
The exact build reuses the earlier 29-byte DPMI sequence, including
22 compiler bytes. It places the other 356 bytes from `sbrk386.obj`.
The resulting 326 compiler bytes and 59 inline bytes include each
instruction once. Open Watcom's [sbrk386.c](https://github.com/open-watcom/open-watcom-v2/blob/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/clib/heap/c/sbrk386.c)
corroborates the DS read, selector query and resize helpers. Both
members now pass the CodeBuilder service number in C.

## When to keep assembly

Use the [component inventory](BINARY-DEPENDENCIES.md#component-inventory)
with a complete marker report. The README splits active standalone and
inline assembly, including their tables and alignment, into two groups.

- **ASM to keep** has positive historical evidence. Examples include
  Build's rasterizer object, matching inline helpers from `PRAGMAS.H`
  and HMI assembler modules. Eighteen [Watcom assembly members](BINARY-DEPENDENCIES.md#watcom-assembly-evidence)
  have corroborating source declarations and complete binary matches.
  Preserve their instructions, ABI and
  patchable operands in symbolic source.
- **ASM to reconstruct** is the open balance. Check runtime and SDK
  providers first. Prefer rebuilding verified source for matching libraries.
  Revisit C-origin functions in complete translation units. Leave
  unresolved bytes visible even when a compiler trial fails.

A hardware operation may require a small assembly boundary. That alone
does not establish how the surrounding function was written. A missed
compiler match is also insufficient evidence of original assembly.
Prefer completing the module or its native link over chasing isolated
register moves. The checkpoint recomputes both groups from active
ownership and checks the bundled preservation count against the audit.
Selected precompiled libraries are excluded from both groups.

## Inline assembly audit

See [current attribution](C-RESTORATION-PROGRESS.md) for the measured split
between C instructions, compiler tables, inline assembly, standalone
assembly, precompiled libraries and any unattributed bytes. The saved
marker file measures the raw objects. Both exact profiles build all
CODE from source. The [optional library comparison](EXACT-BUILD.md#watcom-105-without-precompiled-code)
can replace standalone assembly ranges. Count those bytes as precompiled
only for that comparison. The compiler instruction total is unchanged.

Start with a successful exact build and its fresh `c.json` and `assembly.json`.
Run with Capstone on Python's import path and use the pinned DOSBox executable.

```powershell
python tools/stage_watcom_markers.py work/restoration-build work/inline-audit --dosbox <DOSBox.exe> --batch-size 128
python tools/report_watcom_markers.py work/restoration-build work/inline-audit work/inline-audit.json
```

For subsequent audits, choose a fresh output directory and add
`--reuse-from work/inline-audit` to the batched stage. Use the previous
retry directory for a retry stage. Reuse requires a completed local build
and a matching `marker-cache.json` receipt. The driver checks DOSBox,
compiler, runner, configuration, flags, instrumented sources, transitive
includes and both output digests. It records both spellings of a staged C
include when the same graph uses its registered DOS alias. Ambiguous
basenames, missing dependencies and damaged pairs force a recompile.
An unchanged stage can reuse all outputs without starting DOSBox.
Omit `--reuse-from` for a fresh build. The complete
`count.bat` plan stays in the directory and the comparison always runs
against the current production objects. These marked objects are for
measurement only.

During exploration, add `--incremental` to `report_watcom_markers.py` to
reuse unchanged object comparisons in the build directory. Every slice
still checks its placement and current diagnostic log. Marker compilation
has a separate `--reuse-from` option. Recompute the final report without
`--incremental` and check the inventory against the verified image.

The first command compiles a disposable source copy with markers around
instruction-emitting Watcom auxiliaries. The report counts original bytes
after checking aligned instructions, branch targets, and relocation operands
against the marked objects. Watcom switch dispatches also require matching
table targets in their original order. Unsupported routines and non-routine CODE spans
remain unattributed in the raw report. The published totals separate verified
compiler tables from unresolved instruction bytes. The production link uses
the original objects.

For small-model graphics, verify the packed table and its six CODE targets
against the banked graphics binder before attributing the surrounding
publics. The table lies outside the public and its 24 bytes must be excluded
from slice offsets. A standalone CS or DS override can prefix a diagnostic
end marker. Count only the prefix byte when the full memory instruction,
remaining instructions and all OMF fields match. A control transfer or
another marker in this case leaves the measurement unresolved.

The default markers can merge at shared branch joins. If the report lists
conflicting or unbalanced markers, retry those objects with distinct
end markers and add the retry directory to the report.

```powershell
python tools/stage_watcom_markers.py work/restoration-build work/inline-retry --dosbox <DOSBox.exe> --batch-size 96 --retry-report work/inline-audit.json
python tools/report_watcom_markers.py work/restoration-build work/inline-audit work/inline-final.json --retry-marker-dir work/inline-retry
```

The retry also separates two pairs of repeated graphics helpers. The
diagnostic marker suffixes keep Watcom from folding their tails after
instrumentation. The ordinary source, flags and linked objects stay the
same. The two planar step callbacks have an inline length byte before
the actual entry, which is independently referenced by eight device
tables per callback. Count the byte and the five-byte rotate and carry
sequence as inline. The compiler supplies the return.

For literal short jumps in the heap and planar code, the marker and
ordinary encodings must agree. The audit rebinds every placement, checks
the original LE targets and decodes the displacement at the linked
address. The target must be an instruction boundary in a registered,
hash-verified C or assembly span. Compiler branches to an adjacent entry
must still reach the exact ends of both diagnostic and ordinary publics.
The audit does not rewrite these branches.

The encounter caller starts after a 160-byte literal pool. Its two markers
shift four branch displacements and later OMF fields. The ordinary context
retains its complete production guards. The diagnostic context independently
pins the instrumented public and fixup records, checks the same literal
prefix and both local references, then uses the normal instruction, branch
and relocation comparison. One complete six-byte invocation lies inside
the 289-byte loop placement.

A placement may cover part of an inline invocation only when both ends
fall on instruction boundaries. In the runtime cases the complete public
and its OMF records are pinned, and the ordinary bytes and fixups are
checked at every placement. A failed check leaves the extent unmeasured.
The raw report groups compiler tables and alignment with unmeasured
instructions. Use its separate `unknown_bytes` and `non_routine_code_bytes`
totals when interpreting the published counts.
