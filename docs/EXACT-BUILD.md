# Reproducing the October 1996 FATE.EXE

On 64-bit Windows, run from the repository root with 64-bit Python 3.12 on PATH,
as used in CI. PowerShell is optional for the exact build.

```powershell
python tools/verify_ci_build.py
```

The Python entry point verifies the bundled inputs and calls the Python compiler driver to
compile the C sources with Watcom 10.5 under DOSBox, then assembles the NASM
sources and packs the LE executable at `work/ci-build/FATE.EXE`.
It checks the pinned size of 741,347 bytes and SHA-256
`61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.
Use `--resume` to rebuild and recheck image identity while reusing only verified compiler and
NASM outputs, or use `--build work/<new-name>` for another clean build.
Default validation is exact-image acceptance only: no unit-test suite, behavioral
fixtures or game smoke. Pinned Capstone supports linker context guards;
Unicorn is installed only for full validation. Add `--full --jobs 4` for the
broad regression suite on tooling changes or periodic checkpoints; fixtures then
run concurrently. Smoke requires the separate, explicit `--full --smoke` option
and is skipped for the current restoration task.
See the [focused restoration workflow](RESTORATION-WORKFLOW.md) for probes,
changed-unit checks, provenance, bounded logs, and stage timings.

The [pinned inputs](../tools/inputs.sha256) include the 10,832-byte DOS/4G stub
from `EDITART.EXE`, the Watcom 10.5 compiler and graphics library, NASM 3.02,
DOSBox 0.74-3, and `DOS4GW.EXE` for the smoke test. The builder also accepts
either of the pinned `EDITART.EXE` versions as its stub source.
Use `--graph-library` to supply the same graphics library from another path.

The packer generates the LE headers and page map. The
[relocation inventory](../tools/data/le-relocation-order.json)
records source offsets and target object numbers in the original order.
Target offsets and their encoding widths come from the generated operands.
The packer accounts for nine cross-page records and the implicit high zero
byte of the final CRT relocation.

See the [independent WLINK experiment](HISTORICAL-LINKING.md) for the
separate source-only probe and the criteria for retiring the packer.

## Menu and lifecycle objects

The [lifecycle checks](../tools/check_subsystem_lifecycle.py) use two
complete objects. `gameinit.obj` includes `pretiles.c` and `frameprf.obj`
includes `shutdown.c`, `selmap.c` and `gameloop.c`. Recompile the owning
object after changing an included file. The [independent menu trial](../experiments/conventional/README.md#linked-menus-and-save-slots)
places both objects after the menu library with WLINK and checks the
shared shutdown state. Only the exact build uses the packer.

## Player movement

The 4,176-byte update at loaded `0x2b3ed` shares one stack frame from
entry to return. Watcom 10.5 compiles the [first four calls](../src/fate/player_motion.c)
with `/4r /s /or /bt=dos`. Their 953-byte object supplies seven runs
in the first 1,152 bytes. The [layout](../tools/player_move_layout.py)
pins each public, the object records and the eleven retained runs.

| Entry | Input | Continuation in the shared frame |
| --- | --- | --- |
| `begin_player_move` | EAX player | +0xb2 with EAX input offset, or +0x26c after deferred clipping |
| `move_player_axes` | EAX input offset, ESI raw player, EDI signed player | +0x273 with the geometry player saved |
| `resolve_player_collision` | EAX player and stack copy | +0x313 for keyboard turning |
| `apply_player_look` | ESI player, buttons at ESP+24 | +0x480 for vertical movement, or +0x1046 for early return |

The private entry reserves four bytes and spills the Z pointer there.
The game uses ESP+16. Collision setup reads the player before three
pushes in the compiler output and after them in the game. Earlier C
retains both instruction sequences, the original entry and the
200-byte turn. The other phases and the common return follow in four
placements.

The [test](../tools/check_player_motion.py) first rebinds all 18 prefix
placements and all 81 DATA operands. It then runs the four unsliced
calls at two addresses. It checks the private returns and the two
jump exits, maps the deferred spill back to the game frame and compares
the resulting state and callbacks with the original prefix.

## Stream input

The bundled compiler now emits four complete stream input objects.

| Object | Public entries in order | CODE bytes |
| --- | --- | ---: |
| [rtfread](../src/runtime/stdio_read_items.c) | `fread` | 458 |
| [rtfgetc](../src/runtime/stdio_read_character.c) | `fgetc`, `refill_and_get_character`, `fill_buffer` | 355 |
| [rtfseek](../src/runtime/seek_stream.c) | `seek_within_buffer`, `fseek` | 318 |
| [rtread](../src/runtime/read_descriptor.c) | `read` | 275 |

[Deer-RE's fread](https://github.com/fgsfds/Deer-RE/blob/83288c94291a6532600cb55232745c209d618b5a/src/runtime/fread.c)
adapted the earlier Fate source. Its register staging for the intrinsic
copy helped replace Fate's 42 placed ranges with one compiler segment.
Fate keeps the stream cursor across direct reads and rounds the request
down to a 512-byte boundary. The [object check](../tools/verify_stream_items.py)
requires six relative calls. The [behavior tests](../tools/check_fread_buffer.py)
cover text and binary input, partial items, allocation, short reads and
segmented copies. These changes consolidate existing C coverage.

[rtread](../src/runtime/read_descriptor.c) replaces the partial C objects,
the shared `fwrite` epilogue and the remaining assembly of `read`. WCC386
10.5 with `/4r /s /or /ms /r /bt=dos` emits all four relative calls. Two inline
DOS interrupts with carry conversion account for 12 bytes. The compiler
generates the other 263. The [descriptor tests](../tools/check_dos_read.py)
check in-place CR removal, the seek past Ctrl-Z, device reads and errors.

## Stream output

[rtfwrite](../src/runtime/stdio_write_items.c) supplies the entire 487-byte
`fwrite` function in one WCC386 10.5 object. The seven previous compiler
contexts supplied 30 placements, including the intrinsic copy taken
from a separate wrapper. The complete object uses the same flags as
`rtfread`. Watcom generates the copy, all branches and seven relative
calls. The [WLINK trial](../experiments/conventional/README.md#linked-stream-and-dos-file-services)
places the whole `fwrite` object once.

[Deer-RE's fwrite](https://github.com/fgsfds/Deer-RE/blob/7585db3094602d35707dffa28e2bdd17542e5da0/src/runtime/fwrite.c)
helped recover the register order for saving and clearing stream status.
In Fate a positive short write or a zero result calls `set_errno(12)`.
Both paths discard the item count, even after earlier successful writes.
A return of -1 preserves the descriptor error. The [whole-call tests](../tools/check_fwrite_items.py)
model these outcomes along with text mode, allocation and buffer flushing.

[rtwrite](../src/runtime/write_descriptor.c) supplies the entire 465-byte
DOS descriptor writer with WCC386 10.5 and `/4r /s /or /ms /r /bt=dos`. In text
mode a CR can fill the buffer before the corresponding LF is consumed.
After a short write, the result adds the bytes accepted by DOS in that
chunk to the source count saved at the last successful flush. The
[whole-call tests](../tools/check_dos_write.py) cover both buffer sizes,
append seeks, stack exhaustion, short writes and errors.

The compiler generates 428 bytes. The DOS seek, four writes and their
carry conversions account for 32 inline bytes. The stack reservation and
the direct save of ESP into the buffer slot account for five more.
The ordinary pointer assignment with Watcom's dynamic allocation idiom
used a temporary register. Controlled builds of that candidate yielded
467 bytes under 10.5 and 484 under 10.0a. The older compiler retained
the temporary and widened the mode and newline tests. Both controls
used the same local mode union, omitting unrelated packed declarations
that 10.0a rejects. These results describe that candidate alone.

## Raw descriptors and file creation

[Deer-RE's raw reader](https://github.com/fgsfds/Deer-RE/blob/2b9aa9897bba3e554a3cfe290b058da319d7012c/src/runtime/qread.c)
passes the DOS function number in AH. Fate preserves a second copy of
the result in EDX and masks the low error word in EAX. The cast alone
selects a different five-byte instruction sequence. The
[raw writer](https://github.com/fgsfds/Deer-RE/blob/2b9aa9897bba3e554a3cfe290b058da319d7012c/src/runtime/qwrit.c)
and [seek declarations](https://github.com/fgsfds/Deer-RE/blob/2b9aa9897bba3e554a3cfe290b058da319d7012c/src/runtime/rtwrite.h)
adapt earlier Fate work. Fate holds the low DOS error word across the
status test and sets the write arguments in a different order. WCC386
generates the stack frame, buffer spill and reload. Only the two
interrupts and carry rotations remain inline in the 124-byte writer.

[rtopen](../src/runtime/open_file.c) replaces 46 C placements and 146
standalone bytes. `open` forwards a stack argument to `sopen`, which
strips leading spaces, checks existing handles and reopens a newly
created file with the requested sharing mode. A failed truncation
retains its DOS error even if closing the handle fails. The third
entry, `__set_binary`, updates the descriptor and uses IOCTL for devices.
Its query clears AL and its update clears DH with `mov`. WCC386 chose
`xor` for zero assignments. These four bytes are included in the 58
inline bytes across the module.

The five descriptor objects and the two item routines use WCC386 10.5
with `/4r /s /or /ms /r /bt=dos`. The small model changes OMF frames
from FLAT to the target itself. Both forms produced identical CODE
in the five descriptor objects. The [stream checks](../experiments/conventional/check_streams.py)
compare 2,430 bytes and 41 ordered fixups across seven whole members
of Watcom 10.0a CLIB3R, allowing only the named symbol translations.
The seven corresponding 10.5 library members do not match as whole
segments. This distinguishes the runtime libraries even though 10.5
can compile the matching code.

## Near heap and memory fill

[Allocation](../src/runtime/near_malloc.c), [release](../src/runtime/dos_free.c)
and the free-list models use a common [44-byte region header](../src/runtime/heapreg.h).
The [three initial values](../src/runtime/near_heap_defaults.c) replace
12 bytes of anonymous assembly DATA. The region head and rover start
null and the maximum free block before the rover starts at zero.

[Deer-RE's heap wrappers](https://github.com/fgsfds/Deer-RE/tree/f7b6b17e4a234dc1f3b65426d440ca078c6d45bd/src/runtime)
adapted an earlier Fate implementation. The `(__segment)heap` technique
works here too. Fate scans from the head and lets the last region catch
any remaining address, including zero. Its release wrapper updates the
maximum for any region other than the rover. Deer instead skips null,
caches the last region used by free and tests address order.

Use WCC386 10.5 with `/4r /s /or /ms /r /bt=dos` and add `/ol` for
release. All 20 symbolic fixups in these two wrappers and
[memset](../src/runtime/fill_memory.c) use the target as their frame.
Add `/ot` for the fill wrapper to match the paragraph alignment of
`set386` in both archives. Its call targets `__STOSB` directly.
[The two pattern fills](../src/runtime/rtfill.inc) assemble in both
NASM and WASM, replacing the 163-byte `__stos` library member.

The [stream experiment](../experiments/conventional/check_streams.py)
checks these four contributions alongside seven file I/O units.
The eleven Watcom 10.0a CLIB3R members match 2,938 CODE bytes and 61
fixups after mapping external names and same-address aliases. Of these,
`set386` and `__stos` also match in 10.5. These results identify matching
runtime implementations without establishing a unique game compiler.

## Far-memory move

The [far move](../src/runtime/far_move.c) compiles as one 98-byte function
with `/4r /s /or /ol /ms /r /fpc /zl /zld /nm=fmemmove /bt=dos`. Use far
byte pointers as the parameters. In this test an extra pair of locals
changed the register allocation. The `/3r` control used EBX in two places
where the original uses EAX. The compiler emits the overlap decision,
backward loop and return. The forward copy uses two inline
helpers totaling 12 bytes. C halves the count between them. REP MOVSW
preserves the carry for the trailing byte. The operand-size prefix
precedes REP in the demo. The [later Open Watcom
source](https://github.com/open-watcom/open-watcom-v2/blob/9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8/bld/clib/memory/c/fmemmove.c#L136-L186)
corroborates the division between C and the non-flat 386 helper.

The compiler controls build a 326-byte OMF object identical to the
10.5 CLIB3R member at ordinal 238. The module name and the absence of
default-library and source metadata matter for this comparison. Dropping
`/zl` also makes WLINK request MATH3R.LIB. Both tested compilers produced
the same object with these switches. The 10.0a library member at ordinal
246 has the same CODE but uses a separate LNAMES record for `_TEXT`.

The [fixture](../tools/check_far_move.py) checks the complete object hash
and all 98 bytes against the demo. It exercises 504 protected-mode cases
including zero length, odd counts, overlap in both directions and distinct
selectors with equal offsets. The three former placements supplied nine
compiler bytes, including a shift borrowed from near `memmove`. The new
object supplies 86 compiler bytes and 12 inline bytes. This retires 89
precompiled bytes, preserves all nine earlier C bytes and adds 77 more.

## Choosing a compiler for a trial

Use the compiler and flags already measured for the unit. Most probes
need only one version. Check another version if an instruction sequence
or a function boundary warrants it. Verify affected alternatives before
acceptance and keep both supported profiles in the final checks when
the historical kit is available.

The [runtime and linker evidence](HISTORICAL-LINKING.md#dos4g-controls-with-watcom-100a)
favors the 10.0a libraries and WLINK 10.0. It cannot identify one C compiler
for the whole game. For example, 10.5 matches the 1,886-byte actor dispatcher.
The same source under 10.0a is ten bytes shorter. In the
[projectile pair](HISTORICAL-LINKING.md#projectile-compiler-control),
only the first function differs between versions. The complete input
function below shows why the older compiler remains useful. The
[Watcom 11 trials](WATCOM-105-RECOVERY.md#watcom-110c-comparison) are
separate comparisons and do not run during ordinary development.

## Watcom 10.5 without precompiled CODE

The default 10.5 build uses C and assembly source for all 414,639 CODE
bytes. The DOS/4G stub and GRAPH.LIB fonts are separate binary inputs
outside CODE. Full verification still checks the matching library members.

To compare with the former library selections, reuse the same C and NASM
outputs and save a separate executable. No 10.0a kit is required.

```powershell
$b = "work/ci-build"
$saved = $env:PYTHONPATH
try {
    $env:PYTHONPATH = (Get-Content "$b/validation.json" -Raw | ConvertFrom-Json).dependencies
    python tools/build_fate_exe.py $b "$b/asm" tools/inputs/demo/dos-stub.bin work/FATE-LIB.EXE --precompiled-code
    if ($LASTEXITCODE) { throw "Library comparison build failed" }
    python tools/compare_exe.py "$b/FATE.EXE" work/FATE-LIB.EXE
    if ($LASTEXITCODE) { throw "Library comparison failed" }
} finally {
    $env:PYTHONPATH = $saved
}
```

Both image builders accept `--precompiled-code`. It selects only
[verified assembly ranges](BINARY-DEPENDENCIES.md#complete-library-matches).
The C share stays the same. An explicit runtime, graphics or math CODE
archive also requests a comparison. Use `--no-precompiled-code` to reject
these overrides. The default and comparison must pass identical size and
SHA-256 checks.

## Optional Watcom 10.0a modules

To build a second exact executable, supply a local copy of the DOS Watcom
10.0a kit. Keep it outside version control. The builder checks
[`bin/w32run.exe`, `bin/dos4gw.exe` and `binb/wcc386.exe`](../tools/data/watcom100a-compiler.json)
by SHA-256. These programs run the compiler and contribute no file bytes.

```powershell
python tools/restore.py validate --build work/restoration-build --full --jobs 4 --watcom100a C:\WATCOM100A
python tools/restore.py doctor --build work/restoration-build
```

**Default (10.5)** remains at `work/restoration-build/FATE.EXE`.
**Mixed (10.5 + 10.0a)** writes `work/restoration-build/wat100a/FATE.EXE`.
It reuses the other 10.5 objects. Both profiles build CODE from source
and use the same font data.
The profiles describe two verified recipes. The exact compiler used
for the original game remains unknown.

The [module registry](../tools/build_watcom100a.py) selects complete C
objects for a second link. Before reading the remaining inputs, it omits
the previous C and assembly ranges covered by each complete function.
A shared object can still supply bytes elsewhere. For example, the
[complete input function](../src/fate/collect_input.c) replaces 116 ranges
from eight bundled C objects. Watcom 10.0a emits all 3,097 bytes in a
single object. Compiler coverage for that function is identical in both
builds.

The tenth module, [nextpage](../src/engine/nextpage.c), contributes a
24-byte compiler switch table and 1,655 bytes of instructions. Its
[execution test](../tools/check_nextpage.py) covers 71 scenarios at the
original and an alternate address. A second compilation instruments
the Watcom inline helpers. The inventory rechecks the marker object
and counts 367 inline bytes separately from 1,288 compiler-generated
bytes. Only the ordinary object is linked.

The bundled compiler uses the same source for the display, guard and
index passes. It also keeps the earlier C implementations of parts of the
pixel loops. The [fixture](../tools/check_nextpage.py) executes each full
pass at two placements, checks the instruction boundaries and LE targets
of all 40 new slices and the six table entries, and executes the final
linked routine. The default build needs 96 inline bytes here.

The eleventh module compiles [four geometry queries](../src/engine/hitscan.c)
into one 6,413-byte object with 58 DATA references and six relative
calls. Two calls to `rintersect_` and one to `lintersect_` resolve
inside the object. Both intersection functions return through the last
six bytes of `hitscan_`. The compiler emits both jumps.

The [hitscan checks](../tools/check_hitscan.py) exercise 1,307 instructions
in 121 scenarios with controlled calls. Another 17 cases call the compiled
ray routine. The [tag search](../tools/check_neartag.py) runs 32 cases
with the compiled segment routine. The [intersection checks](../tools/check_intersections.py)
run 17 cases per function and check the shared return. The group runs at
0x50f15 and 0x330000 to check relative calls, outputs, queue order,
saved registers and stack cleanup. The bundled build also checks each
hitscan pass and the final linked routine. Use `python tools/restore.py context neartag_`
to inspect both object profiles.

The twelfth module, [drawmapview](../src/engine/drawmapview.c), covers
5,380 bytes with 289 data references and 12 calls. Its 58 measured helper
expansions account for 785 inline bytes. The [renderer fixture](../tools/check_drawmapview.py)
runs 72 scenarios at each of two addresses. It checks projected points,
clipping decisions, sprite ordering, palette, shading, tile loading and
draw calls. Clipping and rasterization use bounded callbacks. The scenarios
reach 1,439 instructions. The second root calculation always has a large
input, so a separate helper test supplies 64 and checks the other three
instructions. The tests do not run the game.

The same fixture exercises the linked bundled renderer and four complete
10.5 passes. Some passes would overlap the next function at the original
address, so each runs at two isolated addresses. All 151 new placements
start and end on instruction boundaries. The fixture checks the 25 LE
fields and the target of the one relocated direct call in these placements.
The historical build replaces all 444 bundled placements in this range.

The [overhead lines and sprites](../src/fate/draw_map_overlays.c) compile
to one 4,638-byte function with 108 data references and nine relative
calls. The [fixture](../tools/check_map_overlays.py) checks all 1,210
instructions in 83 scenarios. It calculates line endpoints, colors and
icon arguments independently of the machine code and checks their order
at the original and relocated addresses. The three unsupported rate
masks in the test follow a sprite that has already set the ratio.

Both renderer fixtures [verify the bundled passes](../tools/renderer_placements.py)
at two addresses. For the overlay they exercise the five passes individually
and check the 75 selected ranges against the rebuilt executable. The earlier
C objects already supply all 108 data references and all nine calls.

The [sprite queue and renderer](../src/engine/rotated_sprite.c) share one
8,116-byte object. The renderer starts at offset 555 and jumps back to
the final six bytes of the wrapper to return. Each public symbol has a
separate marker comparison. The inventory translates both sets of ranges
to offsets in the same object. The build verifies 293 DATA references,
66 external calls and the call between the two functions.

The [rotation fixture](../tools/check_rotation.py) runs 15 queue cases
and 118 drawing cases, covering all 1,997 instructions at both addresses.
It checks projection before clipping, then supplies controlled polygons
and checks the row and column spans, texture positions, palette selection,
page switches and VGA port writes. Bounded callbacks stand in for the
external clipping and raster routines.

Watcom 10.5 also compiles both functions from this same file. The fixture
checks the complete object before using the [complement](../tools/rotation_layout.py)
of the 328 earlier renderer placements. All 251 new spans use the same
offsets in the compiler output and the image. Their eight DATA references
and twelve relative calls come from the object. The standalone renderer
and its manual pointer list have been retired.

The [gameplay frame](../src/fate/render_gameplay_frame.c) starts with
four and sixteen viewport targets in two adjacent switch tables. Both
jumps use a pre-scaled index, `jmp dword cs:[edi+disp32]`. The binder checks
20 table entries, both dispatch fields, 215 DATA references and 36 calls.
The [fixture](../tools/check_render_gameplay_frame.py) checks all 844 instructions
in 65 scenarios. It exercises the original code and the compiler output
at its original and an alternate address. It checks interpolated camera
coordinates, view assignment, weapon clipping and restoration, offscreen
tile locks, timed text and HUD call arguments with bounded callbacks.

Watcom 10.5 compiles the same file five ways. The camera pass preserves
the zoom spill, the selection pass supplies the player and clipping loops,
and the overlay pass keeps the longer conditional branches. The viewport
pass supplies all 20 table slots and 24 of the 25 viewport branches.
The grid check supplies the unsigned branch that skips the quarter-screen
calculations. Both placed dispatches use EDI. The grid check uses ESI in
its private dispatches.

The [layout](../tools/frame_layout.py) fills the gaps between earlier C
placements. The fixture runs all five complete objects at two addresses
and checks their 119 placements, 20 absolute DATA references, two CODE
references and three calls. It also checks the two tables in every object
and all 20 CODE references in the linked tables.

The sixteenth module, [world sprite projection](../src/engine/world_sprite.c),
has 582 DATA references and 15 relative transfers. The last transfer
jumps to a shared six-register return. Six indexed accesses use negative
DATA addends. Both the operands and relocation targets use 32-bit sums.

The [fixture](../tools/check_world_sprite.py) compares 133 scenes
against the original, with a second placement of the 10.0a output.
It checks 3,039 instructions through ordinary entry, including clipping,
occlusion and picking. It compares a fingerprint of callback arguments,
column buffers, selected objects and texture coordinates. The three
inline clears always receive aligned 16-bit columns. Separate tests
with odd sizes and unaligned buffers exercise the other 12 instructions
and check the bytes on both sides of each write.

The bundled build runs the same tests on eleven complete 10.5
passes at `0x330000` and `0x340000`. The [layout](../tools/world_sprite_layout.py)
checks 390 placements against the image and both relocated copies.
The final 38 internal branches keep the compiler's own displacements.
The fixture checks 29 jumps to the frame release and nine to other
instruction boundaries. The outgoing jump has an OMF relative fixup
to the shared return. Three private builds reserve and release 208
bytes. Only their branches enter the image. The other eight and the
original executable use a 200-byte frame.

Two further 10.0a modules cover [sector scanning](../src/engine/sector_scan.c)
and [wall rendering](../src/engine/wall_bunch.c). Both builds compile
each as one complete function. The scanner's 112 absolute DATA
references and two relative exits come from its own object. Both exits
reach the 56-byte frame release in `present_regions` at `0x44764`, then
the six-register restore in `transmaskvline` at `0x4abbe`. The renderer
has 622 DATA references, 33 calls and one jump to the same register
restore after releasing its own 92-byte frame. The
[combined renderer](../experiments/conventional/README.md#linked-room-and-sprite-renderer)
reproduces these branches directly in C.

[Sector tests](../tools/check_sector_scan.py) exercise sprite filtering,
portal traversal and wall projection in 26 scenes. [Wall tests](../tools/check_wall_bunch.py)
exercise 58 scenes with controlled plane and raster callbacks. Both compare
the sequence of DATA writes against the reference and check the stack and
saved registers on exit. The object checks repeat at a second load address.
Ordinary calls reach 484 of 486 scanner instructions and 1,951 of 1,965
renderer instructions. Short buffer tests cover skipped byte and word
copies. Two isolated sky paths check the negations guarded by a flip bit
that ordinary sky setup clears.

The nineteenth 10.0a module and the bundled compiler each produce the 2,966 bytes of
[vertical collision](../src/engine/vertical_range.c). Its 37 DATA
references, three calls and final jump to the shared register restore
come from symbolic fixups. The [fixture](../tools/check_vertical_range.py)
executes all 846 instructions in 133 cases. It checks the search queue,
slope queries, wall-sprite endpoints, one-sided floor sprites, height
limits, hit indices and stack. The reference executes the shared return.
The generated object must reach that return with the correct saved
registers and caller address from either placement.

The twentieth 10.0a module and the default build compile [movement and collision lines](../src/engine/clip_lines.c)
together. The [object check](../tools/check_clip_lines.py) compares all
4,814 unlinked bytes and the ordered symbolic records for 125 data references
and 26 calls with the historical object. The first call resolves to the
second function at both placements. Both use the same register restore
and return. The compiler now generates that sequence without an explicit
stack release.

At both placements the [sliding tests](../tools/check_clip_slide.py)
cover 271 instructions in 46 cases, including opposing walls, a zero-length
line, three successive hits, sector fallback and slopes. Collision-line
tests cover all 1,105 instructions in 218 cases. A further case runs
the pair together in an empty sector and checks the queue on return.

The twenty-first 10.0a module builds [wall separation](../src/engine/wall_push.c)
from the same source as the bundled compiler. Both use the packed
[geometry declarations](../src/engine/bgeom.h). Sector scanning, movement,
vertical collision and tagged search use that header and the shared
[sprite declarations](../src/engine/bsprite.h). The optional stage checks
each reviewed header with line endings normalized before copying it.
The build report records each exact file digest. A change to
the staged inputs invalidates the report. Any additional includes require
review, including how to measure inline helpers in headers.
The [object and execution checks](../tools/check_pushmove.py) compare the
first 995 unlinked bytes and 28 symbolic records to ENGINE.OBJ. The separate
module has a final external reference for the shared return. Its bound
target and all 999 linked bytes match. At two placements the tests use the
linked helpers and cover all 291 instructions, including clamping to each
endpoint of a portal and stopping at the push limit. Six additional cases
check the portal frame at the original address.

The twenty-second module and the bundled build compile the same
[packet reader](../src/fate/receive_packets.c). One 916-byte function
replaces 18 C sections from seven objects. Its OMF records provide 65 data references and
four calls. A [second placement](../tools/check_game_receive_packets.py)
at 0x70000 exercises all 244 instructions in 104 cases, including checksum
ring wrap, text delays and adjustments to the last tick.

Both the bundled build and the twenty-third 10.0a module compile the
[two wall scans](../src/engine/wall_columns.c)
in one object. The masked scan makes six jumps into the opaque scan,
four to its epilogue and two to the timer call. Keeping both functions
together lets Watcom share the return and its stack cleanup. The
[wall tests](../tools/check_wall_columns.py) cover all 1,689 instructions
at the original address and again at 0x330000 in 98 cases.

The twenty-fourth module builds [planar EGA text](../src/engine/print_text_16.c).
It covers all 690 bytes with three DATA fields and one external jump
to the six-byte return in `wallscan_`. The [controller tests](../tools/check_draw_ega_text.py)
run 44 cases each at 0x55e2c and 0x330000. They check both font sizes,
all eight horizontal alignments, transparent and opaque backgrounds,
port events, latch reads, video writes, saved registers and stack cleanup.
The bundled [compiler-specific version](../src/engine/print_text_16.c)
remains in the default build. Its split-row entry and loop test are
local labels. Watcom resolves both branches within the object. The
fixture checks the four OMF fields, pinned bytes and LE relocations
before replaying the cases at both addresses.

The twenty-fifth module uses [the display source](../src/engine/setgamemode_display.c)
for the eight-entry mode table and the entire 834-byte `setgamemode`
function. The 10.0a object replaces 29 bundled instruction ranges
and one switch table from three objects. Its [fixture](../tools/check_setgamemode_init.py) checks 74
DATA references, nine CODE references, 20 calls and 17 cases at each
of two load addresses. The bundled compiler builds the same source
for the common setup and palette loop. Both builds take the video
diagnostics from [a standalone C unit](../src/engine/video_messages.c).

The [polygon clipper](../src/engine/clip_automap_polygon.c) keeps the
earlier C sections. The normal C return generates the 88-byte frame release.
The second compile with `CLIP_SHARED_RETURN` contributes just the external
jump to the five pops and return in `ceilspritescan`. Its explicit frame
release is outside that placement. Both Watcom versions emit the same CODE
and fixups in each configuration. Both builds use 10.5 for these two objects.

The [clipper fixture](../tools/check_clip_polygon.py) checks all 196 DATA
sites in each object. It compares complete calls at three addresses, including
the order of writes, preserved registers, final flags, linked outputs and
stack depth. Of 906 instructions, 890 execute in 35 calls to the reference.
Boundary endpoints agree on one coordinate, so 16 conditional negations
cannot run on valid cuts. The independent stitching cases exercise all 16
by supplying points on different coordinates at the pair loops.

Both builds use the bundled compiler for [startup actor initialization](../src/fate/initialize_board_actors.c).
Watcom 10.5 and 10.0a emit identical unbound CODE and 2,579 DATA fixups
with `/4r /s /or /bt=dos`. The [whole-function test](../tools/check_initialize_board_actors.py)
checks every loader site, executes all 7,441 instructions at two addresses
and compares the order, width and value of all 3,079 writes. Three initial
memory patterns exercise the skipped fields and the 24-byte stack frame.
The old actor objects are compiled for regression tests only.

The [board update](../src/fate/tagcode.c) compiles to identical CODE and
274 fixups under both versions. Both builds use the bundled compiler for
this unit. The [fixture](../tools/check_tagcode.py) checks 253 DATA
fields and 21 relative calls across the full object, then checks the
[101 new placements](../tools/board_update_layout.py) and their 28 LE
pointers separately. It executes all 871 instructions at the original
and an alternate address across 32 cases. These include warp and
platform movement during the same tick, a door reversing on first contact
and backing off on the second, and a train leaving each end of its route.

Both builds use the same LE packer and must match byte for byte. The second executable,
objects and `report.json` live in `work/restoration-build/wat100a/`.
Add `--reference <original.exe>` to compare directly to the pinned original.

After the [marker audit](RECONSTRUCTION.md#inline-assembly-audit), calculate
the second build's totals with the same marker report. The inventory checks
the full validation record, source and object hashes, exact placement and
relocations before assigning the replacement ranges.

```powershell
python tools/component_inventory.py work/restoration-build --markers work/inline-final.json --watcom100a --output work/measured-100a.json
```

## Running the result

Copy the demo directory, then replace `FATE.EXE` in that copy with the rebuilt
executable. Keep the demo's assets alongside it. In DOSBox, mount the copy and
start the map using the demo's documented `FATE mapname` syntax.

```text
mount c "C:\path\to\Fate demo copy"
c:
FATE START
```

Gameplay observations are in [GAMEPLAY.md](GAMEPLAY.md). Skip smoke runs for the current restoration goal.

## Verification tools

The explicit `--full` build writes and checks `work/ci-build/c.json` and
`work/ci-build/assembly.json` against the checked-in CODE inventories. It checks
the Watcom bytes and LE pointer sites and targets against the hash-verified
executable, so these checks run from a fresh checkout.

After building, use the commands below with a separate copy of the original
demo to compare directly and regenerate the C, assembly, DATA, and font reports. Run the commands
in the same PowerShell session if you plan to reproduce the
[START gameplay reports](GAMEPLAY.md#reproducing-the-door-and-barrel-reports).
The DATA and gameplay checks use Unicorn 2.1.4, and the gameplay checks also
use Capstone 5.0.9.

```powershell
$demo = 'C:/path/to/Fate demo'
$original = Join-Path $demo FATE.EXE
$build = 'work/ci-build'
$env:PYTHONPATH = '<dependency-cache-directory>'
python tools/compare_exe.py $original "$build/FATE.EXE"
python tools/verify_c_suite.py $original $build --output "$build/c.json"
python tools/verify_assembly_suite.py $original "$build/asm" "$build/c.json" --output "$build/assembly.json"
python tools/verify_initialized_suite.py $original $build "$build/asm" --output "$build/data.json"
python tools/graphics_font_dependency.py $original tools/inputs/watcom/lib386/dos/GRAPH.LIB --output "$build/fonts.json"
```

### Comparing initialized Watcom objects

The [OMF identity check](../tools/omf_identity.py) keeps the original object
hash for provenance. Its reproducible digest excludes source times and
accounts for one WCC386 batching difference. Compiling `setupdat` alone
emits one EXTDEF after two PUBDEF32 records. In a clean build the compiler
can emit the first external name before those records, then the other 12
afterwards. The extra record adds four bytes. Both objects have the same
85 publics, 1,528 initialized bytes and 13 fixups.

The comparison validates the split records and reads each complete name
and type index. It groups adjacent external definitions across PUBDEF32
records only, preserving both sequences and all other records. Data and
fixups end the group. The linker always receives the original file.

## GitHub Actions

To run the Python unit tests by themselves after installing the pinned wheels:

```powershell
$env:PYTHONPATH = "tools;<dependency-cache-directory>"
python -m unittest discover -s tools/tests -q
```

The [build workflow](../.github/workflows/build.yml) always checks the bundled
inputs and verifies the freshly rebuilt executable against the pinned size and
SHA-256. Source/documentation-only pushes use exact mode. Tooling/configuration
changes, first pushes, and manual workflow runs use `--full`, adding Python tests,
compiler regressions, C/assembly inventories, and behavioral fixtures.
Neither mode runs game smoke implicitly.
