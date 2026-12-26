# Pinned Build source references

Use historical sources for algorithms, names, types and loop order. They are not
link inputs or proof of matching Fate. Preserve attribution and the applicable
[Build license](../BUILDLIC.TXT); modern behavior does not override the target.
See [additional reviewed trees](ADDITIONAL-BUILD-SOURCES.md) before repeating research.

## Vanilla Duke

Repository: [fabiensanglard/vanilla_duke3D](https://github.com/fabiensanglard/vanilla_duke3D),
commit `05ba48edb2da5b3256736039b03a853e1ea0ceef`.

| File | SHA-256 |
| --- | --- |
| `SRC/PRAGMAS.H` | `73f8d94a67ee243b774b8978364d4e8214267133ffe2f8aae94e7d8619e5e544` |
| `SRC/BUILD.H` | `99d1104bfbc764eb31a0c502ebf96e9d65c31c0e44d73b22ef0a577384f40b7b` |
| `SRC/ENGINE.C` | `73deb68fc2dc07dc668febbf70ab55441c8b9221cd541fb49792688b1de09760` |
| `SRC/drawing_routines/A.C` | `2feddec08525545b8e64389d95ac2bc7d783b75d8512499b801b47a9ab434c34` |

Sources/manifests: ignored `work/build-source-reference/`.

Useful correspondences in `ENGINE.C`:
- Lines 766–782: `bunchfront` interval ordering and scan-chain walk.
- Lines 1270–1288 and 1436 onward: ceiling/floor transpose, double-size shifts
  and orientation flips. Fate's shared frame/register contracts still differ.
- Lines 2793–2828: `copytilepiece`, including column-major forward overlap,
  transparency 255, lazy loads, wrapping and clipping. Keeping `char dat` and
  widening the comparison expression reproduces MOVZX; changing signedness or
  widening the local changes allocation.
- Lines 2779–2790 are not Fate's square-root initializer: later source uses
  4,096 entries and `msqrtasm/shlookup`; Fate uses 2,048 seed-128 Newton/error
  corrections for `index << 20`.

The raster readme calls `A.C` a nonexact C port of `A.ASM`: four-column variants
are omitted, and its ksqrt/krecip can desynchronize demos/network games.
Use it to understand behavior, not as a drop-in replacement.

## Early square-root initializer

The [restored initializer](../src/engine/initksqrt.c) adapts the branch
before `19960427L` in [gamesrc-ver-recreation/build, ENGINE.C](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L4652-L4679).
The pinned file has SHA-256
`5efdbeef9c80c609dbd30b72bd0d19ee149ade4b65857471161caacaeac9f417`.
The revision guard selects the older Newton loop. It does not establish
the exact date of Fate's source. Keep the unsigned convergence expression
and reuse the signed temporary for the previous estimate and squared error.
Two locals changed register allocation even though the size stayed at 144.

With `/4r /s /or /bt=dos`, WCC386 10.0a and 10.5 reproduced all 144
bytes and both OMF references to the table and the shared return. The
compiler generates the four-byte address calculation at `+0x5c`. The
four original `klabs` expansions still account for 24 inline bytes.
The [fixture](../tools/check_initksqrt.py) binds the return in the actual
video object, checks the LE operands and executes all 2,048 writes with
guards and saved registers. Two fresh conventional `render` builds also
retained the full verified renderer image.

## Early assembly rasterizer

[The conventional source](../src/engine/raster.asm) adapts `A_MASM/A.ASM`
from the [Build tree](https://github.com/gamesrc-ver-recreation/build/tree/88ffca1bdb8d93c731f6d02e62ae5119393bc73b).
The reviewed file has SHA-256
`367b3713b0d4acf15306a01e421a279e45d9003e9598d8e88b80cc4ef0dc2b8c`.
Use the branch before `LIBVER_BUILDREV 19960319` through `qrhlineasm4`.
The later slab and stretch routines lie outside the 41-public `A.OBJ`.

The TASM source retains the self-modifying labels and paragraph alignment.
Four near conditional branches, the signed `cmp cx, -1` and the x87 wait
before `ffree` select the original encodings. The branches use label
differences throughout. The [comparison](HISTORICAL-LINKING.md#relocating-the-self-modifying-rasterizer)
covers all 5,055 bytes, including the alignment between routines.
This source-built link has no effect on the C and inline-assembly audit
of the exact builds.

## Original inline helpers

[Helper evidence](../tools/data/build-inline-helpers.json) records matching
instructions inside the October 1995 `ENGINE.OBJ`. Offsets are relative to
the start of its CODE segment. Each entry includes a digest, the expansion
size and the enclosing public. The ledger contains no object payloads and
has no role in emitting the executable.

For an independent check, use the pinned [Build source tree](https://github.com/gamesrc-ver-recreation/build/tree/88ffca1bdb8d93c731f6d02e62ae5119393bc73b),
its `PRAGMAS.H`, `VES2.H` and `ENGINE.C`, and the historical object listed in the
[member audit](../tools/data/historical-members.json). Run this from the
checkout with the pinned Python dependencies available and DOSBox idle.

```powershell
python tools/build_inline_evidence.py <Build-source-directory> <path-to-ENGINE.OBJ> --rekit <matching-decomp/scripts/rekit.py> --rotation <Watcom-10.0a-directory> <reference.exe>
```

The [audit](../tools/build_inline_evidence.py) verifies all four inputs and
compiles ordinary and marked probes with Watcom 10.5. The first pass
tests 155 definitions from `PRAGMAS.H`, two from `VES2.H` and the
clip mask and message check from `ENGINE.C`. It rejects
relocated operands and public boundary crossings and checks longer
sequences first. The
27-byte VGA fill starts with the same instructions as setting the color.
Only the full fill is counted there. The usual minimum is six bytes.
The four-byte `scale` and `divscale32` and five-byte `mulscale` also
require their pinned length and SHA-256, checked source counts and
instruction boundaries. The
audit disassembles each owning public from its start to check both ends
of every accepted expansion, including those with relocations.

The optional `--rotation` check builds the queue and renderer together with
Watcom 10.0a. Both publics agree with the original over 8,116 unbound bytes
and 360 ordered OMF fields, including 67 relative calls. The only external
name change is `_vidoption` to `_video_backend`. The two clip array paths
in `dorotatesprite` converge at `+0x4eb`. The audit verifies the jump and
fallthrough, both symbolic operands, the 174-byte caller context and its
two LE targets. It checks both VGA word writes separately. Of the 71 bytes
in the shared interpolation helper, the bundled build already generates
43 in C. Only its remaining 28 inline bytes and the four bytes of port I/O
receive assembly provenance. The historical build has 75 inline bytes
at these sites. Neither profile changes its compiler or assembly totals.

Use matching-decomp 2.5.157 or later with Capstone for the second pass.
It compiles the four relocated helpers from `ENGINE.C`. The plugin compares
their complete instruction bytes and named OMF fixups in the pinned object.
It reports the local square-root table separately. The audit checks both
references in each root helper against four independent BSS symbols.
Without `--rekit` it skips the four relocated helpers and the overlapping
`hitscan` search for `klabs`. The regular build reads the reviewed ledger.

Each expansion needs a named call in the historical source function.
For `ceilscan`, `florscan` and `grouscan` the audit selects the early
short-sector declarations and their pre-March 1996 paths. It rejects
unreviewed revision guards. Seventeen other drawing functions use the
same checks on nested alternatives. These select the six `mulscale14`
calls in the [earlier grid](../src/engine/draw2dgrid.c), both mirror
copies and the single red and blue path in `nextpage`. Six count
differences remain in `REVIEWED_COUNTS`. They cover `clearbufbyte`
in `owallmost` and `wallmost`, the shared `clear2dscreen` tail and
`mulscale16` in the slope scan and `drawrooms`, and a shared banked copy. The room renderer scales
visibility directly by `xdimenscale` in October 1995. The later
reciprocal correction adds one multiply. The early `getcliplines` square root
corresponds to the unique clip radius expression now inside `clipmove`.

Port instructions need a separate check. The audit compiles the historical
`setxmode` with the early port pragmas and the [restored C](../src/engine/setxmode.c)
independently. Both must reproduce the entire 1,528-byte public, four
`_xdim` references and two `_ydim` references. In that public alone, the
101 `koutpw` calls compile to 92 word outputs. The 15 `koutp` and 13 `kinp`
calls each produce one instruction. These 120 sites cover 212 bytes.
Searching for one- or two-byte patterns in arbitrary code cannot establish
this provenance.

The same audit checks both text modes and the two wall scans as a
7,428-byte group. The historical and restored sources must reproduce
every instruction and all 429 OMF fields. The two text jumps must reach
the same six-byte return in `wallscan`. Only the distance to that
return varies with layout. This proves 40 more sites covering 56 bytes,
including the eight VGA latch reads and eight writes in `printext16`.
Watcom combines two pairs of split-glyph paths.

There are 930 expansions of 85 helpers covering 10,551 bytes.

The three-byte `mul5` needs a stricter check because Watcom can also
generate that instruction for ordinary arithmetic. In both sources the
product shifts left by seven to form a 640-pixel row offset. The audit
requires the same operands and all seven offsets within the original
publics. Four use `y1` in `drawline16`, two use `200 + yp1` in
`draw2dscreen` and one uses `qsetmode` in `screencapture`. The 21 bytes
remain in the inline assembly total. No other three-byte match qualifies.

The `DRAW_SITES` checks compare three things for each disputed group.
They count calls on the selected revision path and in the restored
caller, then verify every expansion relative to the original public.
The wall and sprite renderers predate six and ten extra view-range
products respectively. Watcom shares the two alternatives for each
wall copy and the initial sprite texture coordinate. The earlier
rotation code shares the vertical center calculation across both
width choices. Its two horizontal scale expressions share one site.

The earlier `makeradarang` scales 320 by the width reciprocal before
interpolating the angle. The later combined aspect routine uses
`mulscale32` for the first operation. In the original, `setview`
precedes the extra stereo divisions and `setaspect` computes one
reciprocal with `divscale32`. The audit requires the old mode signature,
both complete 19-byte message checks and the original mouse reset and
button query. Only the first six bytes of the 11-byte reset are inline
in the restored function.

Each of the five 24-byte `getclipmask` expansions in `drawmapview`
contains three carry additions. The bundled C expressions generate
the surrounding instructions. Only those 30 carry bytes count as
inline in that profile. Across all new engine and Fate sites, these
checks identify 317 bundled and 411 historical inline bytes without
changing the compiler or assembly totals.

The [VESA presenter](../src/engine/present_regions.c) expands five clipped
span copies and issues four direct copies. The early `setvisualpage` in
`VES2.H` has the same nine calls. Watcom emits eight complete `copybufbyte`
sequences. At offset `0x3cb` a row inside one bank jumps to the copy at
`0x478`. A row crossing a bank first uses `0x3e3`, switches banks and falls
through to `0x478`. The [replay](../tools/check_present_regions.py) records
ESI, EDI and ECX at all eight sites in three placements. It checks the two
banked paths against the source, destination and length of each row.

`VES2.H` also supplies two display waits and nine segment restores. The
October build uses the second `qlimitrate` definition and the first
`restoresegs` definition. The static `ExitVBEBuf` follows `DPMI_int86x`
before the next public. Each contributes one restore. In `hitscan`,
two relocated `ksqrtasm` expansions begin with the same six bytes as
`klabs`. Reserving the full square-root ranges before matching shorter
helpers leaves exactly 30 absolute values. Run the audit with `--rekit`
for these sites.

These 49 expansions span 372 bytes. The bundled build emits 102 of the
absolute-value bytes as C instructions. Historical evidence identifies
270 inline bytes in the bundled build and 372 in the optional build.
Both profiles retain their previous compiler and assembly totals.

The preceding 35 account for 294 inline bytes in both builds.

| Historical public | Expansions | Bytes | Source boundary |
| --- | ---: | ---: | --- |
| `getcliplines` | 14 | 102 | The sector search in `clipmove` ends before the collision response and its absolute value. |
| `scansector`, `drawmasks` | 6 | 90 | The earlier projection paths use four and two double products. |
| `drawrooms` | 8 | 48 | Four visibility and horizon products precede the four stereo products. |
| `setaspect` | 4 | 36 | The horizon loop predates the separate `dosetaspect`. The angle table is outside this range. |
| `transmaskvline`, `transmaskvline2` | 3 | 18 | Select the earlier definitions before the June 1997 revision. |

The last column renderer ends 32 bytes before `initengine`. The audit
requires eight absolute OMF references into six instruction boundaries of
`initengine` before it excludes that switch table from disassembly.
The Mode X witness stages the shared `vgaport.h` alongside the restored C.

In Fate code, the audit also checks 30 complete tagged calls against the
same historical helper signatures. The playback camera and selection use
55 bytes, the save preview and wall reflection each use 36, and the three
sprite coordinates and two absolute values use 30. Sprite interaction,
ripple setup and the two crusher paths add six absolute values. Spawn
selection and interpolation add one fixed-point product each. Each
sequence must match its restored source, object order, marker sites
and all 205 bytes across the ten groups. These identify the Build helpers only. They
establish neither the original game source nor any new compiler credit.

Three more `klabs` sites combine an inline sign test and branch with a
compiler-generated `NEG`. The [crusher sound](../src/fate/crushers.c) check
uses both distances. The [train stop](../src/fate/tagcode.c) check retains
the negation from the separate moving-train object. The audit verifies
all six bytes, their order and both source owners. Only four bytes per
site receive assembly attribution. The three negations keep their six
bytes of compiler credit.

Nine 55-byte `krecipasm` expansions contain the x87 conversion and
reciprocal table lookup. One occurs in `krecip`, three in `drawsprite`
and five in `grouscan`. The slope scan also has four `mulscale16`
expansions. Two other source calls scale by the reciprocal viewing range,
where the earlier object simply shifts sine and cosine left four places.
In `nextpage`, four `chainblit`, three `limitrate` and one `redblueblit`
expansions cover 362 bytes. Lines 3909 and 4045 select mutually exclusive
stereo paths. The earlier object contains one red and blue copy.

The Build source in Deer-RE at `0d0c5f4e61ce031d73afd00a73d61f07246131fc`
(`src/build/engine.c`, lines 376, 2014 and 2779) helped identify the
[60-byte reciprocal](../src/engine/krecip.c) at CODE + `0x4ca6e`.
The earlier name `nsqrt` was misleading. The wrapper converts a signed
integer to binary32, indexes the table filled by [loadtables](../src/engine/loadtables.c),
shifts by the exponent and complements the result for negative inputs.
All five fixups agree with Fate's scratch word and reciprocal table.
The [test](../tools/check_krecip.py) exercises both signs in all 2,048
bins, zero, rounding boundaries and the signed 32-bit limits.

Screening the Watcom 11.0 engine and cache public ranges with relocation
fields masked also located `insertsprite`, `deletesprite`, `initmouse`,
`getmousevalues` and `krand`. All six ranges were already covered by Fate
sources. The comparison supplies names and behavior evidence. Neither
the build nor the tests consume Deer objects.

The follow-up check of Deer-RE at `5a121a0681872e638d27b9efc7e57e47351e1c56`
found 17 of its 34 Watcom runtime objects with matching complete CODE ranges.
Several derive from Fate-RE. All 17 ranges already had source here. The
[character writer](../src/runtime/stdio_write_character.c) uses the simpler
flush-mask assignments from Deer's `src/runtime/fputc.c`. Removing the ECX
constraint preserved each compiler's bytes, publics and fixups. Watcom 10.5
produces Fate's 164-byte routine. The 179-byte 10.0a output remains a control.

Reviewing `src/do_interpolations.c` in Deer-RE at
`6a0f33d7371154a421b4c5faac7bb290b728011c` suggested checking wraparound
at both ends of the fixed-point multiply. Fate's existing
[Build-derived routine](../src/fate/interpolation_draw.c) reads the global
ratio and caches consecutive equal deltas. Unsigned subtraction and addition
make the observed 32-bit wrap explicit. The [fixture](../tools/check_interpolation.py)
also covers the most negative delta and both signed ratio limits. The comparison
contributed the test idea. Fate uses its own source, ABI and object code.

Compared with `8f9995bb`, 139 arithmetic expansions and the 120 Mode X
instructions add 952 bytes of evidence. The bundled build accounts for
784 of these as inline assembly and 144 as standalone assembly. The
other 24 bytes in `drawsprite` remain compiler-generated C. All 952
bytes are inline assembly in the optional build. The evidence changes
which instructions need investigation without changing source credit.

At `cb45e624` the previous 464 expansions of 61 helpers covered 6,977
bytes. Those ranges included 4,513 assembly bytes in the bundled build and 5,171
in the optional build. Of the 1,373 bytes added by the scan and relocation
checks, 760 are assembly in the bundled build and 1,012 in the optional build.
Existing C keeps its credit in both. The planner preserves only the measured
assembly in these ranges.

### Polygon filling

The [polygon filler](../src/engine/fillpolygon.c) follows `ENGINE.C`
lines 10240–10478. Use the early 16.16 edge calculation, 42 samples per
row and the left-to-right opaque span path. In planar mode the first
masked or translucent call configures the span and later columns reuse it.
An old-style declaration preserves `koutp` argument promotion. Widening
`globalpolytype` in both comparisons lets Watcom 10.5 reproduce the
10.0a instruction order even in the preceding crossing selection loop.

Both compilers emit 79 DATA fields and ten calls matching the historical
`fillpolygon_` at CODE+0x187ad. The standalone object adds one external
jump to the six-register return at `transmaskvline_`+406. Its four operand
bytes are the only differences before binding. The [combined engine
trial](../experiments/conventional/README.md#compiler-generated-shared-returns)
generates both the 88-byte frame release and that jump from an ordinary
C return.

### Editor map

The [map renderer](../src/engine/draw_2d_screen.c)
uses lines 5895 through 6072 of the pinned `SRC/ENGINE.C`. The editor
unit reuses the earlier `drawline16` and grid pragmas for VGA access,
register assignments and fixed-point scaling. In particular,
`mulscale11` uses EBX as its second operand, consistent with the
historical engine object. The later `PRAGMAS.H` uses EDX.

The seven editor routines occupy `0x10c61` through `0x12622`
(end exclusive) in the pinned historical CODE segment. The
[WMAKE trial](../experiments/conventional/README.md#linked-map-editor)
compares the group in one pass with no displaced jumps or skipped fields.
Both compilers now emit the entire [editor group](../src/engine/editor_group.c).
WCC386 10.5 needs explicit long promotions on the masked status fields
and the comparisons with editor mode one. Widening the zero tests changes
register allocation. The exact build keeps the matching
[C pixel and magnitude operations](../src/engine/editor_pixels.c).

### Planar text

[Planar text](../src/engine/print_text_16.c) adapts `printext16` from
`ENGINE.C` lines 8422–8511. The entry in the pinned `ENGINE.OBJ` is
at CODE+0x12622. Its two font addresses and mask lookup have fixups at
+0x3f, +0x53 and +0x90. The backing memory for the eight masks includes
the following byte. The aligned case reads index eight before branching.

With Watcom 10.0a the separate load of `name[z]` followed by `z++`
reproduces the original instruction order. Combining them into a
postincrement lengthens this version by 14 bytes. The old-style port
and pixel declarations preserve the integer promotions in `PRAGMAS.H`.
The compiler generates the frame, both loops, masks and address arithmetic.
Watcom 10.5 needs an explicit promotion of `fontsize` to `long`.
Without it the comparison uses a byte and the aligned loop changes
registers. The separate controls release 44 local bytes explicitly.
In the grouped build Watcom emits the release and jumps directly to
`wallscan_`+3076, as it does in the original object.

### 256-color text

[Screen text](../src/engine/draw_screen_text.c) follows `printext256` from
`ENGINE.C` lines 8513–8570, before the April 27, 1996 change. The early
planar path selects the write plane on the sequencer. The linear path
uses `frameplace`, also known as `draw_page_address` in the game. The
low byte of the font selector controls the width and mask index. The
background test uses the sign bit of the short color argument.

The 519-byte entry at CODE+0x128d4 in the pinned `ENGINE.OBJ` has
SHA-256 `e6547726e8f97519ecdf7bb92bde0be4d74e5a9cc1177e45c6a90d79a3e3e4fa`.
Both Watcom versions emit identical code for the [wall and text
unit](../src/engine/column_text.c). The 8,669 bytes match seven historical publics
after accounting for 425 absolute and 79 relative operands and local
branches. The jumps at offsets 685 in `printext16`, 514 in `printext256`,
457 in `makepalookup`, 396 in `loadboard` and 373 in `saveboard` all
target `wallscan`+3076. The separate
controls use external destinations. The [verifier](../tools/video_unit.py)
decodes the local branches and checks the six-byte restore before the
exact linker places the callers at their original addresses.

### Slope heights

The [single-plane and combined queries](../src/engine/slope_height.c)
follow the early paths in
`ENGINE.C` lines 11070–11145. The first two divide the slope coefficient
before the 23-bit double product. The combined function shifts the cross
product by three before dividing each signed product. These round in
different orders. Do not substitute a pair of calls for the combined API.

The unit includes [the packed layouts and square root](../src/engine/slpsqrt.h).
`ksqrtasm` follows `ENGINE.C` lines 439–456. Its two table references
stay symbolic. The other fixed-point helpers follow `PRAGMAS.H`.
The single-plane queries use two empty register bindings for their
C multiplications. The shared returns at 0x4c944 and 0x548c8 are
symbolic jumps. The latter consumes the last argument after a three-byte
local stack adjustment in the caller.

The [slope fixture](../tools/check_slope_height.py) checks all 823 bytes
and 33 LE operands. It compares all three outputs against integer models
and checks preserved registers, the caller stack, read-only inputs and
the bounds of both output stores. All three frames and all 40-byte sector
and 32-byte wall address calculations now come from C.

### Ceiling and floor scans

[The two scans](../src/engine/plane_scan.c) follow the early short-sector
declarations in the [pinned Build source](https://github.com/gamesrc-ver-recreation/build/tree/88ffca1bdb8d93c731f6d02e62ae5119393bc73b).
See `ENGINE.C` lines 1957–2330 and the first `nsqrtasm` and `setgotpic`
declarations. Both functions use the earlier span loop. Fate omits the
two reciprocal-viewing-range products in each function. It animates the
ceiling tile before measuring it and marks the floor tile first.

The historical `ENGINE.OBJ` starts the pair at CODE offsets `0x40ab`
and `0x4702`. Each function contains nine measured expansions covering
188 bytes. The five relocated operands of the 44-byte `setgotpic` use
`walock`, `gotpic` and `pow2char`. The 66-byte `nsqrtasm` has four references
to `fpuasm`, including addend three, and two to `sqrtable`. The latter
is local in the historical object. Its BSS offset `0x4f7a0` plus the
DATA-relative BSS base `0x1902c0` gives `0x1dfa60`. The BSS publics for
`walock`, `gotpic`, `fpuasm` and `globalpicnum` independently give the same
base. Check both LE operands in each function before accepting this binding.

For a separate comparison, run with the pinned dependencies and DOSBox idle.

```powershell
python experiments/probe_plane_controls.py work/reference.exe
```

This rebuilds the retained `ceilscan_entry.c`, `ceilscan_tail.c`,
`florscan_entry.c` and `florscan_tail.c` from `src/engine` in an isolated
directory and checks all 36 sections. It also checks the 29 sections from
the four earlier wall projections below. None enters the current link.

### Build map writer

The [map writer](../src/fate/save_build_map.c) follows `saveboard`
at lines 3056–3101 of the Vanilla Duke `ENGINE.C` with SHA-256
`5efdbeef9c80c609dbd30b72bd0d19ee149ade4b65857471161caacaeac9f417`.
The descriptor, sprite index, status and sprite count are signed shorts.
Widen the status to a long in both loop tests to obtain the demo's
32-bit comparisons. The free list at status 1024 is excluded.
A failed open returns −1. After a successful open the routine ignores
write errors and returns zero.

A standalone compiler return would pop three registers and two stack
arguments locally. The demo jumps to the existing wall scan epilogue
at `0x4918a` instead. The grouped unit lets WCC386 release the eight local
bytes and choose the shared jump. The separate control uses an external
fixup. The fixture checks the destination again at two other addresses.

The [map loader](../src/fate/load_build_map.c) uses the `clearbuf`
declaration from `PRAGMAS.H` lines 1387–1390. The three calls follow
`ENGINE.C` lines 3027–3029 and clear sector, sprite and wall visibility.
The first read width is constrained to EBX. Both compilers schedule
that value and the X coordinate pointer between the fills. The three
`rep stosd` instructions retain inline attribution.

### VESA video services

The `VES2.H` accompanying the historical `ENGINE.C` has SHA-256
`474574a6a1e65a84e507e80e05b2cb0cbcceec093ba4450cd26408085cba013b`.
Lines 286–357 describe the buffer transfer, mode query and linear
framebuffer setup. The older paths read the DOS buffer size from the
engine and store the linear address once. In the pinned `ENGINE.OBJ`,
`VBE_callESDI`, `VBE_getModeInfo` and `GetPtrToLFB` occupy CODE offsets
`0x246` through `0x501`. Binding all 36 references gives the demo's 700
bytes at file offset `0x69050`. The error strings agree with the engine
constant segment starting at DATA offset `0x1944`.

The four BIOS segment words in line 48 of `VES2.H` are distinct from
the six DPMI segment words. With the smaller structure, Watcom allocates
40 bytes of stack space, including its temporary for the DS selector.
An explicit cast to a far pointer on the selector expression gives
`_fmemcpy` two far pointers in registers and a byte count on the stack.
The return convention for the mapper follows the demo's DX:EAX pair.
The [tests](../tools/check_map_video_memory.py) also check that the demo
continues after a carry from the access-rights call.

### Wall scans

[The two scans](../src/engine/wall_columns.c) follow the earlier paths
in the pinned `ENGINE.C` lines 2332–2863, before the March 20, 1996 changes.
In `ENGINE.OBJ`, `wallscan` starts at CODE offset `0x4d7c` and `maskwallscan`
at `0x5986`. They end together at the exclusive boundary `0x65c7`. Binding
the data references and calls reproduces the demo at file offsets
`0x6db86` through `0x6f3d0`. Preserve the default promotions for `koutp`
in `PRAGMAS.H`. A long, long prototype changes the frame and instruction
order in Watcom 10.0a.

Both compilers emit the same 6,219 bytes and 413 OMF fixups.
Compare the accumulated lane mask with 15 and the shifted plane with
16 at full register width. Likewise widen each low-bit mask result.
Leave the zero tests and the byte comparisons between planes intact.
Widening `chainstat` changes its memory reads and the later frame layout.

Each function retains the 44-byte `setgotpic` sequence in the helper
ledger, six six-byte `mulscale16` operations and two one-byte port writes.
The [fixture](../tools/check_wall_columns.py) checks the port writes,
clip bounds, texture column selection, lighting, timer and lane order for
both packed and planar displays.

### ART files and tiles

[The ART unit](../src/engine/load_art_files.c) combines three consecutive
publics from the early paths of `ENGINE.C` lines 4093–4257. Both Watcom
10.0a and 10.5 emit 1,321 exact bytes with `/4r /s /or /bt=dos`. The
separate tile reader previously compiled without `/or`. A signed long
temporary for the high bound and initial array accesses makes the
standard flags work. Keep the short parameter for later calls. Explicit
promotion of the short loop counters in the ART scanner also preserves
the comparison widths on 10.5.

| Historical public | CODE offset | Bytes | Original fixups | Unbound SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `loadtile_` | 0x8303 | 385 | 34 | `0917c7569afe9c31936b74e4e8aa04481f3be02bf1e0bf1f839f7ef8b469e199` |
| `allocatepermanenttile_` | 0x8484 | 184 | 13 | `0f53d5775c91446e64f44ddcfcb46ad166895c707e9204f9bb8ce7afbf573e53` |
| `loadpics_` | 0x853c | 752 | 55 | `c2df854892a6be1bc19a388cc7408cf4d346513acb9ea4cc42ad90718eb881ee` |

All 102 historical fields retain their public-relative sites, widths
and relative or absolute classes. The 80 absolute fields require LE
pointers. The other 22 are relative calls. Five additional relative
fixups expose the shared return, four in `loadtile_` and one in
`load_art_files_`. The only other raw difference is the debug format
operand at `loadtile_+0xec`. The historical constant at offset `0x291`
and the restored `_tile_load_message` both contain `Tile:%ld` followed
by LF and NUL.

The scanner adds exact tile lengths and calls `initcache` on the
allocation directly. The later 16-byte padding and alignment path would
change the cache size. Keep the 512-byte `gotpic` clear separate from
the byte locks in `walock`. The [permanent tile test](../tools/check_permanent_tile.py)
checks all six affected arrays, allocator arguments, signed tile IDs
and the return ABI. The [reader](../tools/check_loadtile.py) and
[scanner](../tools/check_load_art.py) tests use the same complete object.

### Palette initialization, search and brightness

[Palette initialization and search](../src/engine/initialize_color_lookup.c)
follow `ENGINE.C` lines 9522–9602. Watcom 10.5 emits the adjacent
`initialize_color_lookup_` and `getclosestcol_` bodies in one 968-byte
object. Its 42 data fixups include a store through `_colscan - 4`. The
index increments before this store. The first write reaches `colscan[0]`
and the preceding dword stays intact. The two memory clears retain the
alignment tests and string stores of `clearbufbyte`. C computes the
counts, color distances, bucket chains and neighbor order. Watcom 10.0a
emitted 1,008 bytes in the same trial, so both builds use 10.5 for this
unit.

[Fate's brightness path](../src/engine/setbrightness.c) writes the VGA DAC
directly. The later `ENGINE.C` routine beginning at line 9666 calls
`VBE_setPalette` and cannot supply this implementation. The 318-byte
historical body and the port trace establish the mode 7 shade table and
the order of the red and blue ramps. Both compilers match this body and
its 12 data fixups. Only six `OUT DX,AL` instructions remain inline.
The register contract follows `koutp`. These one-byte instructions do
not meet the six-byte minimum of the historical helper audit.

| Historical public | CODE offset | Bytes | Data fixups | Unbound SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `initfastcolorlookup_` | 0x15d78 | 490 | 23 | `c224f794190da054a61cff58b4eb6a6fe8bd43afd1e8842130593c6c1a20592c` |
| `setbrightness_` | 0x163e4 | 318 | 12 | `c9e379abfd99b8e6f0769e07ebc6373eb1b77579d2aa5c6240a21f6721d788f2` |

The [search digest below](#neighbor-heights-palettes-and-view-dimensions)
still applies after consolidation. Compared with `ENGINE.OBJ`, the three
bodies differ before linking only at five relative operands leading to
shared returns. The historical object encodes those jumps locally. The
restored units use named external symbols. All 54 data sites retain
their original widths and positions. The separate image checks verify
their final bindings and LE coverage. The [paired test](../tools/check_palette_search.py)
runs initialization before search and also exercises each search with
independently constructed tables.

### Neighbor heights, palettes and view dimensions

The [neighbor query](../src/engine/neighbor_height.c) uses `ENGINE.C`
lines 6656–6718. Explicit promotion of the short comparison operands gives
the same signed tests with both compilers. Ties keep the first eligible
wall. [Palette construction](../src/engine/makepalookup.c) uses lines
9463–9505 through the tint loop. Its local frame is released before the
shared register restore and `RET 8`. The [color search](../src/engine/initialize_color_lookup.c)
uses lines 9557–9602. Copying the winning index to the loop variable
before testing it lets Watcom emit the conditional jump straight to the
shared return. The 27 offsets in `colscan` begin four bytes after the
prefix used in the search fixture.

The [viewport and aspect pair](../src/engine/setview.c) uses the early
paths in lines 8772–8867. Fate checks the old width before calling the
angle-table builder. The one-argument aspect routine tests the previous
reciprocal before regenerating the three-screen-height tables. The
division helpers use the pre-March 1996 shifts.

The 96 retained references match by position, class, frame and
displacement. The view pair uses 18 one-to-one name changes. Splitting
the engine also exposes local symbols at 23 sites, including 16 in the
nearest-color scan, six in the view pair and one in palette construction.
Four sites change both name and visibility. These remain strict OMF
differences. The only byte differences before linking are the six
operands for shared returns outside these compilation units. The loaded
bytes and LE sites are checked separately.

To reproduce the comparison, use the plugin with the historical object
as the expected input. For the combined viewport object, select both
publics in order.

```sh
python REKIT diff ENGINE.OBJ setview.obj --segment CODE --arch x86 --public setview_ --public setaspect_
```

The strict diff exits with status 1. The shared jump candidates identify
CODE+0x73b5 for both exits, which resolves to 0x4abbf in the image.

| Public | CODE offset | Bytes | Original fixups | Unbound SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `nextsectorneighborz_` | 0xd459 | 208 | 5 | `15685f9eb853b60e94d0ecbe847677d30d81b554ae8a7e75c87ce7326bf06ac5` |
| `makepalookup_` | 0x15baa | 462 | 17 | `0e2ae54052e694537cb2eaec0c13141fa95cf1982c62324aab8b3fc1a17d390d` |
| `getclosestcol_` | 0x15f62 | 478 | 19 | `5c831cbf331f65d963bfd18abf67680ce2d2c4e7c68579200f5fd386fdb282be` |
| `setview_` | 0x13700 | 384 | 38 | `0393fac802cc659aa83a2969a62f8c40fcfe1dc1351ff8ae6f42a4b1cd3b836f` |
| `setaspect_` | 0x13880 | 247 | 17 | `a5514c85202208a1d1989ac3b07823ec67f304fb85b710472c81740f4b09496d` |

### Tile surfaces and mirrors

The five consecutive functions at 0x5d2f4–0x5ddc5 use the early
`ENGINE.C` paths for both linear and planar graphics. The source calls
the one-argument `setaspect` and saves the live page count at DATA+0x14004.
The byte at DATA+0x2891db selects the video backend. The tile surface
uses transposed dimensions. Restoring the view rebuilds the lookup table
through the larger of the two widths when a nested view remains.

In `preparemirror`, both a degenerate wall and an ordinary reflection
release the 28-byte local frame before the shared register restore.
Watcom generates this release and the jump to `clipmove`+867 in
the movement unit. The separate object keeps its symbolic external.
In `completemirror`, widening each unsigned horizon sample to `long`
preserves the comparisons with 255 under Watcom 10.5 and 10.0a. The
planar loop selects each VGA plane before reading or writing its row.
Watcom now emits the [three read-plane writes](../tools/data/watcom-mirror-planes-transfer.json)
to port `0x3cf` from `outp`. The remaining index and mask writes, scaling
operations and string helpers from `PRAGMAS.H` still count as inline.

| Public | ENGINE.C lines | CODE offset | Bytes | Original fixups | Shared return | Unbound SHA-256 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [setviewtotile](../src/engine/setviewtotile.c) | 10812–10834 | 0x19aea | 377 | 40 | 0x54374 | `78caa4cbd43f1244d78e0c3422ade618031365a7a87fc0f561f6e44ded91833c` |
| [setviewback](../src/engine/setviewback.c) | 10836–10859 | 0x19c63 | 309 | 33 | 0x4abbe | `48d4819d69e298f9f732aaa78b51f0408d500d5ee4f1f8b7d132067e58fdfadb` |
| [squarerotatetile](../src/engine/squarerotatetile.c) | 10861–10880 | 0x19d98 | 180 | 3 | 0x4d6c2 | `8bc52eb4d4b71e5c1af7ec8de89a5f12244733b750e51284ef9e57db113bcfb4` |
| [preparemirror](../src/engine/preparemirror.c) | 10886–10922 | 0x19e4c | 712 | 38 | 0x52c82 | `2c38fa418461c5e376acb4ae297fd34bcea7597086931e55c809b854557e3f06` |
| [completemirror](../src/engine/completemirror.c) | 10932–11050 | 0x1a114 | 1,192 | 58 | 0x4abbb | `c509673c075ff1ac67c2b30fd16ba508d2e7058b688ce4d574003380b02700a9` |

Compare each public separately with the scoped diff above. All 172
original fixups retain the same sites, classes, frames and displacements.
Splitting out the five functions exposes 53 formerly local references.
Ten new jump fixups refer to the five shared returns. The corresponding
unbound operands differ. The executable check verifies all 2,770 bytes,
the eight calls and the 164 LE sites against the demo.

A separate grouping trial compiled these five functions together under
Watcom 10.5 and 10.0a with `/4r /s /or /bt=dos`. Both emitted the same
2,770 CODE bytes (unbound SHA-256
`53ed6cc6b770d2a105ea7d2529957632371facb9ed806c862f30b9930295375f`)
and 182 ordered fixups including the ten shared-return jumps. In a
second trial ordinary private returns and compiler frame release produced
2,782 bytes with 172 fixups. Public starts moved by 0, 3, 5, 8 and 9
bytes. Grouping alone did not reproduce shared returns. Comparing sites
relative to each public explains the 172 fields, while the strict group
comparison still rejects the changed layout.

### Horizontal spans and translucent walls

The [horizontal span](../src/engine/hline.c) follows the early linear
and planar paths in `ENGINE.C` lines 3431–3506. After calculating texture
coordinates it reuses the distance variable for the stopping column.
The three returns share the 40-byte cleanup at 0x4551f. The
[translucent wall scan](../src/engine/transmaskwallscan.c) follows lines
2964–3010. It keeps the tile-cache update in C except for the store of
199. The unsigned byte comparison matters to Watcom 10.0a. The view
offset uses its low byte for plane selection. One shared exit goes
through 0x50347 after discarding the saved columns.

Both versions match the historical object outside the new relative
operands for the shared exits. All original fixup sites, symbols, frames
and displacements agree. Three references in the horizontal span change
from local to global. The historical CODE spans are comparison data
only.

| Public | CODE offset | Bytes | Original fixups | Unbound SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `hline_` | 0x6fe9 | 565 | 43 | `00db5faf3e00d09bff1c68bba30954de034c52ff9437987ed6cc746272fa22df` |
| `transmaskwallscan_` | 0x65c7 | 440 | 29 | `52e4a0921000072444f03962a8c6ea413fb3cbba2dca02e2447b61d8d1d64593` |

### Room renderer

[Room setup and drawing](../src/engine/drawrooms.c) adapts `drawrooms`
from lines 541–765 of the `ENGINE.C` pinned below. The 1995 stereo path
adjusts the eye position and frame page. This version scales visibility
directly by `xdimenscale`, keeps the earlier sector update and omits the
later stereo viewport adjustments and mirror pass. The message check
uses the helper on lines 174–183.

The historical `ENGINE.OBJ` range at CODE+0xf8c is 1,088 bytes with
SHA-256 `0ebd6d5f2302ed959d135416e69dff6cc04e5dd84011d7175e721423cde97bd1`.
The plugin located it with `omf-candidates --public drawrooms_`.
Of the 119 original references, 118 agree directly by site, type and
symbol, including 25 sites where local bindings became global. At +0x2ab,
the reference to CONST+237 becomes the external `_engine_signature_failure`.
Two branches in the separate object now refer to the shared exit at
`0x4918a`. The verifier checks both before accepting the linked bytes
and 112 LE pointers. In the [combined renderer](../experiments/conventional/render.c)
WCC386 branches directly to `wallscan` offset 3076. Both drawing exits
and both text routines use the same register pops and `ret 8`.

### Wall projection

[Wall column preparation](../src/engine/prepwall.c) adapts lines 1877–1952
of the `ENGINE.C` pinned under [whole-unit controls](#whole-unit-controls)
and its `PRAGMAS.H` signed fixed-point helpers. The serial four-column
loop consumes the two latest valid samples. As in that source, valid
input must supply both samples before the first interpolation. A zero
divisor skips the corresponding endpoint write.

The comparison copy of `ENGINE.OBJ` has 919 bytes at CODE+0x3d14 with
SHA-256 `9641774a3149312531c978807c202fa813fc60c56ecd4c3c9083196e91119df2`.
All 51 data fixups agree by site and symbol, including 46 sites whose
bindings changed from local to global. Only the relative operands
at +0x356 and +0x393 differ before linking. Both jumps target the
40-byte frame cleanup at 0x4551f. The standalone function names this
target as a non-returning external and promotes the masked flag through
a signed short. Watcom generates the conditional and final jumps.

[The two functions](../src/engine/wall_projection.c) use the short sector
layout and the clipping calculation in the pinned `ENGINE.C` lines
11213–11462. Fate uses the older unscaled screen-edge rays. Historical
`ENGINE.OBJ` places `owallmost` at CODE offset `0x1ab46` and `wallmost` at
`0x1b01a`. Both bodies agree with the image after binding 45 and 107 DATA
references and the shared flat call. Bind the left and right depths by
their scan order. The retained split controls label them in reverse.

The height coefficient depends on default integer promotion. Giving
`divscale15` a long prototype changes the signed load and the stack layout.
Promoting the masked 16-bit slope flag explicitly also keeps Watcom 10.5
on the same path as 10.0a. The 56 measured expansions occupy 958 bytes.
The helper ledger covers 48. Eight four-byte `scale` products and divisions
fall below its six-byte identification threshold. Both functions retain
four of these calls, including the final two endpoint divisions.

The control probe above also rebuilds `owallmost.c`, `wallmost.c`,
`wallmost_setup.c` and `wallmost_clip.c`. It verifies the full span and
152 LE pointers independently of the new object.

## Whole-unit controls

### Masked portal drawing

[drawmaskwall](../src/engine/drawmaskwall.c) follows lines 4973–5067
of the [pinned engine source](#build-map-writer) with the tile bound
from the branch before April 27, 1996. Widen the signed search state to
`long` before comparing it to `1L`. Without this promotion Watcom 10.5
changes the comparison and register choices earlier in the clipping loop.
The promoted expression works with both 10.5 and 10.0a.

The October 1995 `ENGINE.OBJ` public at `_TEXT+0x9989` spans 1,335 bytes
(SHA-256 `dd233b886f249d11c17ba94eca33acf12c3930c521bee29d8c5a9c169a0da73d`).
Both compilers match the first 1,331 unbound bytes and all 117 operands
after identifying `thesector` with `scan_sector` and `searchx` with
`picking_x`. The separate object uses a final external displacement
to the six-register return in `transmaskvline`, shared with `drawalls`.
The 106 LE sites and all 12 relative transfers match after binding.

The [geometry](../src/engine/bgeom.h), [visibility product](../src/engine/scale4.h)
and [byte fill](../src/engine/bufbyte.h) are shared with other engine
sources. The product and fill occupy six and 61 bytes. The other three
inline bytes release five locals before the shared return. A plain C
return in a separate unit generates two extra bytes. The [combined
engine trial](../experiments/conventional/README.md#compiler-generated-shared-returns)
lets Watcom generate both the stack adjustment and the jump to the
original shared cleanup. Earlier masked-wall
C fragments remain as comparison material. Only the eight count spans
in [masked_wall_tail.c](../src/engine/masked_wall_tail.c) still supply
sprite drawing.

[64 complete scenes](../tools/check_drawmaskwall.py) execute 345 of 349
instructions at the original address and again at a new address with a
separately moved return. The tests check portal clipping, overlapping
walls, animation, picking, raster calls and the caller's register frame.
A further 64 byte-fill cases per placement exercise all four remaining
instructions for odd addresses and counts.

### Portal visibility and point rotation

The pinned October 1995 `ENGINE.OBJ` contains these complete publics.

| Public | CODE offset | Bytes | Unbound SHA-256 |
| --- | ---: | ---: | --- |
| `cansee_` | `0xd529` | 482 | `f67cb313629651a927105657001e66f628b17b5b4f933a121cb625715a9b8550` |
| `rotatepoint_` | `0x10b72` | 146 | `211cb14107b3a22c793e22c3d91782eca2d6ab1ecd5c010422e0c0cfa50c891f` |

The [visibility search](../src/engine/cansee.c) follows the sector queue
in `ENGINE.C` lines 6720–6769 of the tree used for the [map writer](#build-map-writer).
The earlier build compares two wrapped products as signed longs and
calls `lintersect` before checking a portal. Each crossing must lie
strictly between the ceiling and floor on both sides. The shared
[geometry declarations](../src/engine/bgeom.h) retain the plane scanner's
40-byte sectors and 32-byte walls. The compiler emits every local branch.
The [grouped unit](../src/engine/movement_unit.c) also emits `add esp,44`
and the jump to `copytilepiece_+330`. The original `clipsectorlist` name
identifies the shared queue used in `ENGINE.C` and at DATA+0x195f50.
The [room fixtures](../tools/check_cansee.py) cover 16 maps including
slopes. [Another 47 cases](../tools/check_cansee_handoff.py) move the
routine and cleanup independently and check real intersection and height
calls, queue order, wraparound and callee cleanup.

[Point rotation](../src/engine/rotatepoint.c) follows lines 7836–7846.
Use the [same fixed-point product](../src/engine/dmul14.h) as the plane
scanner. Wrap the coordinate differences and negation before multiplying.
The two products in each `dmulscale14` share a single shift. Both 15-byte
expansions agree with the [helper ledger](../tools/data/build-inline-helpers.json).
In the combined trial, Watcom generates a jump to `clipinsideboxline_+216`.
This tail releases 12 local bytes, restores three registers and returns
with `ret 12`. The [fixture](../tools/check_rotatepoint.py) checks 2,144
cases at each placement, including all 2,048 table indices and aliased
output pointers.

### Planar pixel reader and PCX capture

The [capture unit](../src/engine/screencapture.c) keeps `readpixel16_`
immediately before `screencapture_`. Both WCC386 versions reproduce all
1,532 bytes under `/4r /s /or /bt=dos`. In the historical `ENGINE.OBJ`
identified below, the reader starts at CODE `0x8a89` and occupies 213
bytes (unbound SHA-256
`ef48a34f543b507f0b284a2699c1a6d4d0f58e82530fd1232323f12071a550f9`).
The 1,319-byte encoder follows at `0x8b5e`. Both restored publics keep
their 73 absolute operands and 12 relative calls. Two additional OMF
references expose the shared returns at `0x4abbf` and `0x50347`.

The reader follows `ENGINE.C` lines 4396–4415 of the tree used for the
[map writer](#build-map-writer). Only the original `koutp` and `readpixel`
operations remain inline. Watcom generates the register saves, split
test, address arithmetic and four color bits. Test the split before
adding the page offset. The bit mask always uses the original coordinate.
The [capture test](../tools/check_screencapture.py) moves both publics
together and probes all 16 colors on both sides of the split with every
adjacent bit inverted.

The [PCX encoder](../src/engine/screencapture.c) follows vanilla
`ENGINE.C` lines 2607–2731 and the `mul5` helper in `PRAGMAS.H` lines
1655–1657. Fate additionally selects the VGA read plane for chained
screens. An explicit unsigned comparison of the inversion flag restores
the full register comparison under Watcom 10.5. Both compilers can emit
the first 1,314 bytes with ordinary C returns. The local six-byte pop and
return sequence is shared at `0x50347` in Fate. The accepted source
releases the 24 local bytes and makes the terminal transfer through an
OMF reference. The descriptor, color and run length stay in the original
stack slots. The frame helper is provisional until the original compiler
unit reproduces that shared exit naturally.

For the [historical Build objects](BINARY-DEPENDENCIES.md#direct-use-of-build-objects),
use the unmodified Witchaven II `ENGINE.OBJ` with SHA-256
`42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561`.
The following samples start at public CODE offsets plus `0x4380a` and end
at the next public. Each extent can include private routines and shared
continuations. Every byte outside OMF fixup fields agreed with Fate in
these five samples. Absolute fixup sites also agree with the LE site sets.
Check binding classes and targets before claiming an exact match.

| Public | Loaded start | Extent in bytes | Assembly instruction bytes left | OMF fixups | LE sites |
| --- | ---: | ---: | ---: | ---: | ---: |
| `nextpage_` | 0x4b496 | 1,655 | 1,655 | 109 | 100 |
| `drawsprite_` | 0x4d6ca | 11,175 | 1,719 | 596 | 582 |
| `hitscan_` | 0x50f15 | 4,268 | 1,091 | 40 | 35 |
| `dorotatesprite_` | 0x573ac | 7,561 | 1,288 | 340 | 275 |
| `drawmapview_` | 0x59d2c | 5,380 | 1,071 | 301 | 289 |

The table is a snapshot. Remaining bytes use the 10.0a build at `c522962f` and count
inline assembly. It accounts for 36 bytes in `drawmapview_`. The larger
`drawsprite_` then had 9,456 bytes of C with assembly spread across 387
ranges. For current ownership see [world sprite projection](C-RESTORATION-PROGRESS.md#world-sprite-projection).

The complete [textured map](../src/engine/drawmapview.c) follows
Vanilla Duke `ENGINE.C` starting at line 7159, with the same packed types
as hitscan. The earlier renderer has 16 fractional screen bits, a 4,096
tile limit and a square-root lookup indexed using the high byte of a
floating-point value. The two expansions of that helper are identical.

For the sprite sort, compare the pre-April 27, 1996 loop at line 9861 of
[gamesrc-ver-recreation/build](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L9861)
(`ENGINE.C` SHA-256
`5efdbeef9c80c609dbd30b72bd0d19ee149ade4b65857471161caacaeac9f417`).
Keep the depth comparison before the index check and subtract the gap
inside the `while` body. Moving the subtraction to a `for` increment
changes the generated code. After a swap the last comparison can read
before the first temporary sprite. The signed byte displacement reflects
the original flat memory layout. The test seeds and checks this boundary.
The new object matches all 5,380 unbound bytes at `_TEXT+0x16522` and
all 301 symbolic operands in the historical comparison object.

The sector scan, vertical query and tagged search share the
[sector and wall declarations](../src/engine/bgeom.h) and
[44-byte sprite record](../src/engine/bsprite.h). Watcom 10.5 and 10.0a
produce identical code and fixups with `/4r /s /or /bt=dos`. Promote the
result of the low-bit masks to `long` to keep the word loads and
full-register tests. Keep the sign-bit visibility test unchanged.
Widen both tag mode bounds and only the comparison with one for the
collision mode. These choices leave the parameter widths intact.

The [sector scanner](../src/engine/sector_scan.c) and
[wall bunch renderer](../src/engine/wall_bunch.c) follow the earlier
[scan loop](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L767)
and [wall loop](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L976).
The matching forms predate the viewing range scale and the separate
parallax routine. The two wall sky loops read the global scales directly.
Watcom drops the earlier scalar assignments but still uses them during
register allocation. The sine argument to `mulscale14` is a signed short.
Preserving the order of the local flags and their ceiling and floor tests
reproduces the register choices in the historical engine object.
The scanner names the two projected depth arrays by screen side. This
keeps their proven addresses independent of older units' yb1 and yb2 names.

The wall renderer widens selected mask results to retain register-width
comparisons in 10.5. The hidden portal restores `smostwallcnt` and then
`room_mask_count` before appending a single opaque wall. With a plain
assignment, 10.5 drops the first counter store and shortens the function
by nine bytes. A volatile view bound to `_smostwallcnt` with `#pragma aux`
keeps the two writes on both compilers. Index both arrays from the saved
count to avoid rereading the global. The [test](../tools/check_wall_bunch.py)
checks all 17 references at two load addresses.

The [viewport](../src/engine/clear_viewport.c) and
[display page](../src/engine/clear_display_pages.c) clears follow the
[earlier Build routines](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L10641)
with the April 1996 branches. Both repeat an unsigned pixel across a dword.
Stereo rows are 64 KiB apart. The paged backend deliberately falls through
to the linear fill. Both routines call the timer before the shared register
restores unless the display is in text mode. The [fill and port helpers](../src/engine/viewfill.h)
follow Vanilla Duke `PRAGMAS.H`. The original display switch has eight
entries including two paths that only service the timer.

The [vertical query](../src/engine/vertical_range.c) follows
[getzrange](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L8578).
The earlier engine takes a byte for movement or hitscan clipping.
It tests wall bits 1 or 64 and sprite bits 1 or 256. Preserve the short
sine operand of `mulscale14` for the two diagonal margins. This produces
the two word loads and their separate sign extensions. The
[historical object check](../tools/verify_historical_zrange.py) identifies
a jump to `clipmove`'s register restores. A separate compilation needs
an external jump and an explicit 136-byte stack release to share it.

The [movement pair](../src/engine/clip_lines.c) corresponds to
[clipmove](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L7293).
In the earlier engine `clipmove` calls `getcliplines` with coordinates
and a goal by value. The callee resets the line count before checking the
starting sector. It scans walls to build the sector queue, then visits
sprites in those sectors. Even a blocked wall receives the floor query
outside the editor. Only an open portal receives the ceiling query.
The caller reads the low word of the full-width `raytrace` result and
accumulates the prior wall projection one axis at a time.

Watcom 10.5 and 10.0a both emit the two functions in 4,814 bytes.
The full-width first-hit comparison `(long)cnt == BOX_TRACES` matters
for register allocation. Leaving it narrow changes the saved coordinate
pointer and 153 bytes of the caller under 10.5. Widen the wall and
sector mask results, keeping the sprite flags in their existing long.
The
[signature check](../tools/check_clip_lines.py) uses the `clipmove_` public
in ENGINE.OBJ with SHA-256
`42559c74a9cd3bc22e11e6e123f3c72ac345326b66076250eab9c1915e4d8561`.
It normalizes offsets to the entry and replaces each object-local external
index with its symbol. The original operand bytes and all 151 ordered
records match, including the internal call. The shared return needs no
external jump record.

A five-function trial also matched all 5,566 linked bytes when followed
by `addclipline`, `keepaway` and `raytrace` in that order. The fifth
argument to `addclipline` was a long and the stored object tag was a
short. The build keeps those three existing helper sources separate.
The five-function trial still uses the external register restore for
`keepaway`.

The [wall separation routine](../src/engine/wall_push.c) follows
[pushmove](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L7668).
The earlier version takes a byte for the collision mode and tests wall
flags 1 and 64 for modes 0 and 1 respectively. It checks walls only.
The separate compilation transfers the result in EAX to the register
restore at the end of `copytilepiece`. The declaration uses `void`
because that jump never returns to the C body. Callers receive the
signed status and the restore removes four stack arguments.

Both Watcom 10.5 and 10.0a generate the same 999 bytes and named OMF
operands under `/4r /s /or /bt=dos`. Widen the masked wall and parallax
flags through `short` before testing the result as `long`. The comparison
of the byte collision mode with zero stays narrow. Widen the comparison
with one. Without these promotions, 10.5 emits 965 bytes, including
byte tests and a different arrangement of stack locals.

The original `pushmove_` in the ENGINE.OBJ identified above has 20 data
references and eight calls. The instruction bytes through the final jump
opcode and the ordered records match after normalizing external indices
and offsets as for the movement pair. The original compiler resolved the
last displacement within ENGINE.OBJ. Our isolated object names the target
with a relative OMF reference and leaves the displacement to the linker.

The [linked polygon clipper](../src/engine/clip_automap_polygon.c) follows
Vanilla Duke `ENGINE.C` line 7415 and
[the Build version history](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L10032).
Fate uses the earlier 16-bit shift for viewport coordinates. The scaling
helper takes its second argument in EBX. Its eight products and quotients
and the 32 absolute values follow Build's register arithmetic. The full
clipper agrees with the historical engine object through its reference to
the common ceiling-sprite return. The compiler emits that jump as an
external relocation in the shared-return pass.

The [world sprite renderer](../src/engine/world_sprite.c) adapts
`drawsprite` at line 5069 of the same `ENGINE.C` and the early fixed-point
helpers in the `PRAGMAS.H` below. It indexes the temporary sprite array
directly. Orientations 0 and 48 both use the camera-facing path, and
only those modes mark a sprite on the automap. The world projection
uses a fixed viewing range. Set up texture coordinates before scaling
the axes and copy the common height to the remaining three corners in
ascending address order. The byte repeat and word tile arguments affect
register selection at the helper calls.

At `_TEXT+0x9ec0` the comparison module agrees on all unbound bytes
except the final four-byte displacement. The isolated object has one
extra relative fixup for the shared exit. Of the 596 common operands,
265 agree directly, 304 change local visibility, three rename the
horizontal pick coordinate, and 24 change both visibility and depth
array names. The per-column depth symbols follow the names used by
the existing scan code. All targets agree after binding.

Three bundled passes provide the main instruction runs. Widening the
automap comparison changes the camera-facing path. The other two passes
also widen the sector flags, repeat tests and picking comparison, keep
the raster stores visible and reverse the depth operands of min and max.
One reloads the screen half-width and exchanges the two terms of the
vertical texture dot product. The other widens the occlusion type before
dispatch.

Eight additional bundled passes generate complete branches between
those runs. They vary which comparisons widen, the order of the
min/max operands and the order of factors in fixed-point products.
No instruction in a selected branch is patched. The [renderer tests](../tools/check_world_sprite.py)
also execute each pass as a complete function. The unspecialized source
reproduces the historical object directly.

### Whole slope renderer

The [conventional slope unit](../src/engine/grouscan.c)
follows the short sector declaration and early rendering paths at
[ENGINE.C lines 11464–11643](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L11464-L11643).
It uses the same `PRAGMAS.H` as the sprite renderer below, three bits
of column precision and the earlier x87 exponent lookup. The initial
trigonometric terms are shifted left by four. The two later viewing
range multiplications are absent. Both WCC386 versions emit the same
3,295 CODE bytes as `grouscan_` in the October 1995 engine object.

Of 258 ordered OMF fields, 254 agree completely. The four references to
`_sqrtable` at offsets 445, 468, 1028 and 1051 are private in the original.
The trial shares a single table with the separately compiled height
queries through an external symbol. The [verifier](../experiments/conventional/check_slopes.py)
requires that precise difference and checks the actual table bindings
after linking. The strict historical object comparison still differs.

In separate marker builds, both compilers emitted 41 helper expansions
covering 725 bytes with no branch widening. The exact build selects the
[294-byte entry and 34 control flow ranges](../tools/slope_flow.py).
The entry ends just after the conditional call to `loadtile`. The next
[330 bytes](../src/engine/grouscan_geometry.c) share its stack frame.
Together these two placements replace nine previous pieces. The compiler
now resolves the four branches to the common return, and C generates nine
stack accesses in the wall calculations. This preserves the 384 compiler
bytes that using all the original helper expansions would replace with
inline assembly. The exact build counts 2,954 compiler instruction bytes,
282 standalone and 59 inline assembly bytes here.

### Sprite queue and renderer

The [sprite queue and renderer](../src/engine/rotated_sprite.c) follow
`rotatesprite` and `dorotatesprite` at lines 8908 and 8986 of the same
[Build source](https://github.com/gamesrc-ver-recreation/build/blob/88ffca1bdb8d93c731f6d02e62ae5119393bc73b/ENGINE.C#L8908).
The fixed-point, tile, interpolation and port helpers follow that tree's
`PRAGMAS.H` (SHA-256
`b5e5dfafa92d1496165a28490e4dc2f13a54edf096a51568bf26fbd103b911a9`).
The wrapper always draws before queueing. It lacks the later full-screen
reset and second containment loop. Both scale paths center on the clip
rectangle. The shade narrows to a signed byte before palette selection
and `setgotpic` takes a short tile number. In partial four-column groups
the original compiler reads unused stack entries while finding a common
span. The bad-column mask bypasses the result. The fixture checks partial
groups with two different stack fills.

The unbound 10.0a output matches all 8,116 bytes at `_TEXT+0x13977`
in the comparison object (range SHA-256
`4fddee71eafecaaddf0768aa36504b30e7262108c413e2b5d8c13d805fd91357`).
All 360 OMF fields agree in position, width, kind and displacement.
A strict public comparison gives 301 identical fixups. Another 57
reference names that are local in the combined engine and external
in the isolated object. Two references use `_video_backend` for
`_vidoption`. The final binding checks every target against the demo.
The comparison object is only evidence. The build compiles the pair
from source.

The separate [10.5 queue](../src/engine/rotatesprite.c) keeps its
original descriptive names. Cast the results of masking flags with
128 and 64, and the page count with 127, to `unsigned`. The compiler
then emits all 555 bytes, including the frame setup, argument pushes
and return. No register constraints or inline instructions are needed.
The two calls and 18 DATA references retain their original targets.

For the paired object the same unsigned cast also applies to the
renderer flag masks, the bad-column masks, the angle masked with
1023 and the video backend test. Leave the chain-mode comparison at
byte width. Both compilers now agree on the unbound bytes, the public
offsets 0 and 555, and all 360 ordered symbolic fixups. Marker objects
agree on the 22 helper expansions.

The [segment and ray tests](../src/engine/hitscan.c) follow `lintersect`
and `rintersect` at lines 4907–4960 of the pinned Build release
`ENGINE.C`. Compute determinant products and differences modulo 2³²,
then interpret the result as a signed 32-bit value for the range
checks. The segment uses a 24-bit fraction. The ray uses 16 bits and
can continue past the direction vector. Both exclude the second endpoint
of the wall. Retain the original fixed-point multiply and divide helpers.

Compile in the order `hitscan`, `neartag`, `lintersect`, `rintersect`.
The entry offsets are 0, 4268, 5896 and 6167. Both intersection functions
jump back to the same return at offset 4262. Test the complete object
at two bases so the shared return travels with its callers.

The [tagged object search](../src/engine/hitscan.c) follows `neartag`
at lines 7048–7164 of the pinned Vanilla Duke `ENGINE.C`. The packed
records are the same as in hitscan. Keep the sine samples signed shorts
at the boundaries of `mulscale14` and `dmulscale14`. With long parameters,
Watcom 10.0a combines loads and sign extensions and emits 1,612 bytes.
The signed word parameters reproduce all 1,628 unbound bytes at
`_TEXT+0xe7b7` of the comparison object, including the addends. All
24 fixups agree in offset, symbol and addressing mode. The 13 inline
expansions are two single and two double products, five signed scales
and four absolute values. Replacing the absolute values with conditional
C expressions changed the register allocation in all 64 trials.

The complete [hitscan](../src/engine/hitscan.c) follows the function
starting at line 4520 in the pinned Vanilla Duke `ENGINE.C`. Its packed
sector, wall and sprite declarations follow `BUILD.H`. This earlier
engine uses constant masks 64 and 256 and initializes only the sector
index on failure. The initial XY limits are `0x1fffffff`. It shifts the
slope numerator before taking the absolute value and omits the later
sign check. Keep the first argument of `divscale15` a signed short.
Watcom 10.0a then emits the sign extension at the register boundary.
The square-root lookup and multiply registers follow the earlier Build
instructions. Both the unbound 4,268 bytes at `_TEXT+0xd70b` and all 40
symbolic operands match the comparison object. The build uses only C
and its in-source Watcom helpers.

The bundled compiler combines tests of the sector and wall flags. Holding
the masked values in AX yields the expected branch distances. The final
floor-sprite edge uses an XOR from the separate wall-mask pass, then the
test and short jump from the default pass. The register declarations
supply no opcodes. Verify all three complete functions as well as the
combined routine. The default 10.5 pass places the three intersection and
two height locals four bytes above their positions in the original frame.

For [nextpage](../src/engine/nextpage.c), compare `_TEXT+0x7c8c` through
the byte before `loadtile_` at `_TEXT+0x8303` with raw offset `0x70a96`.
Lines 2264–2358 of the pinned Vanilla Duke `ENGINE.C` above describe two
permanent sprite passes around presentation, the 350/480 page offsets,
cache aging and frame bookkeeping. Check Fate's video dispatch and hardware
waits independently. The epilogue jumps to `restore_ebp_edi_esi_edx_ecx_ebx`.
Preserve that frame contract and the symbolic port operations. Keep the
external object in scratch as a comparison control.

The [five planar writes](../tools/data/watcom-planar-ports-transfer.json)
now use Watcom's `outp` intrinsic. Empty argument constraints preserve the
full EDX port and EAX value. Declaring the source pointer first in the
index pass keeps the original stack slots in all three passes. The
[vertical timing routine](../src/engine/set_vga_vertical_timing.c) also
uses `outp` for [two more CRTC indices](../tools/data/watcom-crtc-indices-transfer.json).
The first write to index 9 and the write to index 16 preserve the
surrounding register allocation. The final index 9 still uses `koutp`.
All ten instructions retain the same bytes in the complete 70,984-byte
renderer and in the separate game objects.

[Watcom 10.0a now compiles the complete function](../src/engine/nextpage.c)
and the six-entry table at `0x4b47e`. Watcom 10.5 emits the same table from
the display pass. With both translucent column procedures and video
shutdown before the table, Watcom emits `8b c0` at `0x4b47c` to align it.
The [grouped build](../src/engine/page_unit.c) also restores the local
stack release and jump to `transmaskvline`+406. Both the entire relocated
page routine and the destination bytes must match the separate control.
The 28 bytes before the indirect jump use three complete
compilations of the same function, with the guard ahead of the flag-changing
register clear and the CRTC calculation after the backend byte is copied.
The historical object calls the reader
`permtail` at DATA+0x140cf and the writer `permhead` at DATA+0x140cb.
The older placement helpers use different names. Verify the indices
across the 511-to-0 wrap. The three distinct loops draw regular sprites,
draw deferred sprites and age the queue. Stereo frames bypass all three.

The pixel and port helpers follow `PRAGMAS.H` lines 1457–1460, 1636–1644,
1731–1739 and 1750–1794. The compiler emits the same helper instructions.
The three-byte release of the two local pointers is an explicit frame
adapter. The shared exit is a symbolic tail jump to `0x4abbe`. The original
engine object places that label in the same CODE segment, so it only
needs nine relative call records. The isolated source object has a tenth
relative fixup for the jump. Its table and dispatch add seven CODE
references alongside 99 DATA references.

The other nine `nextpage_` fixups are relative calls. Decoding each call
in Fate gives the following targets for the historical external names.
Use these when checking the compiler's symbolic calls.

| OMF external | Target in Fate | Calls |
| --- | ---: | ---: |
| `stereoblit_` | 0x59b58 | 1 |
| `dorotatesprite_` | 0x573ac | 2 |
| `faketimerhandler_` | 0x31ec4 | 3 |
| `setvisualpage_` | 0x44220 | 1 |
| `setactivepage_` | 0x4417c | 1 |
| `agecache_` | 0x40f2d | 1 |

## Networking and packet provenance

[commercial-game-sources/duke_nukem_3d](https://github.com/commercial-game-sources/duke_nukem_3d),
commit `e75bb067c0d3eba8f716b7781a5c5b6ec93cc2d4`:
`BuildEngine.zip/SRC.ZIP` SHA-256
`a3356a967505baa11337c0916e44986cc835972547fc29b9b9aaa0ab2f919627`.

| Member | SHA-256 | Local consumers |
| --- | --- | --- |
| `MULTI.C` | `1dae938eb772e05e424c0185ef6ea83745ea62ba8bb7528846f3a82a77bf467f` | `src/network/netsend.c`, `sendpacket.c`, `getpkt.c`, `netctrl.c`, `ipxctx.c`, `serialin.c`, `src/fate/network_initialize.c`, `network_shutdown.c` |
| `GAME.C` | `054f06aa497958293fe2224064d25ab752d21fc313c1dd3755ec53999ba3b67d` | `src/fate/receive_packets.c`, `synchronize_network_players.c`, `faketimerhandler.c`, `draw_map_overlays.c`, `render_gameplay_frame.c`, `tagcode.c`, `game_input.c` |

Lines 153–363 of `MULTI.C` cover initialization, shutdown, IPX, serial
setup and socket close. Line 78 declares the two volatile queue indices.
Fate uses INT 2Fh and INT 7Ah directly for discovery and the socket.
The real-mode buffer layout and peer-number calculation follow the historical
source. The 32-bit flat Watcom model cannot declare ES as an interrupt
clobber. The discovery result in ES:DI is unused here. The original
consumes AL and leaves EDI volatile. The guest tests model the status
and EDI, without simulating the real-mode driver or changing ES.

Compiling the [group](../src/fate/network_initialize.c) with
`/4r /s /or /bt=dos` in Watcom 10.0a and 10.5 produces the five publics at
offsets 24, 293, 337, 362 and 1,324. Placing the socket close directly
after shutdown allows fallthrough. The two conditional exits target the
previous RET. The serial exits share the IPX restore at offset 1,301.
The [binder](../tools/bind_network_init.py) checks the four branch targets
and leaves the displacements intact. All 147 DATA and 12 CODE pointers
and 18 calls use the ordinary OMF group path.

Preserve ordinary-char alias reloads and unsigned wrapping before signed shifts.
History peer -1 uses proven target DS overlays, not separate portable arrays.
`getpkt.c` is included after initialization to retain the shared return; its
local-0xff broadcast path is outside the valid domain because historical `j`
is uninitialized. Keep GS-preservation contracts, packet/ring bounds and truncated
length semantics from the source. The [receiver](../src/fate/receive_packets.c) uses a signed word
for the parity test. The count wraps as an unsigned word. Two empty Watcom
barriers preserve the checksum cursor reload and the order of the message
delay calculation and volatile clock read. Empty register constraints pin
the delay and parity calculation for both compilers. None emit bytes.
The [network polling loops](../src/fate/synchronize_network_players.c)
adapt `waitforeverybody` from the same GAME.C. The two stages, packet
sizes and resend timing follow the demo.

The [IRQ1 handler](../src/fate/keyboard_interrupt.c) adapts lines 5004–5033
of this GAME.C. Fate acknowledges IRQ1 before reading the scan code and uses
a 64-byte queue. In Watcom 10.5 the uncast tests produce 324 bytes. Casting
the results of both bit operations to unsigned restores the full-width
comparisons and all 336 bytes. Watcom 10.0a accepts both forms. The 37 OMF
fields comprise 36 DATA references and a relative call to `__GETDS`.

The [game input unit](../src/fate/game_input.c) follows GAME.C order.
Both Watcom 10.0a and 10.5 produce the same 1,078 bytes, five public
offsets and 105 OMF fields with `/4r /s /or /bt=dos`. The first 457
bytes adapt [the leader handoff](../src/fate/rotate_network_lead_player.c)
from `checkmasterslaveswitch` at lines 4909–4961. Keep the unsigned test of
the masked button word and the volatile timer. Watcom 10.5 otherwise tests
a single byte or moves clock and player loads across the queue reset.
The [packed input](../src/fate/syncin.h) is shared with weapon animation.
Both tests in the handoff and the weapon request refer to the button word
at offset three. These references use one external array and OMF addends.

The installer, restore routine and handler start at offsets 457, 547
and 585. They occupy 464 bytes and share 50 OMF fields, including
43 DATA pointers, the handler CODE pointer
and six calls. Watcom 10.5's `dos.h` declares a far interrupt handler for
both vector services. Passing the function directly makes the compiler
supply its offset in EBX and the current code selector in CX. Initializing
the key loop counter before the `for` prevents a call to `__STOSB`.
The [IRQ1 fixture](../tools/check_keyboard_interrupt.py) changes both the
handler position and selector, checks that interrupts are disabled during
installation, and verifies restoration of the previous vector and the BIOS
keyboard flag mask. The five port operations remain inline.

The last 157 bytes adapt [the portal search](../src/fate/sectors_share_portal.c)
from `testneighborsectors` at lines 5035–5056. Signed short arguments,
wall counts and loop indices suffice with the shared sector and wall types.
Equal wall counts select the second sector. The differential fixture includes
asymmetric neighbors and nonzero high halves in both argument registers.
The two adapted function bodies and both vector routines also agree line
for line with the local Build `GAME.C` revision with SHA-256
`1bcee86e1ec25adee62811faee809fdba31d1134a4b83454f0ae04035739a758`.
Line numbers above use the pinned archive.

The timer adapts the input loop in GAME.C at line 5408. Fate uses packed
five-byte inputs, a signed tick test after a wrapping addition, and
interrupt-updated clock and key state. For the queued checksum word, store
both bytes at the current index and its successor before advancing by two.
Separate post-increments change instruction order. The client updates the
previous movement fields as it writes them and compares each half of the
button word independently. The timer fixture checks both images.

The [overhead overlay](../src/fate/draw_map_overlays.c) follows
`drawoverheadmap` at line 5641 in the same `GAME.C`. The packed records and
`mulscale16` and `dmulscale16` contracts follow the Build headers. The
visible player index in the color test shares a temporary with the
interpolation rate and later sprite calculations. The orientation tests
reload the player index. The rate switch expects a negative sentinel or
one of 0, 1, 3, 7 and 15. It has no default assignment. The earlier
position record is three longs wide. All 108 data operands and nine
relative calls use named external symbols.

Both builds retain 41 original fixed-point helpers in this function.
The [helper audit](../tools/build_inline_evidence.py) verifies the call
order in the restored source and matches each complete measured expansion
to the historical header digest. Run its optional `--game-source GAME.C`
check with the pinned input above to reproduce the original order.
The 15 single products and 26 double products account for 480 inline
bytes. The restoration planner preserves these bytes as original assembly.
A missing marker, a reordered call or changed expansion leaves the sequence
unclassified so it can be reviewed again.

The [gameplay frame](../src/fate/render_gameplay_frame.c) adapts
`drawscreen` from line 3407 of the same `GAME.C`. The viewport cases
follow lines 3550–3620. Fate omits the player sprite hiding and the
multiplayer weapon drawing, then adds its own weapon clipping, close hit
sequence, HUD and message timing. The map scaling call uses a signed
word for the width. The key state and clock are interrupt-updated and
volatile.

The view selector assigns the winning index only for scores strictly
above the previous maximum. A stationary nearby player with age 131,072
can give a signed score of INT32_MIN. If no first-round score beats that
value the index is uninitialized. A bounded fixture seeds the original
stack slot to check the observed machine behavior. Portable C callers
must ensure that the first round selects a winner.

Under the bundled 10.5 profile the repeated viewport expressions emit
41 references to the width and 42 to the height. Naming the common
edges reduces those counts to five and four respectively, as in the
10.0a object. The camera pass keeps the uncast comparisons. Full-width
comparisons and a separate view count produce the selection pass. The
overlay pass also tests the sixteen-view limit before computing its
quarter edges. The 65 cases include a nonsequential list of all sixteen
players and exercise every instruction in all three versions.

The [board update](../src/fate/tagcode.c) adapts `tagcode` from lines
1768–2066 of the same `GAME.C`. Fate dispatches only the low byte of
each trigger. It re-reads the sector after a callback, preserves the
upper hitag byte on a one-shot trigger and adds a board-specific event.
It omits the sample's local prediction updates. The full-width lotag
comparisons and the old floor height read on line 1860 affect the
generated code. Removing that read changes the size by 15 bytes with
both Watcom versions, even though the platform carries players only
in the horizontal plane.
