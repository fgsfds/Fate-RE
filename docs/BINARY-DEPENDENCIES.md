# Binary dependencies and source ownership

## What can ship in a final build

Keep the [exact build](EXACT-BUILD.md) working during the move to
[conventional linking](HISTORICAL-LINKING.md). A byte-identical executable,
a source reconstruction and an independent historical link are separate
results.

| Component | Required end state |
| --- | --- |
| Fate game logic, content and data | Rebuild readable C, symbolic assembly and declared data from source. Replace every provisional extract. |
| Build engine, cache and multiplayer | Prefer the closest verified historical sources. Preserve attribution and [Build terms](../BUILDLIC.TXT). Use precompiled snapshots to test versions and ABI. |
| Original hand assembly | Preserve the symbolic routines and data. Emit relocatable objects, including the original instruction encodings, ABI, alignment and patchable operands. |
| Assembly standing in for compiled code | Continue restoring readable C for owned code. Keep inline instructions visible in the accounting. |
| Compiler runtime, standard, graphics, audio and other SDK libraries | Aim for zero precompiled CODE. Prefer verified builds from authorized source. A matching, unmodified vendor library may remain when source is unavailable or fails verification and use of the library is authorized. |
| DOS extender and loader | Prefer the authentic stub processed by the vendor linker and the matching runtime. Distinguish an external runner from bytes inside the executable. |
| Unknown material | Record the range and unresolved evidence. Investigate before assigning a vendor, an original language or source credit. |

A game object lifted from an executable, wrapped in OMF, manufactured for a
link test or represented as opaque byte literals remains temporary. Keep
such inputs in ignored research stages. Record owner, extraction method,
hash, exact scope, missing symbols, replacement task and deletion test.
Block final acceptance while any such dependency is required. Rebuilding a
source unit into a library preserves its source attribution. An OBJ suffix,
an archive entry or a matching checksum alone cannot establish origin.

The fifth README row counts only precompiled library CODE used by the
default build. It excludes font DATA, the DOS stub, build tools and
unselected comparison members. Replacing a library with an existing
assembly fallback changes the provider and increases source assembly.
Only newly verified compiler output counts as additional C.

## Admission and accounting

1. Identify the package, release, patch level, distribution, source or
   supplier status, use terms and SHA-256. Pin configuration, archive,
   member ordinal and payload, including aliases and duplicate names.
   Record compiler flags and segment declarations when known. Mark
   inferences and missing information explicitly.
2. Compare the complete initialized segment. Check public and local symbols,
   calls, ABI, globals, data layout, initializers, BSS, frames, FIXUPP and
   encoded LE records. Use other releases as controls. Correlate inferred
   names across modules and explain competing matches.
3. Link in a separate stage using original libraries, ordinary objects and
   WLINK. Check the actual map, unrequested transitive members, padding and
   order. Keep the original image and extracted placement and relocation
   metadata out of generation. Compare independently afterward.
4. Keep the current owner until the replacement passes whole-image size,
   SHA-256, raw byte and relocation comparisons and the repository gate.
   Remove its old placement and credit in the same change. Verify clean
   builds independently before retiring the packer.
5. Count every stored byte once per build. Separate generated instructions,
   inline and standalone assembly, non-instruction tables and alignment,
   vendor inputs, temporary binary objects and unknowns. Report original
   language evidence separately from current implementation. Keep any
   unmeasured spans visible. Neither candidates nor reused binaries earn
   source credit. Never add overlapping matches or virtual BSS to file size.

Check use and redistribution permissions for each historical package.
Possession, an upstream repository and a hash identify inputs without
granting a redistribution license. Keep research packages outside Git.
Preserve the existing notices and obtain the necessary permissions before
adding or publishing vendor material. These experiments add no binary
packages to the checkout.

## What the comparison projects establish

- Redneck Rampage's [first response](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFILE.LNK)
  searches BUILD.LIB, AUDIO_WF.LIB and MACT386.LIB. The
  [alternate response](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFIL2.LNK)
  names separate engine, cache, assembler and multiplayer objects, plus
  libraries such as SOSW1CR.LIB with FILE directives. Compare the actual
  selection and order when moving an archive member to an explicit object.
- Blood's [QTools](https://github.com/NBlood/Blood-RE/blob/main/qtools/makefile)
  and [Helix](https://github.com/NBlood/Blood-RE/blob/main/helix32/makefile)
  makefiles create WLIB archives from build outputs. The
  [game makefile](https://github.com/NBlood/Blood-RE/blob/main/blood/makefile)
  combines those with explicit drivers, engine and variant-specific
  objects, graphics, audio and SDK libraries. Trace the rules producing
  each object and retain source-built libraries in the source count.

The recipes demonstrate useful layouts. Their dependency choices, exact
identity, license rights and the origin of unexplained objects need separate
evidence. No Fate-specific extraction is legitimized by another project's
link recipe.

## Production dependencies

- The [font inventory](../tools/data/matching-graphics-font-dependency.json)
  pins the available Watcom 10.5 GRAPH.LIB and three full members.
  The same member hashes occur in the tested Watcom 10.0 GRAPH.LIB.
  The 2,598-byte standard font, 3,224-byte 8x8 member and 3,584-byte
  Hercules font provide 9,406 bytes of stored DATA. The 8x8 member has two
  segment-local 80386 FIXUPP entries and fourteen trailing zero bytes.
  [The reader](../tools/graphics_font_dependency.py) binds both from the
  member, including its addends, and checks the complete payload and LE
  targets. This retired two assembly fragments and moved 22 bytes from
  source DATA to dependency DATA. The packer still encodes the ordered LE
  table. The independent link lets WLINK generate those references.
- The [DOS prefix](RECONSTRUCTION.md) currently comes from a pinned
  10,832-byte image. Watcom 10.0a WSTUB.EXE is 10,822 bytes before linking.
  WLINK produces the exact prepared prefix without any game image. The
  bundled DOS4GW.EXE matches the tested distribution by SHA-256 and is a
  separate executable. It contributes zero bytes to FATE.EXE.
- Both exact builds take all CODE from C and assembly source. The
  [comparison libraries](#complete-library-matches) verify provenance.
  Selecting them explicitly produces a separate comparison image.

## Component inventory

Full validation saves a disjoint, byte-addressed inventory in the build
directory as `components.json`. It checks every file byte from zero to
741,347. C objects remain unmeasured until a
[marker report](RECONSTRUCTION.md#inline-assembly-audit) pins the exact
compiler inventory from that build. Run the measured audit separately.

```powershell
python tools/component_inventory.py work/restoration-build --markers work/inline-final.json --output work/measured-components.json
```

The [auditor](../tools/component_inventory.py) requires a current source
manifest and fresh assembly binaries. It splits intervals at marker,
component and file boundaries. Each interval identifies a production
source or dependency, implementation, component, basis and remaining work.
Compiler flags are the current build flags. They establish no historical
version. The generated file includes an independent list of virtual claims.
The [coverage report](C-RESTORATION-PROGRESS.md) tracks changing measurements.

The auditor rebinds the comparison libraries and verifies the selected
ranges against the built image and assembly owners. `comparison_library_code`
lists those candidates. `default_library_code` and `selected_library_code`
describe the default and current profile respectively. Both are empty for
the two source builds. The `library_provider` and `library_member` fields
identify alternatives. Only a `library_role` of `default` moves bytes out
of the standalone assembly total. Library matches earn no C credit by
themselves.

### Complete library matches

The auditor also compares the full CODE of each pinned member against
both rebuilt images. It verifies the archive and member hashes, public
symbols, OMF fields and rebound bytes, then checks LE sites, object classes
and targets. Relative calls must match the image and have no LE pointer.
The `library_match` field records this evidence without changing the source
owner. Both exact profiles build all 18,844 matched bytes from source.
The [optional library comparison](EXACT-BUILD.md#watcom-105-without-precompiled-code)
substitutes library bytes only where standalone assembly supplies CODE.

| Archive | Members | Matched CODE | Library in comparison | Source in comparison | OMF fields | LE sites |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GRAPH.LIB | 7 | 4,456 | 3,035 | 1,421 | 140 | 122 |
| CLIB3R.LIB | 4 | 1,550 | 1,083 | 467 | 3 | 2 |
| EMU387.LIB | 1 | 12,838 | 4,877 | 7,961 | 692 | 400 |
| Total | 12 | 18,844 | 8,995 | 9,849 | 835 | 524 |

In the default build, these matches comprise 6,768 compiler instruction
bytes, 1,732 compiler table or alignment bytes, 1,349 inline assembly
bytes and 8,995 standalone assembly bytes. Only the first group counts
as restored C. Switching to the comparison moves the standalone bytes
to precompiled CODE and leaves the other three groups intact.
Matching CODE alone cannot identify the historical compiler release.

### Watcom assembly evidence

The [evidence list](../tools/data/watcom-assembly-evidence.json) pairs
18 exact member hashes with 130 public names across two Open Watcom revisions.
The names identify assembly implementations of the DOS I/O, interrupt
and floating-point helpers, seven graphics modules and the x87 emulator.
The [graphics build rules](https://github.com/open-watcom/open-watcom-v2/blob/9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8/bld/graphlib/fix/master.mif#L82-L98)
prefix the four math names with `_GR`. The [emulator](https://github.com/open-watcom/open-watcom-v2/blob/9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8/bld/fpuemu/386/asm/emu387.asm#L103)
includes the assembly file declaring all three interrupt entries.

The inventory counts assembly in these matches toward **ASM to keep**
only after checking each complete member, fixups and LE targets. This
covers 10,658 standalone bytes including 79 bytes of tables and alignment,
plus 1,259 inline assembly bytes. The two
MATH387R members contribute 593 of the standalone bytes. The audit
checks hashes of their complete bound CODE and all 36 absolute LE sites
separately from the bundled archives. Their [startup](../src/runtime/fpu_startup.asm)
and [conversion](../src/runtime/chp.asm) sources also reproduce the
initialized sections and all 40 OMF fields in the menu trial. Existing C and
tables keep their owners. The later sources corroborate implementation
language without establishing a specific original release. The
[allocator](https://github.com/open-watcom/open-watcom-v2/blob/9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8/bld/clib/heap/c/mem.c)
has a later C implementation. Its 51 standalone and 90 inline bytes stay
under review.

The [first Open Watcom check-in](https://github.com/open-watcom/open-watcom-v2/tree/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/clib)
retains the original public spellings for [x87 setup](https://github.com/open-watcom/open-watcom-v2/blob/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/clib/fpu/a/ini87386.asm#L38)
and [DOS spawn](https://github.com/open-watcom/open-watcom-v2/blob/6b9cb4438959d845a2b4dd4bf19f7908ecd608e9/bld/clib/process/a/spawn386.asm).
The 10.0a CRT check covers every public in the following CODE segments.
It checks both segment hashes for the startup member and counts it once.

| Member | CODE bytes | Public CODE names | OMF fields in CODE | LE sites in CODE |
| --- | ---: | ---: | ---: | ---: |
| `cstrt386` including `BEGTEXT` | 743 | 5 | 34 | 31 |
| `spawn386` | 206 | 1 | 20 | 19 |
| `__stos` | 163 | 2 | 0 | 0 |
| `stk386` | 72 | 4 | 5 | 4 |
| `ini87386` | 39 | 1 | 0 | 0 |
| Total | 1,223 | 13 | 59 | 54 |

The two exact profiles keep all 102 bytes already compiled from C in the
fill and stack members. Of the other 1,121 bytes, 1,113 are standalone
instructions and eight are alignment. The [menu trial](../experiments/conventional/README.md#source-built-runtime-assembly)
also verifies the stack selector's initializer in DATA.

To repeat all checks offline, use Open Watcom v2 revisions
`9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8` for the first 13 members
and `6b9cb4438959d845a2b4dd4bf19f7908ecd608e9` for these five.
The checker normalizes line endings and trailing whitespace before
hashing the sources.

```powershell
python tools/watcom_assembly.py C:/sources/open-watcom-v2 --early-clib C:/sources/open-watcom-initial
```

Add `--math PATH/TO/MATH387R.LIB --crt PATH/TO/DOS/CLIB3R.LIB` to
rebind the complete segments from authorized 10.0a media. The source
build requires neither extra archive.

### Stored regions

| Stored region | File offset | Bytes | How produced |
| --- | ---: | ---: | --- |
| Prepared DOS stub | 0 | 10,832 | Pinned binary, reproduced by the 10.0a control |
| LE metadata and alignment | 0x2a50 | 207,792 | Production packer, including fixup tables |
| CODE | 0x35600 | 414,639 | Verified C and assembler placements |
| CODE page padding | 0x9a9af | 3,153 | Packer |
| DATA | 0x9b600 | 104,931 | 95,525 source-supplied bytes and 9,406 retained library bytes |

The 2,558,237 virtual bytes beyond stored DATA include reservations and
stack. They contribute zero file bytes. The production build has no
extracted game OBJ input. Unidentified declarations and raw fields still
need review. A source file path is a role hint unless other evidence
establishes provenance. A source role alone cannot identify a vendor.

The [video constants](../src/engine/video_messages.c) are 696 bytes
of initialized source DATA at `DS:0x1944`. The two exact builds and
the renderer trial compile them from C. The [table check](../tools/verify_plain_data.py)
compares the bytes and 22 symbols and rejects any unexpected pointer.
The period rasterizer object remains an optional comparison input.

## Direct use of Build objects

A supplied engine OBJ can be used directly when the distribution and
project terms allow it. This is a different case from lifting a function
out of FATE.EXE. Prefer the closest available source for the restoration
track. Keep verified external inputs eligible for the historical link,
especially when a corresponding source revision is unavailable. They
receive zero source credit in a build using them. Keep the existing
readable Build sources and their licenses.

The following unmodified objects come from the
[pinned Witchaven II source release](https://github.com/willtate/whaven2/tree/e7d4cdcc9f0d515e6f6393194471233379beca5c/SRC).
The local Git blob IDs match that revision. The
[member ledger](../tools/data/historical-members.json) pins SHA-256
values and the [link test](../experiments/probe_build.py) checks all
four inputs. The available engine releases provide related source, but
the exact build settings and original source snapshot remain unproven.

| Object | Fate CODE start | CODE | FIXUPP | CONST | DATA | BSS base in DGROUP | BSS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CACHE1D.OBJ | 0x40c49 | 2,273 | 180 | 387 | 281 | 0x17aba4 | 49,428 |
| MULTI.OBJ | 0x4152a | 8,928 | 623 | 118 | 778 | 0x186cb8 | 38,406 |
| ENGINE.OBJ | 0x4380a | 116,475 | 6,054 | 696 | 428 | 0x1902c0 | 1,019,676 |
| A.OBJ | 0x73ff0 | 5,055 | 399 | 0 | 0 | none | 0 |

The module headers name cache1d.c, multi.c, engine.c and a.asm.
A.OBJ is assembly evidence, including alignment and self-references.
Its OMF frames explicitly name their segment or external target. The
first three objects supply six initialized segments at bases inferred
from the references. Each segment matches at that base. The 281-byte
cache block alone occurs twice, so a substring search cannot place it.
The 1,107,510 BSS bytes are reservations inferred from symbols, extents
and references. MULTI's 384-byte serial and IPX buffers contain 185 and
78 instruction bytes respectively. The remainder is state and padding.
These instructions are outside CODE.

Run with an authorized local copy of the four files and
[the pinned DOS toolchain](HISTORICAL-LINKING.md#dos4g-controls-with-watcom-100a).

These controls were verified with matching-decomp 2.5.25. Set `$rekit`
once for all examples below. Use the active release of the local plugin.

```powershell
$cache = "$HOME/.codex/plugins/cache/decomp-tools/matching-decomp"
$release = Get-ChildItem -LiteralPath $cache -Directory |
    Where-Object { $_.Name -match '^\d+\.\d+\.\d+$' } |
    Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1
$rekit = Join-Path $release.FullName 'scripts/rekit.py'
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --reference work/reference.exe
```

The command compiles the unchanged 1,347-byte
[Fate timer](../src/fate/faketimerhandler.c) with /4r /s /or /bt=dos.
The callback uses the declared multiplayer globals and getoutputcirclesize.
Watcom 10.0a requires the older pack(1) and pack() directives. The
production 10.5 compiler accepts them as well. A separate link-only test
host supplies main, state and three empty I/O callbacks. These fixtures
are outside the release. Never run the test executable.

WLINK loads the supplied modules with system dos4g. The result is a
222,721-byte control with 6,873 LE records. All 457 public definitions
and 435 external names across the four inputs and timer resolve in its
map. The optional reference is read only after linking. It confirms the
same 7,396 OMF fields, including 140 from the timer, in a different layout.
The verifier resolves 388 external names within the five inputs and
checks the other 47 against existing symbols and runtime members. It
stores a comparison beside the map. OMF references include relative
calls that need no LE record. Full executable equivalence remains open.

### Input and packet control

With matching-decomp 2.5.154 or later, run

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --inputs
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --inputs --reference work/reference.exe
```

This link replaces the host's three empty callbacks. It compiles the
same five functions and the [mouse defaults](../src/fate/mouse_defaults.c)
from the source tree without rewriting names. Both compiler versions
use the same packet reader. The [test state](../experiments/input_host.c)
supplies the remaining input globals. Its layout is local to the probe.

| Game function | CODE bytes | OMF references |
| --- | ---: | ---: |
| [Timer](../src/fate/faketimerhandler.c) | 1,347 | 140 |
| [Input collection](../src/fate/collect_input.c) | 3,097 | 281 |
| [Snapshot](../src/fate/input_snapshot.c) | 129 | 15 |
| [Mouse scaling](../src/fate/mouse_scale.c) | 61 | 4 |
| [Packet reception](../src/fate/receive_packets.c) | 916 | 69 |
| **Total** | **5,550** | **509** |

The compiler generates every mouse scaling instruction. WLINK produces a
250,269-byte control with 7,713 LE records at 7,709 sites. All ten objects
match in the map and in the separate reference scan. The nine CODE
segments have 461 public definitions, 526 external names and 7,765 OMF
references. Two more public symbols belong to the eight-byte DATA object.
The verifier checks all five call sequences and the 132 external names
outside the CODE segments against known symbols.

The two adjacent 1.0 floats occur twice in the game. The plugin's
`omf-candidates --peer-data` uses the two named operands at offsets 10 and
36 in the mouse code to select DS offsets 0x13A81 and 0x13A85.
`build-comparison.json` records the other byte match and both references.
The control link provides an independent map check at another address.
The reference executable is read only after WLINK finishes.

#### Mouse scaling and runtime demand

With both Watcom compilers, `*x *= mouse_x_scale` generates the original
duplicate and drop on the x87 stack. The former helper declarations
also requested `_fltused_` without a CODE operand. Removing them kept
all 61 bytes and four bindings but changed library selection in the
isolated input link. WLINK then produced 250,123 bytes and 7,692 LE
records. Requesting `_fltused_` alone restored the size and record count,
but selected the formatting support before the startup code.

In the input experiment only, WLINK `reference` directives request
`_cstart_`, `__CHP` and `_fltused_` in that order. This reproduced the
earlier map selection and the entire 250,269-byte control, SHA-256
`0067ee0a501fe4f13225b17df2eeaea74fb77664aead11e6060f1fc37c5d5a0b`.
The full game may demand these symbols through other modules. Test its
own link independently.

### Door and animation control

Use the same plugin and the pinned Capstone environment for this
optional extension. The same command without `--reference` constructs and
checks the isolated link without reading any game image.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --doors --reference work/reference.exe
```

This run compiles the timer, [sector activation](../src/fate/sector_activation.c),
[animation](../src/fate/animation.c) and [interpolation](../src/fate/interpolation.c)
with DOS WCC386 10.0a. The link-only host declares 26 boards with 32 slots,
consistent with the [saved array lengths](../src/fate/save_read_fields.c).
It supplies state and empty sound and item callbacks. The linker uses the
four unchanged Build objects for engine symbols, including `_sector`,
`_wall`, `krand_` and `nextsectorneighborz_`. The game objects resolve
`getanimationgoal_`, `setanimation_` and `setinterpolation_` between them.

The 228,353-byte control has 7,041 LE records and SHA-256
`fc428a3f1e000d32bf36838f504e75e1bf4e400a84eea65fec7eb23c43b19be4`.
The map and OMF checks cover 463 public definitions, 461 referenced
names and 7,597 fixups across eight objects. In the post-link comparison,
seven complete objects match the game after binding. The eighth,
`door.obj`, has all 141 absolute sites and targets and the same call
destinations. Six stack displacements differ. Four first-wall accesses
and two tag accesses exchange ESP+44 and ESP+48. The comparison records
this separately as `near_match` with `bytes_equal` false.

The production build uses [ten unchanged blocks](../tools/sector_activation.py)
from two compilations of the same function. The frame variant gets the
stack slots right but adds two bytes to the closing path. Both whole
objects also run in the [sector fixture](../tools/check_sector_activation.py).
Recovering a single exact compiler layout remains a separate task.

### Actor control

Run this control separately with the same local dependencies. The first
command needs no Fate executable. The optional comparison runs only after
the independent link.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --actors
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --actors --reference work/reference.exe
```

WCC386 10.0a compiles the timer, [dispatcher](../src/fate/actor_dispatch.c)
and four restored behavior modules. [The host](../experiments/actor_host.c)
provides link-only storage and callbacks for the rest of the game.
The original four Build objects supply the engine data and functions.
Both commands produced the same 235,013-byte control with 7,360 LE records
and SHA-256 `ea0711625bb50ff5a7a4eedacfa49b691fc98c465a08f2dc1c2e9c9966014884`.
Across ten objects the checks cover 462 public definitions, 496 referenced
names and 7,979 fixups. The Build palette ends where the sector array begins.
Neither the control image nor its host contributes game source credit.

Six complete objects match the pinned game after binding. The dispatcher
uses `_sprite` with four field addends and one `_actor_tiles` table of 501
nine-word rows. Its unsigned byte thresholds preserve the three profile
comparisons in AH. Without the casts 10.0a widens AH into EDI and emits
649 bytes. The corrected 10.0a and 10.5 objects reproduce the same 647
bytes, 31 DATA sites and 22 calls. The [dispatcher fixture](../tools/check_actor_dispatch.py)
also checks the external names, field offsets and 368 behavior cases.

Four complete behavior objects still differ. The post-link comparison
checks the following target counts with multiplicity and the exact call
sequence. Neither test establishes identical locations for the operands.

| Source | Original bytes | 10.0a bytes | DATA references | Calls |
| --- | ---: | ---: | ---: | ---: |
| [Close movement](../src/fate/actor_profile_one_mode_one.c) | 2,550 | 2,564 | 156 | 23 |
| [Ranged movement](../src/fate/actor_profile_one_mode_two.c) | 1,718 | 1,713 | 89 | 14 |
| [Profile-two movement](../src/fate/actor_profile_two_mode_one.c) | 2,241 | 2,241 | 132 | 21 |
| [Profile-two pursuit](../src/fate/actor_profile_two_mode_two.c) | 1,515 | 1,515 | 83 | 12 |

The close movement row measures the default 10.0a object in the independent
link. The exact build [places](../tools/actor_profile_one.py) 2,037 bytes
from the default 10.5 compilation, 13 from its existing sidestep helper
and 500 from four more complete compilations of the same C function.
All 2,550 bytes are compiler instructions. The [fixture](../tools/check_actor_profile_one.py)
checks every conditional site, ordered stores and calls in 151 cases per
build, then checks the combined code and its 156 DATA operands. A single
compilation of the function still differs from the original.

The profile-two movement object has the right size and 1,010 differing byte positions
after binding. Small shifts in instruction offsets affect many subsequent
positions. The [five complete compilations](../tools/actor_profile_two_movement.py)
use separate symbols for profile two's action, last frame clock and frame
counter. The [fixture](../tools/check_actor_profile_two_movement.py) exercises
these arrays and checks every conditional branch site. The independent
control links only the default compilation.

The complete pursuit object has 40 differing bytes after binding. The
two compilers agree on its CODE and symbolic fixups. The unmatched
register assignments and stack offsets therefore survive the compiler
version change. In the exact build, two other compilations provide
the remaining instruction runs. The [behavior checks](../tools/check_actor_profile_two_mode_two.py)
also cover the original stack slot for the sector hint and the two-attempt limit.

The pinned CLIB3R member for `rand_` has one placement at a public address
of `0x602d0`. The seven-byte `abs_` and `labs_` implementations both match
`0x602c3` and `0x6032c`. WLINK identifies each provider in the control
map. Keep the original names provisional until independent caller or order
evidence distinguishes the two sites.

### Actor patrol and movement control

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --patrols
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --patrols --reference work/reference.exe
```

This extends the [actor control](#actor-control) with the seven
[patrol functions](../src/fate/actor_patrol.c), [movement and turning](../src/fate/actor_movement.c)
and [initialized actor state](../src/fate/actor_initial_state.c).
The link-only host still provides other callbacks and uninitialized arrays.
Both invocations produced the same 255,365-byte DOS/4G control with
8,082 LE records at 8,077 sites and SHA-256
`20507898d08995a7f68963ceb5870f60e8f67d2c66a52bfde670cdb1b0fbd8ba`.
The game executable is read only after the link when requested.

| Evidence | WLINK control | Complete matches in Fate |
| --- | ---: | ---: |
| Game CODE objects | 14 | 10 |
| Game CODE bytes | 21,627 | 13,594 |
| Actor DATA bytes | 2,431 | 2,431 |
| OMF fixups including four Build objects | 8,886 | 8,356 |

The map confirms 19 placements, 483 publics including 13 DATA names,
and 501 referenced names. The dispatcher calls each compiled patrol
once. All seven patrols and two ranged routines call the compiled
movement function. The check follows 30 references to shared DATA,
including both coordinates of each waypoint. In the original, 21 of
those references belong to the ten matching objects. The four differing
behaviors remain subject to the [separate layout checks](#actor-control).
These figures overlap the exact build and add no source credit.

### Pickup and text archive control

This control adds eight whole objects to the timer and the four unmodified
Build objects. Use the same pinned 10.0a distribution and plugin.
The optional comparison runs after WLINK exits.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --pickups
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --pickups --reference work/reference.exe
```

Both commands produce a 228,441-byte DOS/4G image with 7,083 LE records and
SHA-256 `9aca0bbbdaeaffea1be1eea5f069b41252412fdb67715987c04d9b763a7b6a57`.

In this control and its eight extensions, `itemsel.obj` supplies 76 bytes of
text strings and `frameprf.obj` supplies the 10 bytes for `TERM` and `.map`.
Five public definitions account for those 86 bytes. Together with the four
engine objects they supply 2,774 stored DATA bytes. The host uses the real
archive close routine and shares the board name and input queue with the
map loaders when those are present. The frame caller uses the map loader's
teardown names so the loader keeps its Watcom register declarations.

All nine controls compile `reclook.obj` separately.
All three lookups now use the same template base with field offsets 9, 29
and 29. Rebuilding with the earlier shifted view moved only three absolute
operands and their LE targets by nine bytes in each image. The conventional
build links these functions as part of `sprmake.obj`.

The [host](../experiments/pickup_host.c) provides link-only state and empty
callbacks. Never ship or execute the control. The independent link checks
the providers and addresses of 479 public definitions and 529 referenced
names in the WLINK map. The optional comparison confirms 13 whole CODE
segments with 7,670 symbolic references, including 123 names resolved
outside these objects. It uses the game's own bindings for that comparison.

| Game object | Target address | CODE bytes | FIXUPP |
| --- | ---: | ---: | ---: |
| statadj | 0x1092e | 203 | 16 |
| reclook | 0x10f9f | 212 | 14 |
| gamerr | 0x26a03 | 39 | 5 |
| pickup | 0x2944b | 2,185 | 114 |
| tick | 0x31ec4 | 1,347 | 140 |
| distime | 0x35415 | 97 | 0 |
| itemsel | 0x3803e | 334 | 32 |
| frameprf | 0x3b34d | 700 | 81 |
| crushvw | 0x40b14 | 109 | 12 |

The [text archive](../src/fate/text_selection.c) was split across different
units. Ordering open, close and select together yields all 334 bytes.
The compiler now refers to one 46-byte record and uses a +4 addend for its
message. The [test](../tools/check_text_archive.py) exercises the inclusive
upper bound, cached selections, short reads and the real timer conversion.
Grouping inventory refresh with [sector pickups](../src/fate/sprite_interaction.c)
and list removal with [record lookup](../src/fate/record_lookups.c) yields
two more contiguous objects. The frame loop shares timer enable state with
the real tick callback. Both 10.0a and 10.5 accept these arrangements.
Their byte equality supports the grouping. Original file boundaries remain
unconfirmed.

The control's `build-comparison.json` records a separate CLIB3R audit.
Of 394 members, 333 had comparable _TEXT segments. Sixty produced candidate
placements and 57 had matching WLINK providers and symbol addresses.
The startup code references _edata and _end, which are absent from this
map. The noefgfmt hit lacks a checkable CODE public and the nomem public
is absent. Retain all three findings for review. The control's map does
not identify the original game's runtime providers.

A [separate board trial](../experiments/conventional/README.md#linked-board-updates)
now distinguishes the two 18-byte candidates using the complete diagnostic
and both initialized callback pointers. The pointers name a private handler
in `noefgfmt`. That module, `d_getvec`, `d_setvec`, `fprtf` and `xmsg`
come from source in the board trial and both exact builds. The optional
10.0a archive comparison contributes no bytes to those five objects.

### Initial and destination map control

With the same `$rekit` and inputs as the [direct link](#direct-use-of-build-objects),
add both map loaders, interpolation and pan registration to the pickup
control. The [additional host](../experiments/board_host.c) supplies test
storage and unresolved callbacks. Never ship or run this executable.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --boards
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --boards --reference work/reference.exe
```

Both commands produce a 241,753-byte DOS/4G image with SHA-256
`d2c9462baed6f2cc8c84c5e369bd7e2e1e15546df54c0fd6651ddedb706eee71`.
The 7,611 LE records cover 7,608 distinct sites, including three fields
that cross pages. WLINK resolves 8,255 OMF references across four original
Build and 13 complete game objects. The map confirms 485 public definitions,
628 referenced names and 58 of 61 runtime candidates. The three outstanding
runtime cases are the same as in the pickup control.

| Added object | Compiled CODE | FIXUPP | Original comparison |
| --- | ---: | ---: | --- |
| interp | 200 | 20 | Whole segment matches |
| panreg | 73 | 9 | Whole segment matches |
| boardset | 3,203 | 269 | 3,204 original bytes, all 243 data targets and 26 calls agree |
| destload | 3,258 | 287 | 3,259 original bytes, all 259 data targets and 27 calls agree, one extra load of the revolving-sector count |

The [initial](../src/fate/board_setup.c) and
[destination](../src/fate/board_loader.c) loaders use the actual
`loadboard_` public from ENGINE.OBJ at 0x49f89 in Fate. The destination
loop increments its index before subscripting. It shares ordinary player
arrays with startup. Watcom supplies nine −4 and seven −2 OMF addends
for those accesses. This removes the separate symbols previously used
for addresses just before the arrays.

All 11 smaller game objects match as complete segments, totaling 5,499
bytes. The two default loader objects have matching CODE and symbolic
fixup records across Watcom 10.0a and 10.5. Neither reproduces its original
instruction layout in one compilation. The exact build still selects
whole instructions from multiple complete compilations. These experiments
supply no additional source coverage.

### Board entry control

Link the [player initializer](../src/fate/initialize_board_entry.c),
[visibility pass](../src/fate/finalize_board_state.c) and
[board buffers](../src/fate/board_buffers.c) with the board control.
Use the same compiler, engine objects and plugin. This is a link-only
test. The host still supplies missing game state and callbacks.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --board-entry
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --board-entry --reference work/reference.exe
```

WLINK produces a 242,265-byte image with SHA-256
`9e3f8ceab6c2f0dd37dae2dbbe85fc8720c3ac6a741a57236279df9be75f2b41`.
Its 7,685 LE records cover 7,677 sites. Four unmodified engine objects and
15 game objects contribute 8,332 OMF bindings. The map confirms all 491
public definitions and 631 referenced names. The 15 game objects account
for 13,224 CODE bytes. The runtime check corroborates 58 of 61 candidates.

The host replaces the empty player callback with a 256-byte scratch array.
The destination loader now calls the compiled function. The loader, startup
and initializer agree on a signed 16-bit player number. WLINK resolves
the seven palette branches and the indexed jump back to the table. The
public starts after the 28-byte table. The 513-byte body references player
state and the shared sprite positions. All 23 DATA operands agree, including
the seven palette addends of 191. `ENGINE.OBJ` supplies both `insertsprite_`
and `makepalookup_` along with `_sprite` and `_show2dsprite`.

The startup loader calls the 723-byte visibility pass. WLINK resolves all
six `loadtile_` calls to the engine and all 38 DATA operands, including
the negative displacements in the queue and bitmap loops. Both loaders
use the floor and drag lists. The timer uses the packet after the queue.
The four arrays share a 2,754-byte uninitialized segment with offsets 0,
128, 160 and 2,208. Changing local names affected the order in Watcom trials. The
experiment preserves the tested names and assigns the public names
separately. WLINK chooses the base. The reference check independently
places the segment at DATA + 0x1de48 and checks all four public offsets.

The separate reference comparison confirms 13 whole game objects totaling
6,763 bytes, including the initializer and visibility pass. The two loaders
still need the split compilations described above. The exact build already
counts both functions and the initializer table. The new storage is virtual
and adds no executable bytes.

### Sprite motion control

The motion control adds four restored modules to the map control. Use
the same local toolchain, unmodified Build objects and plugin as for
[direct linking](#direct-use-of-build-objects). This is a link-only test.
The [host](../experiments/motion_host.c) supplies missing state and callbacks.
Do not run or distribute its executable.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --motion
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --motion --reference work/reference.exe
```

Both runs produced a 264,027-byte DOS/4G image with SHA-256
`2ce03d3f02ab7554f98d65ae73baa9d87afab4ad428d6cf3c2e474314cca475f`.
Its 8,264 LE records cover 8,260 sites. The WLINK map confirmed 489
public definitions, 647 referenced names and 8,492 OMF bindings across
17 game and four Build objects. The map corroborates 63 of 66 candidate
CLIB3R placements. The three exceptions are unchanged from the board
control. The linker also resolved `__CHP` to MATH387R's 29-byte
`fchop` member. It matches Fate at 0x60304.

| Added object | CODE | FIXUPP | Comparison with Fate |
| --- | ---: | ---: | --- |
| `event.obj` | 81 | 10 | Whole segment matches at 0x10f4e |
| `playproj.obj` | 1,347 | 54 | 40 data targets and 14 calls agree |
| `actshot.obj` | 1,841 | 82 | 55 data targets, 20 calls and all seven local CODE references agree, including the 24-byte switch table |
| `movphys.obj` | 1,343 | 91 | 80 data targets and 11 calls agree |

Twelve game objects now match whole segments totaling 5,580 bytes.
Both map loaders and the three longer sprite routines still differ in
instruction layout. The comparison checks the ordered calls and the
multiset of external data targets. The seven local references also match
at the original sites. The exact build continues to use complete compiler
contexts for those routines. The control earns no additional source credit.

The [probe](../experiments/probe_build.py) gives shared globals and
callbacks common C names before compiling. For example, the two sprite
producers clear bits in ENGINE.OBJ's `show2dsprite` and save the initial
position in the board loader's `frame_sprite_positions`. The reference
comparison validates those names after linking. Renaming is scoped to
the relevant source files. No object or executable is patched.

Watcom 10.0a rejects the push/pop form of the packing pragma here. A
one-byte packing setting and a four-byte event size assertion work on
both versions. With unsigned int bounds the older compiler widens
the player selector and emits 1,344 CODE bytes. Explicit unsigned short
bounds keep the two comparisons in SI. The default player, actor and
motion objects then reproduce the 10.5 CODE and ordered symbolic records
under 10.0a after accounting for the shared names.

### Frame and table control

The `--frames` control adds `wanim.obj` and `framedat.obj` to the
[sprite motion control](#sprite-motion-control). It requires the
`omf-candidates --data` command in matching-decomp 2.5.29 or later.
The control uses temporary definitions of outside state and callbacks.
Keep its executable in the private stage and never run it.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --frames
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --frames --reference work/reference.exe
```

Both links produced 270,735 bytes with SHA-256
`ba1ed046aef7a2e08984d1b406b332baf94efed9857a9ae486fea6f8fa3438c1`.
WLINK emitted 8,385 LE records at 8,379 sites. Its map corroborates 490
public definitions, 661 referenced names and 8,612 OMF bindings across
18 game CODE objects and four Build objects. The separate DATA scan
confirms all ten public definitions from the 1,076-byte table object.
It excludes the unstored tail of the LE object.

The frame control and its four extensions read the button word through
`frame_current_input[0]` at offset 3. The host no longer allocates another
two bytes for this field. The map and OMF checks confirm the shared input
provider.

The [animation function](../src/fate/weapon_animation.c) compiles to
1,307 bytes with 119 DATA references and one call resolved by
`playproj.obj`. Its two frame lookups use the board 7 array symbol with
addends of 30 and 32. The first reads the final trigger sector and the
second reads the first Y coordinate. The other 16 table references
resolve to the animation definitions. All 18 agree with the independently
located [table object](../src/fate/level_animation_data.c) in both images.

| Input | WLINK trial | Original |
| --- | --- | --- |
| `wanim.obj` CODE address | `0x14148` | `0x29cd4` |
| `framedat.obj` DATA offset | `0x574` | `0x127f4` |

Thirteen game CODE objects match complete segments in the original,
totaling 6,887 bytes. Five retain the layout differences described above.
The post-link comparison checks the clock, action and displayed-slot
aliases against the original. The new control adds no production binary
input or extra source credit.

### Sequence and diagnostic control

The `--sequences` control extends [the frame control](#frame-and-table-control).
It compiles the sequence starter, advancement, movement-list insertion,
sequence initialization and ten diagnostic arrays. The link-only host
provides outside state. The control uses the real starter and diagnostic
symbols in place of the host's earlier stand-ins.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --sequences
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --sequences --reference work/reference.exe
```

Both invocations produced 301,839 bytes with SHA-256
`a47130152e5b5b4b1e6485461ce5b5d40e33b8363235089cd5ceae90a89579b5`.
WLINK emitted 10,423 LE records at 10,410 sites. The CODE scan verifies
10,660 OMF bindings, 494 public definitions and 667 referenced names
across 22 game objects and four unmodified Build objects. The 22 game
objects supply 37,309 bytes in the test image. Sixteen of them also
match complete CODE segments in the game, totaling 25,292 bytes.

| New object | WLINK trial | Game | Result |
| --- | ---: | ---: | --- |
| `startseq.obj` | `0x1464c` | `0x11fdd` | 1,025 compiled bytes versus 1,017 in the game |
| `advance.obj` | `0x14a4d` | `0x123d6` | 203 bytes and 17 bindings match |
| `add.obj` | `0x14b18` | `0x134c2` | 88 bytes and 10 bindings match |
| `initseq.obj` | `0x14b70` | `0x3b609` | 18,114 bytes and 1,956 bindings match |
| `seqtexts.obj` | DATA + `0x9a8` | DATA + `0x108` | 384 bytes and all ten public offsets match |

Watcom 10.0a issues one extra reference to the sprite flags at offset 12.
The post-link check verifies the other 50 DATA targets with multiplicity
and all 14 calls in order. The starter differs in layout and contributes
zero to the complete-object match count. The production build uses two
Watcom 10.5 schedules of the same C function. The `/3r /s /ot` pass supplies
the six movement argument bytes in the original order. The `/4r /s /or`
object supplies the other 1,011 bytes and all linked fields.

Together the two DATA objects match 1,460 initialized bytes. Seven
linked CODE objects address eight messages. Five references remain
in the complete CODE matches against the game. The separate production
[check](../tools/verify_sequence_messages.py) covers all ten messages
in nine objects, including the floating sprite and terminal callers
outside this link. These results overlap the existing production counts.

### Teleport and board saving control

The `--teleports` control extends the [sequence link](#sequence-and-diagnostic-control).
Use matching-decomp 2.5.32 or later. Its `omf-candidates --with-data`
option checks references and separately compiled providers in one scan.
The host supplies unlinked state and callbacks. The animation count now
comes from the initialized table. Build supplies `saveboard_`, collision,
angle and sector routines. The two terminal distance calls use Watcom
`labs_`. The map proves the provider in this test image. An identical
`abs_` body leaves the game's historical library assignment open.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --teleports
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --teleports --reference work/reference.exe
```

Both commands produced 310,823 bytes with SHA-256
`14007e00816fc53c01d1b5511958af71eec4463d1f5ab1dc93251eaa177f5ee0`.
WLINK wrote 10,502 LE records at 10,495 sites. The map corroborates
26 game CODE objects, four Build objects and three game DATA objects.
The CODE scan checks 10,766 OMF bindings, 498 public definitions and
689 referenced names. The three DATA objects add 31 public definitions.

| New object | WLINK trial | Game | Match |
| --- | ---: | ---: | --- |
| `telterm.obj` | `0x19243` | `0x13d9f` | 334 bytes and 29 bindings |
| `savboard.obj` | `0x19391` | `0x13eed` | 349 bytes and 33 bindings |
| `spawnpos.obj` | `0x194ee` | `0x2e5fc` | 507 bytes and 18 bindings |
| `telepdst.obj` | `0x196e9` | `0x2e7f7` | 501 bytes and 26 bindings |
| `termdata.obj` | DATA + `0xb28` | DATA + `0x3e04` | 3,864 bytes and 11 public offsets |

The first two functions are adjacent in both images, as are the last
two. The scan resolves all six record fields to the terminal array
and the board writer's counter to `_animatecnt`. Both map loaders use
that same counter in the trial. Their layouts still differ in the game.

The 26 game CODE objects contribute 39,000 bytes to the trial. Twenty
match complete CODE segments in the game, totaling 26,983 bytes. The
two map loaders, three motion modules and sequence starter remain
partial comparisons. The three DATA objects match 5,324 initialized
bytes. These results overlap the production source totals.

## Sprite view and gameplay frame control

The `--sprite-view` control extends the [teleport and board saving control](#teleport-and-board-saving-control).
Use matching-decomp 2.5.34 or later to check storage aliases. The compiler
and linker have no access to the reference image through the DOS mount.
The optional comparison runs after the link.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --sprite-view
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --sprite-view --reference work/reference.exe
```

Both commands produce 315,711 bytes with SHA-256
`c2dc76b55140c78fb7fb62cb46abb3cf29224890e0cd41b8b063d05b4cc65e13`.
The LE image contains 10,639 records at 10,628 sites. The map corroborates
36 placements, 559 public definitions and 702 referenced names. The CODE
scan checks 10,906 OMF bindings.

| New object | WLINK trial | Game | Match |
| --- | ---: | ---: | --- |
| `sprview.obj` | `0x198de` | `0x2a1ef` | 895 bytes including both switch tables, 70 bindings |
| `procfram.obj` | `0x19c5d` | `0x2d23e` | 732 bytes and 70 bindings |
| `cfgdata.obj` | DATA + `0x1a40` | DATA + `0x3bec` | 280 bytes and 28 public offsets |

The loop calls `process_gameplay_frame_`, which calls the restored
`updateinterpolations_`. Both sprite routines read one status mask.
Seven trial objects use 43 operands in the configuration block. Five
complete objects retain 27 of those operands in the original. The other
16 belong to the two map loaders. The host still supplies callbacks for
checksums, player motion, animations, board updates and network rotation.

The trial links four unmodified Build objects and 28 game CODE objects
totaling 40,627 game bytes. Of these, 22 complete game objects match 28,610
CODE bytes in the original. The six partial comparisons remain separate.
Four game DATA objects match 5,604 bytes. These counts overlap the exact
build and add no new source credit.

## Sprite blast and x87 control

The `--blast` control extends the [sprite view test](#sprite-view-and-gameplay-frame-control).
Use matching-decomp 2.5.43 or later. Both commands require a clean WLINK
map and link without access to the reference. The second also compares
the finished image to the game.

```powershell
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --blast
python experiments/probe_build.py C:\WATCOM100A C:\WH2\SRC $rekit --blast --reference work/reference.exe
```

Both produce 316,239 bytes with SHA-256
`ca0e3fe76e0c85f7ff235433a40f7b9427032faa3ada083dcac6dcffc3ec5090`.
The image has 10,662 LE records at 10,652 sites. WLINK confirms 38
placements, 564 public definitions and 707 referenced names. The CODE
scan checks 10,944 OMF bindings.

| Provider | WLINK trial | Game | Evidence |
| --- | ---: | ---: | --- |
| `blast.obj` | `0x19f39` | `0x10d3a` | 532 bytes, 14 calls and 24 absolute references |
| `forcecon.obj` | DATA + `0x5c` | DATA + `0xf8` | Four floats, 16 bytes, one operand each |
| `MATH387R.LIB` member `fchop` | `0x39bae` | `0x60304` | 29 bytes, all three casts call `__CHP` |

The motion routine calls the restored function directly. The host still
supplies actor state and sound. Watcom emits two segments named `CONST`
in the float object. The test selects segment 5 and verifies that it is
the only populated segment. For this link, `/fpi87 /zl` on `blast.c` and
an explicit math library avoid an implicit search for `NOEMU387`.
The same C compiles with default library records in the exact build.

The trial links four unmodified Build objects and 29 game CODE objects
totaling 41,159 game bytes. In the original, 23 complete game objects
match 29,142 CODE bytes and five match 5,620 DATA bytes. Six partial
comparisons remain separate. These checks add no source credit.

## Reproducing the library survey

Use matching-decomp 2.5.212 or newer for this optional verification. Each binary
path is local. Neither the survey nor the four Build OBJs are production
link inputs.

```powershell
python experiments/survey_members.py work/reference.exe $rekit C:\WATCOM100A C:\WH2\SRC C:\CORR8\Libs\Sos40\LIB\SOSW1CR.LIB C:\RR\SOS\SOSW1CR.LIB
```

[Survey code](../experiments/survey_members.py) checks the pinned ledger.
Use `--output work/new-survey.json` to create a separate comparison. The
ledger records archive and member hashes, ordinals, sizes, CODE starts,
FIXUPP counts, companion-segment results and excluded candidates. The nine
inputs yield 199 ordinary candidates and two separately verified short
members before exclusions. Reject three 18-byte
graphics routines whose inferred globals disagree with setvideor, and
the nomem member whose associated constant differs. The remaining 197
entries cover 202,052 unique CODE bytes including startup BEGTEXT, and
3,628 stored data bytes. They overlap current source owners. The ledger
also retains competing explanations such as atoi and atol and four
floating-point helpers present in multiple archives.

- The DOS subset of Watcom 10.0a gives 110 CLIB3R.LIB results with the
  _TEXT selector, 54 GRAPH.LIB results and two MATH387R.LIB results.
  All seven complete 10.5 graphics matches also occur in 10.0a at the
  same CODE offsets with the same 140 fields. The member hashes differ.
  The GA archive fails both the startup and grownear member checks.
  A CODE-class scan of the 10.5 CLIB3R.LIB gives 45 and its stack ABI
  counterpart gives ten. A common member cannot establish the compiler
  used for the game. Preserve varying selectors, skipped members and
  patch evidence when comparing counts.
- The separate interrupt check requires matching-decomp 2.5.215 or later.
  It scans `CLIB3R.LIB` and `MULTI.OBJ` together with `--segment _TEXT
  --min-literal-bytes 2 --peer-code --peer-code-brackets`. The `_disable_`
  sequence occurs twice and `_enable_` occurs four times. `comon_` and
  `comoff_` independently target the two entries at 0x603dc and 0x60409.
  Each complete two-byte member fills one gap in the consecutive sequence
  `d_getvec`, `disable`, `d_setvec`, `enable`, `fopen`. The check verifies
  both neighbors against the ordinary scan and all alternative locations
  against a second scan with companion checks. The [runtime source](../src/runtime/dos_interrupt_helpers.c)
  stays in the exact build. Three bytes remain compiler instructions and
  the single `sti` stays inline assembly. The comparison adds no dependency.
- The local Corridor 8 SOS40 tree has HMI headers and the register
  archive SOSW1CR.LIB. Sixteen of its members fit whole CODE segments.
  The [Redneck Rampage archive](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/sos/SOSW1CR.LIB)
  yields thirteen. Twelve coincide. The union covers 27,296 CODE bytes.
  Both contain the 8,002-byte input mixer at 0x6bdb8 and the 2,410-byte
  output mixer at 0x6dcfc. They match all 608 and 32 fields respectively.
  The survey enables `--lidata-overlays` for these two libraries. A zero
  LIDATA record reserves 1,024 bytes after the initial RET. Later LEDATA
  writes fill 128 input or 32 output pointers. The Redneck Rampage output
  mixer stores the pointers directly and repeats zeros only in the tail.
  Each entry targets a distinct routine inside the same member. The existing
  C implementations remain in the build. Both assembly variants explain
  the remaining inline work without adding a binary dependency.
  The exact original HMI release, rights, driver versions and remaining
  initializer bindings are open. A header or matching member alone
  cannot identify the precise package. Keep both external.
- The tested AUDIO_WF, MACT386 and SMACK variants gave no complete CODE
  matches under the tested profile. Several Build snapshots and the
  reference projects' engine libraries also failed complete comparison.
  Truncation, unsupported encodings, compiler changes and skipped segments
  limit these negative results. Do not assign the remaining code by
  elimination. Unverified runtime and graphics roles are explicit in the
  generated inventory.

## Optional historical CRT build

The pinned Watcom 10.0a DOS `CLIB3R.LIB` supplies 2,157 bytes in the
optional library comparison. Each complete CODE segment is checked against the reference
during research. Only ranges previously owned by assembly are selected.
Existing C and companion DATA owners remain in place.

The [binding inventory](../tools/data/historical-crt-bindings.json) records
member hashes, public offsets, fixups, selected ranges and assembly owners.
The [binder](../tools/historical_crt.py) checks the authentic local archive
and its OMF records. The executable hash remains the acceptance gate.

| Member | Selected CODE bytes |
| --- | ---: |
| `cstrt386` | 727 |
| `intxa386` | 954 |
| `spawn386` | 206 |
| `io386` | 49 |
| `__stos` | 94 |
| `memalloc` | 51 |
| `fdfs386` | 29 |
| `stk386` | 39 |
| `strcat` | 8 |
| Total | 2,157 |

[Near-heap growth and break adjustment](RECONSTRUCTION.md#near-heap-growth)
come entirely from source. Their last 29 and 113 standalone bytes have
left the optional CRT selection. Both vendor members remain comparison
inputs.

The [startup library](../experiments/conventional/README.md#source-built-dos-startup)
supplies all 766 bytes of `initargv`, `chk8087` and `setenvp` from source.
This retires 81, 16 and 27 bytes respectively from the optional 10.0a
selection. Both exact profiles already used zero precompiled CODE.

[The x87 hooks](../src/runtime/hook387.c) now supply all 291 bytes of
`hook387`, including the 278 bytes formerly selected from CLIB3R.
The 10.0a member remains an independent verification input.

[Far-memory move](EXACT-BUILD.md#far-memory-move) now comes entirely from
source. This removes 89 previously selected bytes from each CRT inventory.
The complete object also matches the 10.5 archive. As with the other
fully source-built members, its match is separate from the selection
table above.

The [source allocator](../src/runtime/near_malloc.c) now supplies the entire
227-byte `nmalloc` function, including 96 bytes previously selected from the
historical library. The [source reader](../src/runtime/read_descriptor.c)
also supplies all 275 bytes of `read`, retiring the last 80 bytes selected
from that member. The [source writer](../src/runtime/write_descriptor.c)
supplies all 465 bytes of `write`, including the 203 previously selected
from CLIB3R. The [open module](../src/runtime/open_file.c) supplies all
590 bytes of open, shared open and binary mode selection, including the
146 formerly selected from the archive. All four members remain useful
comparison references.

The selected bytes earn zero reconstructed C credit. The default source build
is unchanged. Supply the authorized archive locally and keep it outside Git.
After compiling the normal source build, run

```powershell
python tools/build_fate_exe.py work/restoration-build work/restoration-build/asm tools/inputs/demo/dos-stub.bin work/FATE-LIB.EXE --runtime-library C:/WATCOM100A/LIB386/DOS/CLIB3R.LIB --runtime-report work/runtime-report.json
```

The report describes the alternate build only. It does not establish that
10.0a compiled the game. The current packer uses pinned placement and target
metadata. A conventional historical link remains a separate milestone.

To regenerate the inventory, use the matching-decomp plugin to survey the
pinned archive and then verify the placements against the pinned executable.
Set `$rekit` to the installed plugin's `scripts/rekit.py` and supply local paths.

```powershell
python $rekit omf-candidates work/reference.exe C:/WATCOM100A/LIB386/DOS/CLIB3R.LIB --companions --segment _TEXT --output work/crt-survey.json
python tools/research_historical_crt.py work/reference.exe C:/WATCOM100A/LIB386/DOS/CLIB3R.LIB work/crt-survey.json work/crt-bindings.json
```

The generator checks both input hashes and the complete bound CODE of each
candidate. Review the generated ownership ranges before updating the inventory.

## Optional historical graphics and math libraries

The pinned Watcom 10.0a `GRAPH.LIB` and `MATH387R.LIB` provide another
2,250 and 593 assembly-owned CODE bytes respectively. Existing C and DATA
owners remain in place. These bytes receive zero reconstructed C credit.
In the earlier optional CRT and vendor experiment, 15,347 bytes had
historical library owners, including the then-default graphics and emulator
bindings. The [current breakdown](C-RESTORATION-PROGRESS.md#code-attribution)
uses only the library selections in the default build.

The [vendor binder](../tools/historical_vendor.py) checks archive and member
hashes and OMF fixups. The [graphics inventory](../tools/data/historical-graphics-bindings.json)
and [math inventory](../tools/data/historical-math-bindings.json) record selected
ranges and their previous assembly owners. The libraries stay outside Git.

```powershell
python tools/build_fate_exe.py work/restoration-build work/restoration-build/asm tools/inputs/demo/dos-stub.bin work/FATE-VENDOR.EXE --runtime-library C:/WATCOM100A/LIB386/DOS/CLIB3R.LIB --historical-graphics-library C:/WATCOM100A/LIB386/DOS/GRAPH.LIB --historical-math-library C:/WATCOM100A/LIB386/MATH387R.LIB --runtime-report work/vendor-report.json
```

To reproduce the inventories, survey each pinned archive with the plugin's
`omf-candidates` command using `--companions --segment CODE`. Then run
`python tools/research_historical_vendor.py graphics REFERENCE GRAPH.LIB SURVEY OUTPUT`
or the same command with `math` and its corresponding inputs. The generator
excludes the CRT selections and, for math, the graphics selections. Complete
bound CODE must match the reference. Archive matching does not establish the
original compiler or library version.
### Watcom 10.5 graphics math

For comparison, the pinned 10.5 `GRAPH.LIB` supplies 3,035 bytes from seven
graphics and software floating-point modules. The build checks member hashes,
MetaWare OMF fixups, and selected assembly ownership. Other spans retain
their existing owners. Selected CODE counts as precompiled. Both exact profiles
use assembled source for those ranges. Bindings are recorded in
`tools/data/historical-graphics105-bindings.json`.

Three complete C objects now own the two-bit packed colors, the planar
color pairs and the bitmap edge masks. These 4, 4 and 24 bytes were
previously selected from `cgautils`, `egautils` and `bit`. They count as
compiler-placed tables. The two bitmap lookups share the last byte of
the first row. The focused check verifies the entire object, its public
layout and the absence of OMF and LE references inside the table.

### Watcom 10.5 C runtime

The optional comparison also binds 1,083 bytes from the pinned
`CLIB3R.LIB`. This archive was reused from the local Deer-RE tool inputs and
matches the separately available Watcom 10.5 archive by SHA-256. The
`historical-clib105-bindings.json` inventory records the selected ranges.
These bytes count as precompiled CODE. Selecting the optional older CRT
replaces these bindings.

### Watcom x87 emulator

The optional comparison binds 4,877 assembly-owned bytes from the pinned
`EMU387.LIB`, also available in the local Deer-RE tool inputs. The complete
12,838-byte CODE segment matches after resolving 692 fixups. The inventory in
`historical-emu387-bindings.json` preserves existing C ownership and records
the selected ranges. Only active library bytes count as precompiled CODE.
The two source-built register-pop objects replace 144 bytes previously
selected from the library.
The [D9 register handlers](../src/runtime/fpu_d9_register.c) and their
four [pointer tables](../src/runtime/fpu_dispatch_tables.c) replace a further
510 bytes. The four indexed jumps still use standalone assembly.
The D8 and DD register groups, full-precision transfers and remaining
secondary register tables replace another 424 bytes. Of these, 179 are
compiler instructions, 160 are near pointers and 85 are inline assembly.
Standalone assembly supplies the decoder's indexed jumps. The four
previously compiled comparisons retain their full 72 compiler bytes.
Reset, FPATAN and FPREM1 replace another 88 library bytes. Their complete
handlers add 52 compiler-generated bytes and 36 inline bytes beyond the
earlier placements. FXTRACT and FSCALE keep their previous ownership.

The [conventional menu trial](../experiments/conventional/README.md#source-built-x87-emulator)
assembles both EMU387 members and archives them with WLIB. It uses the
vendor library only as an optional comparison. This trial leaves the exact
build's 7,961 emulator bytes supplied by C objects and 4,877 bytes supplied
by standalone assembly unchanged. The two startup jumps (10 bytes)
are separate from these figures.

### Regenerating historical bindings

Use matching-decomp's `omf-candidates` with the pinned executable and archive.
Repeat `--target-range START SIZE` for the object-relative CODE ranges under
review. Pass the resulting survey to the generator.

```powershell
python tools/research_historical_vendor.py emu387 REFERENCE EMU387.LIB SURVEY.json OUTPUT.json
```

The supported kinds include `graphics105`, `clib105`, and `emu387`.
The generator verifies the complete bound CODE segment and preserves existing
source ownership. Review generated selections before replacing an inventory.
After transferring assembly to C, run
`python tools/sync_historical_crt_owners.py --all` to check every inventory.
Use `--all --write` to refresh ownership and review the changes.
