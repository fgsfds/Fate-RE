# Conventional subsystem build

The `all` target uses WMAKE to build five complete C objects and link
three DOS/4G images. A separate [editor target](#linked-map-editor)
links seven consecutive functions from one archive member. The
[palette target](#linked-palette-and-input) links 21 functions across four
archive members with either of two runtimes. The [slope trial](#linked-slope-renderer)
links the entire sloped-plane renderer with three source-built peers. The
[startup target](#startup-and-gameplay-archive) links the first fourteen
complete game objects in demo order using the game's own main. The
[front-end target](#linked-presentation-sound-and-settings) links the
continuous block from interpolation through video settings. The
[PCM target](#linked-pcm-mixer) links two complete mixer modules. The
[HMI target](#linked-hmi-drivers-and-timers) links the resident timer,
driver and sample modules with their initialized storage. The
[defaults target](#linked-board-and-sequence-initializers) links the board
actor and object sequence initializers with the crusher and animation code. The
[updates target](#linked-board-updates) connects inventory, weapon and sprite
updates to tag dispatch, crushers, interpolation and engine helpers. The
[strings target](#linked-strings-and-memory) links string and memory
functions without a runtime library. The
[streams target](#linked-stream-and-dos-file-services) connects the stream
allocator, file and console calls, error handling and descriptor tables. The
[collision target](#linked-movement-and-collision-queries) links movement,
height queries and collision detection from two archives. The
[paths target](#linked-board-paths) links all 25 board paths and their
navigation data. The
[geometry target](#linked-wall-and-slope-geometry) joins wall projection
and slope rendering in demo order. The
[render target](#linked-room-and-sprite-renderer) adds the room, wall
and sprite passes, the mirror return and the complete TASM rasterizer. The
[multiplayer target](#linked-multiplayer-gameplay) links the input and
gameplay loops to the network archive. The
[exact game build](../../docs/EXACT-BUILD.md) remains the default.

**Do not run these small images.** They test symbol resolution. The callers
and storage are test support. Some targets also supply temporary shared exits.

## Build on Windows

Supply a Watcom 10.5 installation with the matching DOS tools, linker
configuration, stub and math library. The [stage script](build.ps1)
checks every external file by SHA-256. Set `$watcom` to the directory
containing `BINW` and `LIB386`. Run from the checkout root with no other
DOSBox process active.

```powershell
$watcom = 'C:\WATCOM'
$a = .\experiments\conventional\build.ps1 -Watcom $watcom
$b = .\experiments\conventional\build.ps1 -Watcom $watcom
```

Each call creates a fresh `work/wmake-<id>/`, copies only the named inputs
and tools and starts one hidden DOSBox session. It waits for exit and
checks the status, a fresh completion marker, diagnostics and outputs.
The stage has no Python interpreter, reference executable, extracted
game objects, address lists, custom packer or post-link step. The PowerShell
wrapper supplies the DOS environment and explicit 8.3 filename mapping.
All compile, assemble, library and link commands live in the
[makefile](makefile) and its response files.

The default target is `all`. Use `-Target game` to build just the
interpolation objects or `-Target engine` to build just the engine library.
`-Target direct`, `-Target archive` and `-Target replay` link one image each.
Inspect `build.log` in the printed directory and `trial.map` next to each
`trial.exe`. Only `all` builds the three variants for the comparison below.

## Verify after linking

The optional [verifier](verify.py) uses Python 3.12 and matching-decomp
2.5.169 or later. Set `$rekit` to that plugin's `scripts/rekit.py`.
The first command needs no demo. The second also compares each restored
object to a user-supplied, digest-checked copy of the released executable.

```powershell
python experiments/conventional/verify.py $a $rekit --repeat $b
python experiments/conventional/verify.py $a $rekit --reference work/reference.exe
```

The verifier checks raw image digests, native LE records, physical archive
members, map-selected providers, positions and OMF bindings. It rejects
missing or ambiguous placements and linker warnings. The optional demo
comparison checks whole CODE segments at inferred positions. Neither
trial image is a candidate for whole-game equality.

## Controlled results

The [simulation](../../src/fate/interpolation.c), [drawing](../../src/fate/interpolation_draw.c),
[square root](../../src/engine/ksqrt.c), [random generator](../../src/engine/krand.c)
and [slope](../../src/engine/slope_height.c) objects provide 1,226 matching
CODE bytes in ten functions. All 67 absolute references and five shared
return jumps match in the demo and resolve through the trial maps.
The 1,226 bytes already count in the restoration inventory. No test
support, CRT code or archive packaging earns additional source credit.

Each image is 16,989 bytes. The LE header starts at 11,392. There are
two objects, two pages and 117 native relocation records at 117 sites.
The first two game objects begin at CODE offsets 16 and 216.

| Trial | Engine input and resulting CODE offsets | Executable SHA-256 |
| --- | --- | --- |
| [Direct](direct.rsp) | Explicit demo-relative order, `ksqrt` 482, `krand` 536, `slphgt` 556 | `39aa776cb1b6b2be496f650c3299289cdbed5e42632571b40448b59631f6ccce` |
| [Archive](archive.rsp) | WLINK selects `krand` 482, `ksqrt` 502, `slphgt` 556 | `b42a128632cd51e4c1169e965951c5a0b83aee4d815459a5d00693846283c4dc` |
| [Replay](replay.rsp) | Explicit objects in the archive map's order | Same as archive |

WLIB 10.5 wrote the [member list](engine.lst) in reverse physical order,
`slphgt`, `krand`, `ksqrt`. Repeated archives differed in WLIB time comments
and their checksums. `lib-diff` reports these as `wlib_stamp_changes` and
correctly fails strict archive equality. The selected library members and
repeated executables were stable.

All responses use the same output basename in different directories.
Initially `archive.exe` and `replay.exe` had identical loaded pages and
relocation bindings but differed at 882 file bytes. Their resident module
names differed by one character in length. The first differing field was
the LE loader section size at file offset 0x2cb8. Holding `trial.exe`
constant made the archive and replay byte-identical.

## Incremental checks

WCC386 copies DOS file times into its OMF dependency comments.
Two copies of the movement sources produced identical CODE and fixups
but different timestamps in all five dependency records. The staging
script now sets the `.c` and `.h` copies to noon local time on
2000-01-01. This is a reproducibility setting. The checkout and compiler
outputs keep their own times. Incremental edits in the stage still
trigger WMAKE normally.

After a clean build, advancing just `slpsqrt.h` in the same DOS stage
rebuilt `slphgt.obj` and `state.obj`, regenerated `engine.lib` and relinked
all three images. The other six objects stayed untouched. Each image
retained the clean hash above. In the separate `native` stage, advancing
`bufbyte.h` rebuilt `engunit.obj` and `native.lib`.

Each changed object differed only in the named header's four-byte
timestamp and the checksum of its OMF `80 E9` dependency comment.
The affected library members also changed their WLIB time comment.
Matching-decomp 2.5.176 reports both with `watcom_dependency_changes`.
Compare full objects with `diff --extract`, including the BSS-only
`state.obj`. Use `lib-diff` for libraries. These comparisons still report
unequal payloads. Compare the linked images separately.

## Compiler-generated shared returns

The stage checks DOS name collisions and every quoted local include
in the copied C and header files before starting DOSBox. For `native`,
`movement` and `walls` it also checks that the WMAKE prerequisites for the combined
object list the exact set of staged sources. A new include needs an explicit DOS name and a
prerequisite even if the normal restoration build already copies it.

The independent `native` target compiles [one engine unit](engunit.c)
under `/4r /s /or /bt=dos` and places it in `native.lib`. Only WMAKE,
WCC386 with W32RUN and WLIB enter this DOS tool stage. No linker,
libraries, harness, exit stubs or other build artifacts are inputs.
This target tests compiler behavior before linking. Run the optional
[object verifier](check_unit.py) with matching-decomp 2.5.191 or later.

```powershell
$c = .\experiments\conventional\build.ps1 -Watcom $watcom -Target native
$d = .\experiments\conventional\build.ps1 -Watcom $watcom -Target native
python experiments/conventional/check_unit.py $c $rekit --repeat $d
```

Add `--controls <exact-build-dir>` to compare the fourteen accepted split
objects, or `--historical <path-to-ENGINE.OBJ>` to confirm the shared
returns in the [pinned comparison object](../../docs/BINARY-DEPENDENCIES.md#direct-use-of-build-objects).
Add `--reference work/reference.exe` with the project Python dependencies
to run ten wall-ordering cases at both 0x45313 and 0x330000. The cases use
the new object's five register saves, geometry and compiled shared return.
All three checks can run together after compilation. The verifier checks the
archive member, public order, CODE digest and ordered symbolic fixups.
It also decodes jumps and checks public offsets inside the WLIB member.
A control archive with only a renamed public passed the segment and
fixup comparisons but failed this layout check.
Only differences within the new relative return operands are allowed
when comparing split controls. The historical comparison checks the
eleven functions using these exits and allows the known two differing
bytes of the tile reader's debug string reference.

WCC386 emitted 15,718 CODE bytes in 21 functions. All 917 absolute and
108 relative fixups stayed in order. Six branches between functions were
already local to the split objects. Compiling the sources together turned
another 17 external jumps into local ones, with no additional CODE bytes.

| Caller | Jumps | Shared cleanup |
| --- | ---: | --- |
| `loadtile` and `load_art_files` | 5 | `transmaskvline_+0x196` |
| `readpixel16` | 1 | `transmaskvline_+0x197` |
| `wallfront` and `screencapture` | 2 | `ceilspritescan_+0xd6` |
| `drawmaskwall` and `fillpolygon` | 2 | `transmaskvline_+0x196` |
| `pushmove` | 1 | `copytilepiece_+0x14a` |
| `rotatepoint` | 1 | `clipinsideboxline_+0xd8` |
| `initialize_color_lookup` | 1 | `allocatepermanenttile_+0xb0` |
| `getclosestcol` | 2 | `ceilscan_+0x64f` |
| `setbrightness` | 2 | `ceilspritescan_+0xd3` |

[Wall ordering](../../src/engine/wallfront.c) now starts the group.
A normal C return generates the original five saves and 40-byte stack
release. In the combined unit the jump at offset 527 reaches the last
six bytes of `ceilspritescan` at 10,318. The original `ENGINE.OBJ`
reaches the same return with more code in between. Compiling only `wallfront`
followed by the ceiling scan puts the return in `wallfront`. Separate named
CODE segments produce a private return for each function.

The single-object `--x86-32-returns` check identifies 22 shared returns.
The full instruction decode also finds a conditional branch from
`florscan` to a timer call in `ceilscan`. The verifier checks it separately.

`drawmaskwall` releases its 20 local bytes and uses the same
six-register return as `transmaskvline2`. At the end of this unit
`fillpolygon` releases 88 local bytes and jumps to that same return.
The compiler generates both steps from an ordinary return. Including all of `viewfill.h` at this
point introduced a prototype for `koutp` before `ceilspritehline`.
Watcom changed the three VGA mask sequences, shortening that function
by nine bytes. The [byte fill header](../../src/engine/bufbyte.h)
keeps the port declarations out of this translation unit.

With `copytilepiece` before `pushmove`, an ordinary C return releases
64 local bytes and jumps to the three register restores and `ret 16` in
the tile copier. The return starts at offset 330 in both objects. The
[verifier](check_unit.py) also checks the split object's external target,
`finish_wall_push_`. A changed target fails even when CODE is unchanged.

The PCX encoder jumps forward. The other fifteen jumps go backward.
`FATE_ENGINE_UNIT` selects ordinary returns in this trial. WCC386
generates the shared cleanups. The rotation exit releases 12 local
bytes and three saved registers before `ret 12` discards the stack
arguments. Keep the capture port helper separate
from the historical unprototyped ceiling helper. Giving the latter a
typed prototype shortened the ceiling span by nine bytes. The brightness
loop also needs its shift and byte indexing expressed separately.

Two clean stages produced identical loose objects. The CODE digest was
`a26dd5de3625be4540b99d6fdccd7bcb64ea12a8cdb0c5afb6dc37eb79d6cf38`.
Missing intervening functions still change branch distances. The original
public following `transmaskvline2_` also has a 32-byte switch table before
its entry. Its eight CODE pointers target `initengine_`. Keep them outside
the preceding 1,129-byte routine. The next step is to recover the missing
sources in order. This experiment earns no additional restoration credit.

### Movement and height queries

The `movement` target compiles [one ordered unit](../../src/engine/movement_unit.c) and
archives it as `movement.lib`. It uses the bundled WCC386 10.5 by
default. Pass `-Watcom100a` for the second compiler. WMAKE and WLIB
stay at 10.5. The commands below use both versions.

```powershell
$old = 'C:\WATCOM100A'
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target movement
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target movement -Watcom100a $old
python experiments/conventional/check_unit.py $a $rekit --movement --repeat $b
```

The two compilers produced identical `moveunit.obj` files with SHA-256
`b0ebcb954450aad774d70def6a6a95d5e924cc550432e02199dc46560fc73e94`.
WLIB still records the member timestamp. The object has 10,309 CODE
bytes, 235 absolute DATA references and 43 relative calls.

Use `--controls <exact-build-dir>` to compare six split objects and
`--historical <ENGINE.OBJ>` to check the destination and restore bytes
for every external exit that becomes local in the group. The compiler
already shares the `getcliplines` return with `clipmove` in the split
controls. `getzrange` and `preparemirror` use this same `ret 24` at
`clipmove`+867. `cansee` and `pushmove` use `ret 16` at `copytilepiece`+330.

### Linked movement and collision queries

The `collide` target links `movement.lib` and ten more whole objects from
`collide.lib`. Use the 10.5 WMAKE, WLIB and WASM tools with the 10.0a DOS
compiler, linker, DOS/4G stub and runtime. All eleven engine members use
`/4r /s /or /bt=dos`. The compiler builds the full [hitscan unit](../../src/engine/hitscan.c)
without the masks-only definition used by the default 10.5 build.

```powershell
$old = 'C:\WATCOM100A'
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target collide -Watcom100a $old
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target collide -Watcom100a $old
python experiments/conventional/check_collide.py $a $rekit --repeat $b --reference work/reference.exe
```

Pass `--controls <exact-build-dir>` to also compare all loose objects.
Build the optional 10.0a profile there first for `wat100a/hit100.obj`.
The [verifier](check_collide.py) checks the movement unit against its
split controls, including the shared return described above. It locates
the other ten members independently in the demo and the trial.

| Member | CODE bytes | DATA references | Relative branches |
| --- | ---: | ---: | ---: |
| `moveunit` | 10,309 | 235 | 43 |
| `raytrace` | 520 | 5 | 0 |
| `keepaway` | 167 | 4 | 1 |
| `inside` | 189 | 6 | 0 |
| `slphgt` | 823 | 33 | 5 |
| `hit100` | 6,413 | 58 | 6 |
| `clipadd` | 65 | 7 | 0 |
| `clipline` | 225 | 0 | 0 |
| `clbox` | 235 | 2 | 0 |
| `updsect` | 184 | 5 | 3 |
| `getangle` | 236 | 2 | 0 |
| **Total** | **19,366** | **357** | **58** |

The [caller](mvhost.c) supplies 37 state symbols and a link-only tile
loader. All 33 `clipsectorlist` references in movement and hitscan
use one array. [Two slope exits](returns.asm) and [one keepaway exit](keepret.asm)
stand in for returns in `inside`, `drawline256` and `ceilscan`. WLINK
generated 408 LE records for 407 distinct sites. Both clean builds
produced a 39,517-byte executable with SHA-256
`45f5d2f0e3af1965020969bbd098de094b4d40e289298a0e1a3c5c365531f46d`.
The eleven archive members differed only in their timestamps. The
first 10,832 bytes match the demo. This trial is for linking only.

### Watcom 10.0a walls and EGA text

For `walls`, supply a DOS Watcom 10.0a compiler directory alongside
the Watcom 10.5 tools. The stage checks WCC386, W32RUN and DOS4GW
against the [same pins](../../tools/data/watcom100a-compiler.json) as
the optional exact build. The 10.5 installation supplies WMAKE and WLIB.
The compiler uses `/4r /s /or /bt=dos`. This target produces an object
and library only.

```powershell
$old = 'C:\WATCOM100A'
$w = .\experiments\conventional\build.ps1 -Watcom $watcom -Target walls -Watcom100a $old
$x = .\experiments\conventional\build.ps1 -Watcom $watcom -Target walls -Watcom100a $old
python experiments/conventional/check_unit.py $w $rekit --walls --repeat $x
```

To compare the two accepted compiler outputs, add
`--controls work/restoration-build/wat100a` using the directory from the
optional exact build. Add `--historical <path-to-ENGINE.OBJ>` to check
the original `printext16_` jump independently. Neither input is staged.

Two clean [wall units](wallunit.c) produced identical `wallunit.obj`
files. Their `walls.lib` members retain 6,909 CODE bytes, 371 absolute
references and 45 relative calls. The opaque wall starts at zero, the
masked wall at 3,082 and EGA text at 6,219. The six jumps from the
masked wall stay local. A normal C return in EGA text lets WCC386
release 44 bytes and jump to `wallscan_`+3076, where three pops and
`ret 8` finish the call. Only two operand bytes differ from the historical
EGA function because intervening routines are absent. No stack adjustment
helper or external return remains in the combined object.

## Linked map editor

Use the bundled compiler or pass `-Watcom100a work/historical-kit`
to both commands for the older compiler. WMAKE, WLIB, WLINK, WSTUB
and the selected CLIB3R members use the 10.5 trial configuration. Each run starts a separate hidden
DOSBox process and waits for it to exit.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target editor
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target editor
python experiments/conventional/check_unit.py $a $rekit --editor --repeat $b
```

The optional verifier uses matching-decomp 2.5.177 or newer and Capstone.
Add `--controls work/exact` with the path to your own exact build directory
to compare all eight functions with `editor16.obj`. Add
`--historical <path-to-ENGINE.OBJ>` to check the complete historical
sequence or `--reference work/reference.exe` to locate the archive member
and check all of its fixups in the demo. None of those files enters WMAKE.

The [driver](edhost.c) requests `draw2dscreen_` from `editor.lib`.
It supplies test storage and an empty timer callback. Do not run it.
[WLINK](editor.rsp) selects the [editor unit](../../src/engine/editor_group.c) at CODE
offset 54. Its eight functions occupy 6,596 consecutive bytes. The
three-byte BIOS interrupt and return recur elsewhere in the demo.
Checking the whole group identifies this copy by its neighbours.

| Function | Member offset | Bytes |
| --- | ---: | ---: |
| `printscreeninterrupt_` | 0 | 3 |
| `drawline256_` | 3 | 1,123 |
| `drawline16_` | 1,126 | 1,225 |
| `qsetmode640350_` | 2,351 | 143 |
| `qsetmode640480_` | 2,494 | 252 |
| `clear2dscreen_` | 2,746 | 98 |
| `draw2dgrid_` | 2,844 | 675 |
| `draw2dscreen_` | 3,519 | 3,077 |

The line, grid and map routines all jump to `drawline256_`+1117.
WCC386 generated the three jumps with their exact original distances.
The eight bodies, 124 absolute fields and 19 relative calls agree with
the historical object and match the demo at `0x54468` after binding.
The bundled 10.5 compiler matches all eight functions with explicit
long promotions on selected word tests in the map renderer.

Clean runs reproduced both loose objects and `editor.exe`. The
21,597-byte image has three pages, two objects, 175 native LE records
at 175 sites and SHA-256
`346dcd142608145a6067a9ab6b77ff99ab8bf00dc3d2bc6f5bee4e0dbdd8fa2a`.
The only archive differences observed were the WLIB member time and
its checksum. The verifier compares CODE and ordered fixups in addition
to checking the selected providers and the linked file.

The archive uses Build's original inline planar pixel operations.
The exact build verifies the complete object and keeps the existing
C primitives at their original instruction boundaries.

## Linked palette and input

The `palette` target compiles the palette fades, presentation input, VGA
output and Build mouse reader from the same sources as the exact build.
The [caller](palhost.c) supplies storage and requests one palette reset.
[WLINK](palette.rsp) gets the rest by demand from `palette.lib` and DOS
`CLIB3R.LIB`. This target uses no assembly exit substitutes. The VGA loop
and mouse driver interrupts remain inline in the restored sources.

Use `-Watcom $watcom` alone for the 10.5 control. For the older trial,
point `$legacy` at a matching 10.0a installation containing `BIN`, `BINB`
and `LIB386`. WMAKE and WLIB stay at 10.5. This target switches WCC386,
WLINK 10.0, the linker configuration, stub and runtime together. The
stage script checks each input by digest. The wrapper stages DOS names
for long includes and checks each object's transitive dependencies against
its makefile rule. Only `vgapal.obj` and the caller use `/os` here.

```powershell
$legacy = 'C:\WAT100A'
$old = .\experiments\conventional\build.ps1 -Watcom $watcom -Target palette -Watcom100a $legacy
$again = .\experiments\conventional\build.ps1 -Watcom $watcom -Target palette -Watcom100a $legacy
$new = .\experiments\conventional\build.ps1 -Watcom $watcom -Target palette
```

Run the optional [verifier](check_palette.py) after linking with
matching-decomp 2.5.185 or later. Use `--controls` with a completed
exact build directory to compare each loose object. The demo and exact
build outputs are optional verification inputs.

```powershell
python experiments/conventional/check_palette.py $old $rekit --repeat $again
python experiments/conventional/check_palette.py $old $rekit --reference work/reference.exe --controls work/exact
python experiments/conventional/check_palette.py $new $rekit --reference work/reference.exe
```

| Member in physical order | Public functions | CODE bytes | Absolute fields | Relative fields |
| --- | ---: | ---: | ---: | ---: |
| `mouse` | 2 | 90 | 2 | 0 |
| `vgapal` | 2 | 50 | 0 | 0 |
| `palfade` | 15 | 1,605 | 91 | 17 |
| `presinp` | 2 | 191 | 14 | 3 |
| Total | 21 | 1,936 | 107 | 20 |

WLINK places the four units in the order `palfade`, `presinp`, `vgapal`,
`mouse`. Both profiles reproduce the released CODE segments with their
OMF bindings. The separate 51-byte caller and twelve runtime members
are excluded from the table. The verifier checks the provider list
and tests complete `_TEXT` placements for `cstrt386`, `memmove` and
`__stos` independently.

| Linker | LE header offset | File bytes | SHA-256 |
| --- | ---: | ---: | --- |
| 10.0 | 10,832 | 16,477 | `e1738a7fe6b5988fec2a0be2d9da18ab08abaf5e0e4a17588eb2b42e4725e524` |
| 10.5 | 11,392 | 16,989 | `bfa19ad9f07971bf791ac9bcb192d2f834fb19a7db8cb508f62ad3b45b8e4034` |

Both trials produced two objects, two pages and 161 native LE records at
161 sites. Repeated clean builds of each profile had identical loose
objects and executables. WLIB timestamps and their checksums varied.
The verifier reports the strict archive comparison separately and
rejects any unexplained difference. See the
[historical controls](../../docs/HISTORICAL-LINKING.md#palette-link-and-dos-prefix)
for the runtime and stub evidence.

## Linked slope renderer

The `slopes` target builds [grouscan.c](../../src/engine/grouscan.c) as one translation
unit. It also compiles the same height queries, tile animation and palette
lookup as the exact build. WMAKE uses the shared C flags for all four
members. Only the [driver](slhost.c) uses `/os`. The [response file](slopes.rsp)
requests the driver, the existing [WASM returns](returns.asm) and
`slopes.lib`. The driver provides storage and four temporary hooks for the
timer, tile loading, column setup and column drawing. The resulting image
is only for link checks.

Use the same two kits as the palette trial. WMAKE, WASM and WLIB stay
at 10.5 for both. Pass the optional reference, October 1995 engine object
and exact objects only to the [post-link verifier](check_slopes.py).
The basic checks need just a stage and matching-decomp 2.5.185 or later.

```powershell
$old = .\experiments\conventional\build.ps1 -Watcom $watcom -Target slopes -Watcom100a $legacy
$again = .\experiments\conventional\build.ps1 -Watcom $watcom -Target slopes -Watcom100a $legacy
$new = .\experiments\conventional\build.ps1 -Watcom $watcom -Target slopes
python experiments/conventional/check_slopes.py $old $rekit --repeat $again
python experiments/conventional/check_slopes.py $new $rekit --reference work/reference.exe --historical $engineObj --controls work/exact
```

| Member in physical order | Public functions | CODE bytes | Absolute fields | Relative fields |
| --- | ---: | ---: | ---: | ---: |
| `slphgt` | 3 | 823 | 33 | 5 |
| `animate` | 1 | 139 | 4 | 0 |
| `pallook` | 1 | 46 | 1 | 0 |
| `grouscan` | 1 | 3,295 | 249 | 9 |

WLINK requests `grouscan` first, then `slphgt`, `animate` and `pallook`.
Both maps support six placements, 13 CODE publics and 67 referenced
names. All 4,303 bytes and 301 fields place in the demo as complete
objects. The square-root reads bind to one table. The two palette calls
resolve to the same function.

Both compilers produced identical loose objects. Each toolchain reproduced
its own executable with 337 native LE records at 337 sites across three
pages. The older build also matches the entire 10,832-byte demo prefix
before LE. In each pair of runs the four WLIB member timestamps changed.
The [shared checks](check_library.py) retain the strict library comparison
result and reject any unexplained change.

The [source comparison](../../docs/BUILD-SOURCE-REFERENCES.md#whole-slope-renderer)
explains the four visibility differences. The exact build uses the same
source for 34 control-flow ranges while keeping the earlier C placements.
The conventional build links the entire object.

## Startup and gameplay archive

`gamecore` compiles the startup callback and main, level saves and restores,
sprite processing, proximity and distance tests, the status panel, the
counted effect, melee, blast, events, record lookups and template creation.
It ends before the mouse-held sprite update, which still uses several
compiler contexts. The result is an independently buildable WLIB archive.
The `startup` target links that archive with Build's `ksqrt`, the initialized
sprite templates, a link-only host and Watcom's startup and libraries.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target gamecore
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target gamecore
python experiments/conventional/check_gamecore.py $a $rekit --repeat $b
python experiments/conventional/check_gamecore.py $a $rekit --reference work/reference.exe
```

Add `-Watcom100a work/historical-kit` to both build commands to repeat
with WCC386 10.0a. WMAKE and WLIB remain at 10.5. The optional
`--controls work/exact` argument compares all twelve loose objects
with a completed exact build. Substitute the appropriate build directory.
Neither the controls nor the demo are used to build the archive.

The makefile lists prerequisites in physical order. WLIB prepends members,
so [the response file](gamecore.lst) lists them in reverse. The stage checks
the two lists and each source's include dependencies before starting DOSBox.
The default C rule uses `/4r /s /or /bt=dos`. Proximity and sprite sequences
use `/3r`, and the counted effect also uses `/oa`. The blast uses `/fpi87`.
The startup and sprite groups select DOS include names. Use `#pragma pack(1)`
followed by `#pragma pack()` in the shared sprite headers. The earlier push and
pop forms failed under 10.0a. Compile-time checks enforce the 31-, 44- and
12-byte structures.

Both compilers produced 18 publics and 4,497 contiguous CODE bytes with
376 equal ordered OMF fields. There are 265 absolute external fields,
102 relative fields and nine within the melee object. The last group
includes the eight jump-table pointers before its only public and the
reference back to the table. Each member has one demo placement. The
first starts at `0x10010`, the last ends just before `0x111a1` and no
address is passed to WMAKE. The range contains 4,463 compiler instruction
bytes, 32 table bytes and two bytes from the original `copybuf` helper.

The startup group now names ten restored providers, including the exit
callback registry, command-line parser, subsystem initialization, player
setup and intro. The 272 bytes and all 36 OMF field locations are unchanged.
The ten new names agree with uniquely placed globals in the corresponding
objects from the exact build. These providers still live outside the
archive. The startup fixture checks calls with recording stand-ins.

The counted effect calls `spawn_sprite_at_position_`. The creator calls
the engine's `insertsprite_` and writes through `_sprite`. The demo check
requires both calls between archive members to name the public at the
inferred destination. The insertion group lives outside this archive.
The exact build checks the creator and insertion group together against
the demo on both successful and failed allocations.

The [verifier](check_gamecore.py) compares the complete member CODE and
public layouts with the loose objects, then checks an aggregate digest
of ordered layouts, CODE hashes and typed fields. Its repeat check requires
identical loose objects and permits only explained WLIB timestamp changes.
Use matching-decomp 2.5.206 or newer for the batched `omf-layouts` comparison. For each
compiler, two clean stages produced identical loose objects. Each pair
of 20,480-byte libraries differed only in twelve WLIB timestamps.

### Native startup link

Use matching-decomp 2.5.206 or newer. Run the following in the repository
root after preparing the pinned Watcom kit. Add `-Watcom100a work/historical-kit`
to both build lines for the historical compiler and linker.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target startup
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target startup
python experiments/conventional/check_gamecore.py $a $rekit --startup --repeat $b --reference work/reference.exe --controls work/exact
python experiments/conventional/check_scope.py work/reference.exe
```

In [startup.rsp](startup.rsp), `file gamecore.lib` places every member in
archive order. Both linkers emit the CODE trap first, followed by the
twelve objects at their demo addresses and then `ksqrt.obj`. WLINK
resolves 102 relative fields and emits 274 native absolute LE sites
in the 4,497-byte region. The separate Build control already counts
`ksqrt` in the baseline. The verified range ends before that object.

The startup check reports a separate 16-byte vendor prefix. In both
libraries the `BEGTEXT` segment of `cstrt386` supplies the trap and its
padding at `0x10000`, with `___begtext` at offset 3 and no fixups.
The segment matches once in the demo and once in each linked image.
The WLINK map confirms its placement. The source total excludes this
prefix. The exact build still uses the NASM trap.

The [CRT text check](check_runtime_text.py) requires matching-decomp
2.5.226 or newer. It uses `omf-candidates --members` on the pinned
CLIB3R library after linking. Each listed member must place its complete
`_TEXT` once in each image, resolve the same external name groups and
pass the WLINK map check. Each digest covers ordered addresses, sizes
and member names. Rank refers to order within the selected subset.

| CLIB3R | Members checked by publics | Bytes | Absolute fields | Relative fields | External names | Changed ranks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10.0a | 63 of 394 | 12,076 | 194 | 204 | 119 | 62 |
| 10.5 | 26 of 544 | 3,315 | 57 | 29 | 39 | 24 |

Two additional 10.0a members require different evidence. The linker
omits `_edata` and `_end` from its public list. The 727-byte `cstrt386`
matches at each LE entry, with all 34 fields checked. Its four boundary
references agree with the trial map's BSS and the demo's known bounds.
Each stack starts on the next 16-byte boundary and spans 4 KiB.

The 18-byte `noefgfmt` error handler has no CODE public. Member 201
(`nomem`) gives the same apparent match as member 170 (`noefgfmt`).
Only the latter matches its complete 36-byte CONST message at the
referenced location in both images. The detailed map confirms both
segment positions. The 65 members together account for 12,821 vendor
CODE bytes and 128 external names in 126 groups. This figure describes
common code across the trial and demo. It includes ranges already
restored from source. Keep these measurements separate from both source
coverage and the libraries actually consumed by the exact build.

The [sprite object](../../src/fate/sprite_creation.c) contains five consecutive
functions in 595 bytes. It replaces three archive members. The record
lookups share the [31-byte template](../../src/fate/sprtmpl.h) with creation.
Both linkers resolve all 27 references to the trigger count, moving-sprite
count and template fields in [sprdefs.obj](../../src/fate/interaction_sprite_templates.c).
The [storage verifier](check_storage.py) checks all 22 publics and the
4,112-byte payload. Its offset in DATA is `0x100` with 10.5 and `0xb0` with
10.0a. The demo places it at `0x2bdc`.

The 167 external names resolve to 143 distinct targets. The response's
24 aliases reproduce all 18 groups of shared destinations in the demo.
For example, melee distance and the direct square root call share
`ksqrt_`, and both formatting helpers call Watcom's `sprintf_`. The
verifier checks each target's LE object, the shared names, intra-archive
calls and local melee pointers. It checks each placement against the map,
including the separate host, and compares the executable digest and LE
counts for each profile.

| WCC386 / WLINK | Runtime members | EXE bytes | All LE records | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| 10.5 / 10.5 | 98 | 47,012 | 596 | `179e276a47c22c0dbbaf5bceb248c9c4c267dc87b0a185af0c997295d4b2cd2c` |
| 10.0a / 10.0 | 87 | 41,018 | 524 | `393df5c78499cb0cd3ef1eef00e912f6232a0b9b39dbabb3d3fdd4e979b4e7db` |

Both profiles reproduced their own executable in two fresh stages.
The blast object's `/fpi87` requests `lib386/noemu387.lib`. Both kits
contain the same file pinned in [build.ps1](build.ps1). Omitting it
produced WLINK warning 1008 with an otherwise identical 10.5 executable.
The maps select `fchop` from MATH387R and all other runtime members from
CLIB3R, including `cstrt386`. No emulation library member enters this trial.

**Do not run this image.** [gchost.c](gchost.c) supplies provisional
storage and 33 stand-in callbacks. With `/os`, both compilers folded all
callbacks into a single return, causing unrelated names to alias.
Compiling the host alone with `/od` preserved all 33 addresses. Neither
the host nor the selected runtime receives source credit. Replacing the
host with real providers and matching the complete layout remain open.

## Provenance and open work

The bundled DOS WCC386 uses `/4r /s /or /bt=dos` for restored sources.
In `all` only the test caller uses `/os`. WASM 10.5 assembles the two temporary
symbolic returns. The linker resolves them in each trial without fixup
patches. The test assembler and exits do not establish the original
assembler or the owners of the shared epilogues.

[Common link options](common.rsp) select `system dos4g` through the
pinned `WLINK.LNK` and `WLSYSTEM.LNK`. WLINK uses the supplied `WSTUB.EXE`.
For `all` the bundled `CLIB3R.LIB` supplies ten members including `cstrt386` and
`cmain386`. The exact member list is checked by the verifier. WLINK 10.5
warned 1008 and still produced output when `MATH387R.LIB` was absent.
The clean trial stages it and `EMU387.LIB`. Neither supplies a selected
member in these maps.

The full game still needs its own source and data boundaries, startup,
shared returns, subsystem order, alignment and relocation stream.
See the [promotion criteria](../../docs/HISTORICAL-LINKING.md#default-build-acceptance).

## Linked PCM mixer

The `pcm` target uses Watcom 10.5. The host supplies the six mixer state
symbols and references both tables. WLIB archives the input and output
objects in demo order. WLINK [links the host and library](pcm.rsp) with
the DOS/4G runtime. Both tables and their routines are compiled directly
from the [input](../../src/runtime/audio_input_pcm.c) and
[output](../../src/runtime/audio_output_pcm.c) modules.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target pcm
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target pcm
python experiments/conventional/check_pcm.py $a $rekit --repeat $b
```

Add `--controls work/restoration-build --reference work/reference.exe` to the verifier
with the paths of a completed exact build and the demo. These are optional
verification inputs. The [verifier](check_pcm.py) checks the WLINK map, CRT
selection, byte and relocation agreement between the archive members and
loose objects, slot order, and the separation between CODE and DATA.
Two clean stages produced identical 29,277-byte images and four LE pages
with 692 fixups at 692 sites. Only two WLIB timestamps differed.

| Member | Module bytes | Function pointers | DATA references |
| --- | ---: | ---: | ---: |
| `pcminput.obj` | 8,000 | 128 | 480 |
| `pcmaudio.obj` | 2,408 | 32 | 0 |

The trial links the members consecutively. The demo has four bytes
between them for two lock-range markers and alignment. The full image
still needs its surrounding modules and historical link layout.

To test the spacing independently, set `$sos` to an authorized local copy
of either [pinned SOSW1CR.LIB](../../docs/BINARY-DEPENDENCIES.md#reproducing-the-library-survey).
Use matching-decomp 2.5.212 or newer for this optional comparison.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target pcm -SosLibrary $sos
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target pcm -SosLibrary $sos
python experiments/conventional/check_pcm.py $a $rekit --repeat $b --controls work/restoration-build --reference work/reference.exe
```

The `pcmpair` target builds the same source executable and a separate
`pcmsos.exe`. [WLINK](pcmsos.rsp) resolves the host's table names and
six state aliases against the original archive. The verifier checks the
selected members, all eight aliases and the original lock markers. It
then locates the two restored C objects inside the vendor executable
and compares all 640 relocation sites and targets. Neither the source
target nor the exact build needs an SOS archive.

## Linked board and sequence initializers

The `defaults` archive contains eight C modules. The [caller](inithost.c)
provides 501 actor slots, sequence rows 0 through 73 and storage for
the shared [crusher records](../../src/fate/crush.h). Its error, audio
and sequence callbacks record distinct arguments to prevent Watcom from
folding empty functions. This is a link-only trial. Do not run the image.
The storage capacities and order belong to the trial.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target defaults
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target defaults
python experiments/conventional/check_defaults.py $a $rekit --repeat $b --reference work/reference.exe
```

Use `-Watcom100a work/historical-kit` on both build commands to repeat
with the older compiler and DOS runtime. Use `--controls` on the verifier
to compare all ten game objects with the exact build. Neither the demo
nor the exact objects participate in compilation or linking.

| Object | CODE bytes | Absolute | Relative | Trial address | Demo address |
| --- | ---: | ---: | ---: | ---: | ---: |
| `actinit` | 32,303 | 2,579 | 0 | `0x10010` | `0x1e91a` |
| `initseq` | 18,114 | 1,956 | 0 | `0x17e3f` | `0x3b609` |
| `crushers` | 3,270 | 106 | 53 | `0x1c501` | `0x3fccb` |
| `flatsp` | 387 | 15 | 5 | `0x1d1c7` | `0x40991` |
| `crushvw` | 109 | 12 | 0 | `0x1d34a` | `0x40b14` |
| `animstep` | 243 | 24 | 2 | `0x1d3b7` | `0x2eeae` |
| `anim` | 148 | 10 | 1 | `0x1d4aa` | `0x2efa1` |
| `prestep` | 181 | 17 | 0 | `0x1d53e` | `0x37ee0` |
| `interp` (loose) | 200 | 20 | 0 | `0x1d5f3` | `0x344e4` |
| `statadj` (loose) | 203 | 14 | 2 | `0x1d6bb` | `0x1092e` |

The [verifier](check_defaults.py) checks all 106 distinct external
symbols against the demo. Of 63 calls, 28 reach restored game functions,
two reach `fread` and `fwrite`, and 33 reach the three host callbacks.
The 4,753 absolute fields comprise 4,737 data references and 16 local
switch references. Both runtimes have four page splits across 17 pages.
Two clean builds per runtime gave identical executables. The archives
differed only in the eight member timestamps.

| Runtime | LE records | Unique sites | SHA-256 |
| --- | ---: | ---: | --- |
| 10.5 | 4,917 | 4,913 | `9037c008102580ead16c3e4112f4a2378d83c67674691d7ce7d5134eddfdc511` |
| 10.0a | 4,921 | 4,917 | `667c787e1f39b2bb21560e51ec979ffcd3acb78b0ac7d35caef053e38e4228c5` |

## Linked board updates

The [WLIB list](updates.lst) puts five complete objects in their demo order.
The [response file](updates.rsp) adds 32 loose CODE objects and seven
initialized DATA objects. WLIB builds five more runtime members into
`rtsrc.lib`. WLINK searches it before CLIB3R.
The [host](uphost.c), [slot storage](svhost.c)
and [shared return](mirret.asm) stand in for missing providers.
Use this executable for link checks only. The checker requires matching-decomp 2.5.233 or newer.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target updates
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target updates
python experiments/conventional/check_updates.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

Add `-Watcom100a $watcom100a` to both builds for the older compiler,
linker, extender and runtime. Both trials compile the five runtime objects
with 10.5. The optional controls are the 49 loose objects from a verified
exact build. Add `--compare-crt "$watcom100a/lib386/dos/clib3r.lib"` to
check the five 10.0a archive members and `--compare-updates $prior` to
compare a previous `updates.exe` linked entirely against the vendor CRT.
These inputs enter only the post-link check.

| Object | CODE bytes | Absolute | Relative | WLINK address | Demo address |
| --- | ---: | ---: | ---: | --- | --- |
| `pickup` | 2,185 | 89 | 25 | `0x10010` | `0x2944b` |
| `wanim` | 1,307 | 119 | 1 | `0x10899` | `0x29cd4` |
| `sprview` | 895 | 69 | 1 | `0x10db4` | `0x2a1ef` |
| `tagcode` | 3,579 | 253 | 21 | `0x11133` | `0x2a56e` |
| `hitdisp` | 132 | 6 | 4 | `0x11f2e` | `0x2b369` |
| `inpsnap` | 129 | 15 | 0 | `0x1f359` | `0x2d1bd` |
| `boardent` | 541 | 31 | 2 | `0x1f3da` | `0x2e133` |
| `playrec` | 475 | 40 | 13 | `0x1f5f7` | `0x2e350` |
| `boardvp` | 209 | 9 | 7 | `0x1f7d2` | `0x2e52b` |
| `spawnpos` | 507 | 15 | 3 | `0x1f8a3` | `0x2e5fc` |
| `telepdst` | 501 | 20 | 6 | `0x1fa9e` | `0x2e7f7` |
| `telepspr` | 182 | 7 | 2 | `0x1fc93` | `0x2e9ec` |
| `ripinit` | 181 | 8 | 2 | `0x1fd49` | `0x2eaa2` |
| `ripflow` | 855 | 37 | 2 | `0x1fdfe` | `0x2eb57` |
| `animstep` | 243 | 24 | 2 | `0x20155` | `0x2eeae` |
| `anim` | 148 | 10 | 1 | `0x20248` | `0x2efa1` |
| `gamekeys` | 1,078 | 97 | 8 | `0x202dc` | `0x2f035` |
| `loadslot` | 5,432 | 254 | 244 | `0x20712` | `0x2f46b` |
| `saveslot` | 5,409 | 253 | 242 | `0x21c4a` | `0x309a3` |
| `krecip` | 60 | 5 | 0 | `0x23722` | `0x4ca6e` |
| `randcrt` | 58 | 1 | 2 | `0x23c96` | `0x602ca` |

Board entry through the slot writer occupies 15,761 consecutive bytes in both
images. WLINK resolves playback calls to the input snapshot, board entry, frame
timer reset and keyboard restoration. The two slot procedures use the crusher
transfers. Teleportation uses the engine sector lookup and sprite list update.
The ripple loop calls the restored CRT random number generator twice.
The CRT library supplies the port writer and `__GETDS`.
The palette and viewport callbacks still use stand-ins.

The [checker](check_updates.py) compares 81,088 CODE bytes, 6,179 absolute
and 669 relative fields. Seven initialized objects supply 8,671 bytes and
107 public symbols. The checker follows 246 references to these objects,
including the keyboard settings, timing fields and frame rate format.
It verifies 508 external names and 439 distinct providers against the demo.
The sprite switch accounts for 53 destinations and two table references.
Eighteen calls from the archive reach linked game or engine functions.

The progress table counts the archive members and `gamekeys` once, for
9,176 bytes and 633 absolute fields. The slot procedures and board entry
supply 11,382 bytes and 538 sites. The seven objects between board entry and
animation plus the CRT random number generator add 2,968 bytes and 137 sites.
The renderer, collision and multiplayer trials already cover the other helpers.

The [runtime check](check_runtime_io.py) adds 297 CODE bytes, four
absolute fields and eight relative fields. Both vector services resolve
the same extender flag. The formatter points to its private character
writer. Two pointers in DATA share the private floating-point fallback.
The checker verifies both pointers and the complete 36-byte message.
The remaining 67 or 69 vendor CRT providers are excluded from progress.

Both clean stages for each runtime produced identical executables. Each
WLIB archive differed only in its five member timestamps. The 10.0a
executable also matches the previous vendor CRT control. The [10.5
differences](../../docs/HISTORICAL-LINKING.md#board-updates-and-hit-dispatch)
affect two LE record pages.

| Runtime | LE records | Unique sites | SHA-256 |
| --- | ---: | ---: | --- |
| 10.5 | 6,383 | 6,380 | `484c33d15c62ebbc9ef92373664836ea8a6592cbf669ea5f0addcdb809c4783e` |
| 10.0a | 6,387 | 6,384 | `1e56cdaa6ce6875633dfb59a2f5cdf98ac9b1d06ed5cc5b213e25b734bfdffa3` |

## Linked level scripts

The `scripts` target links [two empty hooks](../../src/fate/empty_game_hooks.c),
[boards 5 through 25](../../src/fate/level_scripts.c) and the
[dispatcher](../../src/fate/level_script_dispatch.c) in that
[order](scripts.rsp). WCC386 normally folds identical empty functions.
With `/zm`, it emits individual CODE segments in reverse source order.
Both compilers keep all 21 empty returns distinct. Board 5 and board 7
share the Build sprite layout and a single sound service declaration.

The [harness](scrhost.c) supplies separate callbacks for boards 3 and 4
and the missing game services. Its storage and code are excluded. This
leaves two bytes at `0x1dae8` and 1,277 consecutive bytes at `0x1e41d` in
the demo. The latter end immediately before actor initialization. WLINK
places these contributions next to each other in the trial.

Next come three complete compiler outputs. The [737-byte actor restore
and error handler](../../src/fate/restore_board_actor_sprites.c) share
one translation unit without `/or`. The [935-byte numbered board
loader](../../src/fate/numbered_board_loader.c) calls both entries. The
[308-byte status display](../../src/fate/adjust_player_status.c) compiles
as one function in place of seven separately placed ranges. Its sprite
and player references resolve to the same tables as the board code.
The loader writes the [script sprite table](../../src/fate/boardids.h)
that board 5 reads. The harness no longer needs separate definitions for
those views.

The next six objects connect the [game loop](../../src/fate/gameplay_update.c)
to actor dispatch and board scripts. They add 4,182 bytes and 293 absolute
sites. Three pairs now compile as complete units. Projectile hits precede
projectile updates, floating sprite updates precede spawning, and board
saving precedes sprite removal. The other three objects provide terminal
checks, the game loop and actor dispatch. The dispatcher now resolves to
the real actor routine. All consumers use the same actor tile rows, health
array at byte 9,018, inventory icons and held sprite state.

WLINK also resolves `inside`, `updatesector`, `krand`, `ksqrt`, status
adjustment and the runtime random generator. Earlier trials cover those
six functions. The checker verifies the 2,431-byte [actor state](../../src/fate/actor_initial_state.c)
and 3,864 bytes of terminal data, including field offsets used by the
code. Neither the data nor the repeated functions add to CODE coverage.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target scripts
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target scripts
python experiments/conventional/check_scripts.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact
```

To check the historical link, add `-Watcom100a $kit` to both commands.
Both paths use WCC386 10.5. The [projectile comparison](../../docs/HISTORICAL-LINKING.md#projectile-compiler-control)
explains why. Each pair of fresh stages reproduced all 21 objects and
the linked image. The 12 game objects contribute 7,441 bytes, 532 absolute
references and 139 relative calls. WLINK selects the same 58 CLIB3R
members by name and order in both trials.

| Linker and runtime | LE records | Unique sites | Cross-page sites |
| --- | ---: | ---: | ---: |
| WLINK 10.0 and CLIB3R 10.0a | 768 | 767 | 1 |
| WLINK 10.5 and CLIB3R 10.5 | 769 | 768 | 1 |

The [runtime comparison](../../docs/HISTORICAL-LINKING.md#runtime-members-in-the-board-link)
traces the difference in site counts to two library members.

The [checker](check_scripts.py) uses the matching-decomp plugin after
linking. For each one-byte return it requires the right position in its
object, its own WLINK public and the corresponding dispatcher call. It
also checks all 25 switch destinations, the table reference, actor call
and script operands. A separate scan covers the larger functions across
the whole image. The reference image and exact objects are optional
verification inputs.

## Linked strings and memory

WMAKE builds 20 complete C code objects, a C character table and the
[WASM fill functions](rtfill.asm). The [response file](strings.rsp) lists
all objects explicitly and sets `option nodefaultlibs`. Neither kit stages
a library. The [entry point](strstart.asm) supplies a stack and a DOS exit.
It is outside the measured code.

Use matching-decomp 2.5.230 or later. Set `$kit` to the pinned 10.0a kit.
The archive comparisons, reference and exact-build controls are optional
post-link checks. Leave off the two `--compare-clib` pairs to run without
either C library.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target strings
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target strings
python experiments/conventional/check_strings.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact --compare-clib tools/inputs/watcom/lib386/dos/clib3r.lib --compare-clib "$kit/lib386/dos/clib3r.lib"
```

Add `-Watcom100a $kit` to both builds to repeat with WLINK 10.0. WCC386
and WASM remain at 10.5. Both linkers reproduced all 23 objects and
their respective executables in independent stages.

The [checker](check_strings.py) traces 1,554 CODE bytes, 24 entries,
five calls and ten native LE sites. It checks both private radix tables
and all three references to the tokenizer cursor. The cursor consumes
four bytes of zero-initialized storage at offset 268. Its bytes fall
beyond the last stored byte on the final DATA page. The character table
and delimiter masks contribute 257 and eight stored bytes respectively.
WLINK adds three alignment bytes.

The stream trial also links `memset`, `toupper`, `_fmemmove` and the two
fill functions. The [scope check](check_scope.py) removes these 299
shared bytes, leaving 1,255 distinct bytes and all ten new sites.

## Linked stream and DOS file services

`streams` links 49 restored CODE objects in [demo order](streams.rsp).
The [stream input objects](../../docs/EXACT-BUILD.md#stream-input)
call the same descriptor and buffer services as the other entries.
The first eight objects reproduce 1,824 consecutive bytes starting at
`0x6040b`. The six units from `malloc` through `free` cover another
1,275 consecutive bytes at `0x6126d`. The block from `tolower` through `fputc` covers 1,664 bytes
at `0x6467b`. Several of these objects also supply small pieces of other
routines in the exact build. Only complete source objects count here.

The [link harness](iohost.c) supplies an empty main and temporary
runtime state. Of 129 calls and tail jumps, 124 resolve inside the
restored objects. The five external calls allocate or release a block,
grow DGROUP, request more memory or report stack overflow. Both linkers
select the same 27 CLIB3R members.

The [near-heap wrappers](../../docs/EXACT-BUILD.md#near-heap-and-memory-fill)
replace the `nmalloc`, `nfree` and `set386` members. The call from `memset`
now resolves directly to `__STOSB` in the [shared fill routines](../../src/runtime/rtfill.inc).
These 163 bytes replace the `__stos` library member. `initfile` and
`grownear` call the same allocation and release entries as the stream layer.
The verifier checks all 13 aliases against the consumers in both source
objects and archive members. Thirteen independent DATA references from
allocation and release locate the [three zeroed heap variables](../../src/runtime/near_heap_defaults.c).
The five-byte close thunk is checked separately because its candidate
placements overlap other functions.

The complete [writer](../../src/runtime/write_descriptor.c) and
[stack size query](../../src/runtime/stack_available.c) replace the
`write` and `stack386` library members. The response file maps the
overflow call to `__STKOVERFLOW_` from `stk386` and the stack limit to
`__STACKLOW` from `crwd386`. Both aliases are checked against both maps.
The original `stk386` entry at offset 57 from `0x67010` also gives the
demo call target at `0x67049`.

The [open module](../../src/runtime/open_file.c) supplies the target
of both calls to `sopen`. WLINK resolves the creation mask to `___umaskval`
from `umaskval` and the translation default to `__fmode` from `iob`.
The linked values are zero and `0x100`, respectively, as in the demo.
The former harness default of `0x200` conflicted with the alias. The
post-link check verifies the two provider segments and public offsets
in each image. It also compares seven complete I/O members against the
[historical library controls](../../docs/EXACT-BUILD.md#raw-descriptors-and-file-creation).

Four objects from `segread` through `access` cover the 249 bytes at
`0x63072`. The C interrupt wrappers call the WASM dispatcher through
`dispatch_interrupt_registers_=__int386x_`. WLINK emits the two absolute
references to the vector table at byte 222 of the dispatcher. The DOS
read and write entries share a relative call to `dos_search_status_`.

The flat NASM and relocatable WASM builds share the [interrupt routines](../../src/runtime/dosframe.inc)
and [segment I/O](../../src/runtime/dosio.inc). These objects supply 1,039
bytes of assembly here. The default exact build assembles 1,003 of those
bytes separately and keeps 36 inline in C objects. The [far move](../../docs/EXACT-BUILD.md#far-memory-move)
comes from a complete C object in both builds. Its full OMF matches
the 10.5 library member, including the public name and module header.

The verifier compares the linked source against 19 complete 10.0a members
(4,245 bytes, 69 fixups) and eight 10.5 members (1,442 bytes, six fixups).
The 10.0a archive splits the 52-byte C interrupt object into two entries
of 25 and 27 bytes. The check compares their individual publics and all
three calls. It also distinguishes the two archive names at offset zero
of `access` from the source translation helper at offset 29.

The [descriptor defaults](../../src/runtime/dos_descriptor_defaults.c)
begin with a count and 20 mode words. WLINK resolves the final pointer
to the first mode word. The mode routines reference the count at byte
zero and the pointer at byte 84. The stream allocator now checks the end
of its 20 records using the array size. This gives WLINK an addend of
520 at the pool limit even if other variables move. For the DOS error
lookup the compiler emits an addend of −3 against the [20-byte
table](../../src/runtime/dos_errno_values.c). The unaligned read places
the requested signed error in the high byte.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target streams
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target streams
python experiments/conventional/check_streams.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact
```

Add `-Watcom100a $kit` to both builds to compare historical links.
Both trials keep WCC386 and WASM 10.5 fixed. Fresh stages reproduced
all 53 objects and each executable. WLINK 10.5 emits 184 LE records
and WLINK 10.0 emits 185. No field crosses a page boundary in either
link. The [post-link checks](check_streams.py) verify 7,331 CODE bytes,
78 public entries, 54 absolute references in CODE and one pointer in
120 bytes of initialized DATA. The linkers add 19 alignment bytes
outside that count. The five-byte `close` transfer has multiple literal
matches. Its destination identifies
the jump to the restored descriptor close routine. The trial excludes
all host and vendor code from the source totals.

## Linked board paths

The `paths` target compiles all 25 board initializers in
[one C unit](../../src/fate/sprite_path_initializers.c) with
`/4r /s /zm /bt=dos`. WLIB packs its object and the
[56,008-byte navigation table](../../src/fate/sprite_navigation_data.c).
The [test caller](pathhost.c) supplies the writable sector workspace.
WLINK places the entries in demo order with no return stubs or post-link
changes. WMAKE reads [the linker response](paths.rsp) after the archive
and caller are up to date.

The [second response file](routes.rsp) links the complete
[actor dispatcher](../../src/fate/route_sectors.c) to the same archive.
Only the dispatcher refers to the 25 board entries. The
[link harness](rtehost.c) supplies storage and services outside this
group. Neither image is a runnable game. WCC386 10.5 builds the same
five objects for both linker and C library versions.

Build two fresh stages. Verification uses matching-decomp 2.5.197 or newer.
The reference and exact build objects are optional inputs to the checker.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target paths
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target paths
python experiments/conventional/check_paths.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact
$c = .\experiments\conventional\build.ps1 -Watcom $watcom -Target paths -Watcom100a $kit
$d = .\experiments\conventional\build.ps1 -Watcom $watcom -Target paths -Watcom100a $kit
python experiments/conventional/check_paths.py $c $rekit --repeat $d --reference work/reference.exe --controls work/exact
```

The 10.5 control stages reproduced the same 91,017-byte executable
with SHA-256 `6d197d73b2e5d8ecbcea5eb2f55229193adbce0f69f6089ca41e6b2abff4a67d`.
Only the WLIB member timestamps and their checksums differed. The linker
generated 916 LE records for 915 sites across 18 pages in two objects.
The verifier checks every segment against its map entry, each absolute
pointer against the correct table or workspace, and the data member
against the linked image. With both optional inputs it also compares
all 25 independent objects, their ordered fixups, and the demo placements.
The [behavior test](../../tools/check_sprite_path_initializers.py) checks all
263 route records separately.

Each pair also reproduces its dispatcher image, 92,985 bytes for WLINK
10.5 and 92,473 for WLINK 10.0. Both have 1,065 distinct LE sites.
The dispatcher adds a 100-byte table and 1,786 instruction bytes.
Its 26 local CODE fixups include the table reference. All 150 DATA
references retain their target object. The 34 relative calls include
the 25 board initializers in reverse board-number order. Each entry
is checked against the corresponding call and its provider in the map.
The combined demo coverage is 15,145 bytes and 1,015 unique LE sites.
The control, harnesses, C runtime and data table add no CODE credit.

## Linked wall and slope geometry

The `geometry` target links six ordered objects for mirror completion,
sector lookup, slope heights, slope alignment, wall projection and
sloped-plane drawing. It pulls animation and palette helpers from a
source-built WLIB archive.
Five [WLINK aliases](geometry.rsp) let projection and drawing use the
same camera coordinates and view vector without changing either C API.
The [caller](geohost.c) still supplies test storage and callbacks. Three
shared exits are temporary assembly stubs, including the [mirror
exit](mirret.asm) shared with `transcol` in the demo.

Use matching-decomp **2.5.199** or later to check the aliases. The
`--controls` argument takes a completed exact build. Omit it or
`--reference` to skip that comparison. To try the older WCC386, WLINK,
stub and runtime, append `-Watcom100a $old` to **both** build commands
using the [same kit as the collision trial](#linked-movement-and-collision-queries).

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target geometry
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target geometry
python experiments/conventional/check_geometry.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact
```

The [verifier](check_geometry.py) checks membership, the map, all five
aliases and the uninterrupted 9,657-byte run. It checks the mirror exits,
timer calls and both slope-height entry points. The renderer and the
animation archive member must read
the same `picanm` table in each image. Add `--historical` with the path
to the October 1995 `ENGINE.OBJ` for a separate comparison of the slope
renderer. No historical game object is linked.

| DOS linker and runtime | Image bytes | LE records | Unique sites | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| 10.5 | 29,277 | 579 | 579 | `7d48bde00e9aa42a5f6afa1f47d8e5c8a48bf722559042f5ec44b11b22ab2be5` |
| 10.0a | 28,765 | 579 | 579 | `cfd4aa339150a5e18e9a718848f9e5d74b54450201588bd69a938a6b565fa1c6` |

Two clean runs per toolchain reproduced all eleven object files and each
executable. Only the WLIB timestamps and corresponding checksums differed.
No pointer crosses a page boundary in either image. The 10.0a image also
matches all 10,832 bytes before the demo LE header.

## Linked room and sprite renderer

The `render` trial needs the [10.0a kit](#linked-movement-and-collision-queries)
and the fully built controls, including `wat100a`. WMAKE, WASM and WLIB
come from the 10.5 kit. WCC386, WLINK, the stub and CLIB3R come from
the older kit. Set `$tasm` to a local Turbo Assembler 3.1 executable
with SHA-256 `80534cd6a1e2c2b4376ae3f21954c6dbfa77a6998d5e0bf8b8bee6153f3174ea`.
It is an external build tool. The renderer checks require matching-decomp 2.5.225 or newer.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Watcom100a $old -Target render -Tasm $tasm
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Watcom100a $old -Target render -Tasm $tasm
python experiments/conventional/check_render.py $a $rekit --repeat $b --reference work/reference.exe --controls work/exact
```

[The translation unit](render.c) combines 69 groups in demo order.
WCC386 generates 96 public functions and 83 jumps between them. Of these,
71 cross group boundaries. The VESA initializer and the polygon clipper
jump to the six-byte return in `ceilspritescan`. The page selector and presenter
share the column restore, entering one byte apart. Both text routines,
the two map functions and the palette builder use `wallscan`+3076.
The map reader calls the real sprite-list initializer and insertion
function. The nine sprite list functions form a single 1,152-byte group.
Their standalone object has nine symbolic exits. The full renderer shares
the six bytes at `transmaskvline`+407 for those exits.
The extra sector and status list heads at index 1,024 hold free slots.

The [verifier](check_render.py) compares 70,984 CODE bytes and all
3,999 absolute and 418 relative OMF records in order. It reads the controls
in one `omf-layouts` batch, checks each public position, compares every
literal run and follows the jumps in both layouts. The first 54,569 bytes
and 3,342 sites are consecutive from the DPMI wrappers at `0x4380a`
through the sector height query ending at `0x50d33` (exclusive).

Of the 26 absolute CODE fields, one is the VESA cleanup callback. The
other 25 are 22 cases and three indexed jumps for `setgamemode`,
`nextpage` and `clearallviews`. The verifier checks the tables in the
individual objects, the combined object, the linked trial and the demo.
The switch-aware scan decodes all 96 publics and finds 68 direct
branches to shared returns. The remaining 3,973 absolute fields point
into DATA. A separate [C object](../../src/engine/video_messages.c)
provides 696 bytes at `DS:0x188` in the trial and `DS:0x1944` in the demo.
The map and all 24 references agree on its 22 symbols. Select the nonempty
`CONST` by name. The default empty segment has no symbols or fixups.

The map, table, palette, page, shutdown and tile routines make 49 calls into
the same 2,273-byte cache module used by `netlink`. Its initialized
281 bytes, 387 constant bytes and 49,424-byte BSS are checked separately.
Both page redraws call `dorotatesprite`. The timing function sits between
stereo setup and the blitter. The split controls for those two functions
are consecutive in `stereo.obj`, with timing in `vgavtime.obj`.
The verifier checks the insertion point and every operand on both sides.

The call from the art loader must resolve to `engine_malloc_`. Compiling
the wrapper in this unit let Watcom bypass it and call `malloc_` directly
until the loader used a distinct declaration with the wrapper's link name.

The [response file](render.rsp) places the geometry and slope modules
after the renderer. The end of `completemirror` runs straight into
`sectorofwall`. All four mirror exits reach the real column restore
sequence. The [test host](rndhost.c) provides storage and a timer callback.
The two [slope exits](returns.asm) remain temporary. Do not run this image.
The two DPMI services now lead the renderer. WLIB puts the two exit
handlers and cache in the same archive. WLINK resolves 67 pairs of
data names and 12 function aliases. The verifier
checks these aliases against the map and demo.

The rotation queue and drawing loop share a translation unit. The
four-corner sprite clipper follows at `0x59135` in the demo. Together
these routines span 8,755 bytes and 323 relocation sites. Both drawing
paths in the overhead map call the real `clippoly` and `fillpolygon`.
Its 5,380 bytes carry another 289 sites. All three objects retain their
symbolic data and function references. The [four-corner clipping
fixture](../../tools/check_clippoly4.py) checks intermediate and final
vertices at two load addresses, independently of the rotation callbacks.

[The rasterizer](../../src/engine/raster.asm) supplies all 39 raster
functions called by these units. The map and linked operands confirm 130
calls into the module, including three to `setvlinebpl`. The
[raster checks](check_raster.py) verify all 41 public offsets, 277
self-references and 90 data references in the trial and the original.
The CODE segment is paragraph aligned. Its 5,055 bytes come from source.

Pass `--raster-control path/to/A.OBJ` to the verifier for an additional
comparison with the [pinned period object](../../docs/BINARY-DEPENDENCIES.md).
The verifier resolves its 32 local branch displacements, compares the other
367 fields by site, target and addend, and checks every remaining byte.
WMAKE and WLINK never read that object.

Both links produced 179,409 bytes with SHA-256
`dc33d3f739f6beb0571487ec2c523f9ae1ecf617b1142a6c92b4dd55de676238`.
All 17 loose objects matched. Only the three WLIB member timestamps and
their checksums differed. The first 10,832 bytes match the demo prefix.
The 29 LE pages have 5,766 records at 5,763 distinct sites. Two renderer
fields cross pages at `_tilesizx` and `_picking_x`. The third crosses
a page at `_numpalookups` in the palette lookup routine. WLINK selects
71 runtime modules, including `outpw` between `strcpy` and `isatt`.

## Source-built DOS startup

The front end, menus and HMI trials share one WLIB archive, `rtstart.lib`.
[WMAKE](makefile) compiles all three members with WCC386 10.5 using
`/4r /ms /r /s /fpc /zl /zld /bt=dos /or /zp1` and one `/nm` name
per member. Argument and environment setup also use `/ola`. WLINK searches
the library ahead of the default runtime and extracts just the requested
member in each trial.

| WLIB order | Consumer | Demo CODE address | Bytes | LE sites | Relative calls |
| --- | --- | --- | ---: | ---: | ---: |
| [chk8087](../../src/runtime/spawn_fpu_callbacks.c) | menus | `0x645f7` | 132 | 12 | 2 |
| [initargv](../../src/runtime/initialize_arguments.c) | frontend | `0x63415` | 422 | 13 | 3 |
| [setenvp](../../src/runtime/environment_copy.c) | hmi | `0x6e6b9` | 212 | 7 | 4 |
| **Total** | | | **766** | **32** | **9** |

Each trial runs the [startup verifier](check_runtime_startup.py).
It compares both private callback addresses and both calls to the private
argument parser, checks every fixup and verifies the WLINK map. Use
`--compare-crt PATH/CLIB3R.LIB` for a member comparison against 10.0a.
For `--compare-startup PATH/CONTROL.EXE`, link the same objects in a
separate stage with only the line `library rtstart.lib` removed from
the response. Rebuild the control after any change to the other objects.
The [comparison results](../../docs/HISTORICAL-LINKING.md#source-built-dos-startup)
distinguish the two runtime versions. These 766 bytes count once across
the three trials. The trial executables are for linking and inspection only.

## Source-built heap

The `frontend` target compiles the [heap growth](../../src/runtime/near_heap_growth.c)
and [program break](../../src/runtime/adjust_break.c) members with WCC386
10.5, the same small-model flags as the startup members and `/ol`.
They share [rtbreak.h](../../src/runtime/rtbreak.h). WLIB builds
`rtheap.lib` from both whole objects. WLINK selects them ahead of CLIB3R.

| WLIB order | 10.0a CLIB3R member | Demo CODE address | Bytes | LE sites | Relative calls |
| --- | ---: | --- | ---: | ---: | ---: |
| `grownear` | 3 | `0x65151` | 1,439 | 33 | 16 |
| `sbrk386` | 308 | `0x6af69` | 385 | 12 | 4 |
| **Total** | | | **1,824** | **45** | **20** |

Use the [front-end commands](#linked-presentation-sound-and-settings) below.
The [heap verifier](check_runtime_heap.py) checks every field, six public
names, 15 providers, nine private calls and the shared break entry.
Only the high word of `___minreal` has a nonzero addend.
Use `--compare-crt PATH/CLIB3R.LIB` for the 10.0a member comparison.
For `--compare-heap PATH/CONTROL.EXE`, remove only `library rtheap.lib`
in a separate stage and keep the source-built startup library.
The [link comparison](../../docs/HISTORICAL-LINKING.md#source-built-heap)
records the results for each kit.

## Linked presentation, sound and settings

The `frontend` target builds 15 complete CODE objects for [front.lib](front.lst).
WLIB reads the list in reverse order because it prepends each member.
[WLINK](front.rsp) loads them in physical order. Five loose objects supply
square root, angle, mouse, VGA and [far copy](../../src/runtime/far_move.c)
services. The CD driver name copy resolves directly to `_fmemmove_`.
The stream trial already counts these 98 bytes. Two more supply the
[setup records](../../src/fate/setup_data.c) and weapon animation data.
[fronthst.c](fronthst.c) provides link-only storage and entry points.
**Never run this image.**

Use matching-decomp 2.5.223 or newer. Repeat both stages for the older
compiler, linker and CRT with `-Watcom100a work/historical-kit`. Include
the kit's `LIB386/DOS/GRAPH.LIB` alongside `CLIB3R.LIB`. The
[staging script](build.ps1) checks the graphics library hash for each kit.
Only the verifier reads the demo and the exact build's 22 front-end,
three [startup](#source-built-dos-startup) and two [heap](#source-built-heap) objects.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target frontend
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target frontend
python experiments/conventional/check_front.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

The demo interval `[0x344e4, 0x3803e)` moves to `[0x10010, 0x13b6a)`.
All 15,194 bytes retain their relative positions. The archive contains 114
publics, 728 absolute fields and 307 relative fields. The
[check](check_front.py) compares 360 internal targets across the two
images. These comprise 116 calls, 44 CODE pointers, 120 table references
and 80 string references. The timer, audio and game error names resolve to
one function. Four animation names share storage with their respective
providers. The 315 external names have 309 distinct providers in both
layouts. Each map selects 73 CLIB3R members, 59 GRAPH members,
`initargv` from the startup archive and both heap members.

WLINK places the 1,440 bytes of setup and CD strings together at DATA
offset 4 (demo `0x61c`). The 148 bytes of video defaults and tables precede
13 weapon animation bytes at `0x730` on 10.5 and `0x720` on the older kit
(demo `0x12cf0` for the start of the pair). The CRT changes the distance
between those two ranges. WLINK generates all 13 table pointers.

| Compiler and linker | LE records | Unique sites | Repeat executable SHA-256 |
| --- | ---: | ---: | --- |
| 10.5 | 2,212 | 2,210 | `12d0c06606cbfc18d2909899122ba57e637f4071078a3cd24ed46ea2dd4cec46` |
| 10.0a and 10.0 | 2,189 | 2,187 | `6aa8eb0386f0e422847f5be7cb36fdc1636d5da8c8fa194fa8a33a298361aa83` |

Two fields cross page boundaries in each 17-page image. Each pair of
clean builds reproduced the objects and executable. The WLIB members
differ only in their timestamps. The historical image also reproduces the
demo's 10,832-byte DOS prefix. Interpolation, input, palette, the weapon
update and the four loose CODE objects were covered by other trials,
leaving 12,888 distinct CODE bytes and 576 distinct LE sites here.

## Linked menus and save slots

WCC386 builds [text selection](../../src/fate/text_selection.c),
[game configuration](../../src/fate/game_config.c) and eight complete menu
objects with `/4r /s /or /bt=dos`. WLIB takes the eight members in
[reverse order](menus.lst). [WLINK](menus.rsp) places the archive after
text selection and configuration. It then links the [tile preload and
startup](../../src/fate/initialize_game_subsystems.c), [shutdown, level
selection and main loop](../../src/fate/frame_prefix.c) and the audio
settings shared with the front end. Each map selects 69 CLIB3R members,
five [source-built x87 members](#source-built-x87-emulator),
[the x87 probe](#source-built-dos-startup) and three
[runtime assembly members](#source-built-runtime-assembly). The [harness](menuhost.c)
supplies storage and external callbacks. **Never run this image.**

Use matching-decomp 2.5.234 or newer and a Python environment with
Capstone for verification. Include `binnt/wmake.exe` in the 10.5 kit.
Add `-Watcom100a work/historical-kit` to both builds for the older compiler,
linker and CRT. Only the verifier uses the demo and the loose exact-build
objects.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target menus
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target menus
python experiments/conventional/check_menus.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

The demo interval `[0x3803e, 0x3b609)` moves to `[0x10010, 0x135db)`.
All 13,771 bytes retain their relative positions. Including the 175 bytes
of audio settings, the [verifier](check_menus.py) checks 75 public symbols,
811 absolute fields and 294 relative fields. It follows 12 shared exits
and 13 aliases. The preview and the main loop use the same player index,
position, angle, horizon and sector. Comparing provider groups across the
two partial menu ranges and the complete modules catches separate storage
for any of these fields. In each layout, 393 names resolve to 381 targets.
The audio settings count only in the front-end trial.

| Demo CODE counted here | Bytes | LE sites |
| --- | ---: | ---: |
| Text selection and configuration | 866 | 44 |
| `trim_and_uppercase_` through `draw_animated_intro_` | 1,654 | 73 |
| `reset_menu_animation_clock_` through `dispatch_main_menu_` | 4,745 | 300 |
| Keyboard | 889 | 56 |
| Demo, help, mouse, difficulty, audio and control dialogs | 2,701 | 176 |
| Tile preload and subsystem startup | 514 | 25 |
| Shutdown, level selection and game loop | 700 | 60 |
| **Total** | **12,069** | **734** |

The 1,702 intervening bytes receive no credit. The span of `show_intro_`
includes the row jump table, and the two compilers emit distinct private
renderer instructions. The exact build checks the intro separately and
uses six passes for the row renderer. The two verified ranges in the
same object preserve 22 internal pointers and 30 relative targets.

WLINK preserves three initialized ranges. Offsets are relative to DATA.

| Range | Demo | Trial | Bytes including alignment |
| --- | ---: | ---: | ---: |
| Constants from text selection through level selection | `0xbbc` | `0x4` | 1,962 |
| Animation, archive, menu defaults, dialog tables and shutdown flags | `0x12d84` | `0x814` | 3,628 |
| Level defaults, including the basename table | `0x202c` | `0x1640` | 561 |

The linker supplies five alignment bytes in each of the first two ranges.
The 62-byte archive state alone fits at 20 demo offsets. Eighteen accesses
to five fields select one, including the message at record offset four.
The eight zeroed shutdown flags are identified by 15 references across
startup and shutdown. Group cleanup is the only flag referenced just
by shutdown. The main, keyboard, configuration and control records
use 29, 311, 24 and 12 symbolic pointers. These 376 DATA sites are separate
from the CODE totals. In all, the verifier compares 572 fields within
the linked ranges, including 44 relative targets.

| Compiler and linker | LE records | Unique sites | Repeat executable SHA-256 |
| --- | ---: | ---: | --- |
| 10.5 | 1,818 | 1,817 | `862a5ecfc06da996596b82b7993088fc1d399b9fa925b52b66f568e99212578d` |
| 10.0a and 10.0 | 1,817 | 1,816 | `ed8962717dd0666c33ccdd368e489b2c77fabff73a800dc9c88fdbd749084e13` |

One field crosses a page boundary in each link. Each pair of clean
stages gave identical objects and executable bytes. Only WLIB timestamps
and their checksums can differ in the menu, hook and startup libraries. The older link
matches the first 10,832 demo bytes.

### Source-built runtime assembly

WMAKE builds `rtasm.lib` with NASM and WLIB. The [stack guard](stk386.asm)
and [x87 helper](../../src/runtime/ini87386.asm) use the reconstructed Watcom
members from [Deer-RE at d3b24b83](https://github.com/fgsfds/Deer-RE/tree/d3b24b838e0e95dba66b226ebfe33eec83cb61c1/src/runtime).
Deer's stack guard builds on Fate's earlier source. [The fill wrapper](__stos.asm)
includes the existing [shared instructions](../../src/runtime/rtfill.inc).
Use the menu commands above with `--compare-crt PATH/CLIB3R.LIB` to compare
members 15, 56 and 338 with the historical DOS archive.

The [check](check_runtime_assembly.py) verifies 274 CODE bytes across
three objects. The stream trial already covers 163 bytes of fill code.
The stack and x87 helpers add **111 distinct bytes** and four CODE sites.
The stack object also supplies the 20-byte selector and diagnostic area,
and a six-byte near `XI` record. Its priority is 32. A symbolic fixup
points to the unnamed routine at the start of the same CODE segment.
WLINK places this record at DATA offset `0x1c6c` in both stages.
The corresponding demo offset is `0x199cc`. The initializer remains private.

The archive has SHA-256
`bdc13b08e032f366411bd1b59ef96d813501d8789d89b901dc65a220328d8187`
in all four clean stages. Both linkers reproduce their prior executable
including all LE records in the same order. The exact build retains its
C implementations of the stack and fill routines where already matched.

### Source-built x87 emulator

[386inite.asm](386inite.asm) and [emu387.asm](emu387.asm) come unchanged
from [Deer-RE at 5cf2ec5e](https://github.com/fgsfds/Deer-RE/tree/5cf2ec5e33ea984baddbb74340ff38d91d472eac/src/runtime).
Deer-RE reconstructed the shared Watcom library in NASM using Fate-RE's
earlier labels and dispatch boundaries. The shared library member contains
no game routines.

Windows WMAKE 10.5 runs `menuasm` with the pinned NASM. DOS WMAKE uses the
same [makefile](makefile) and WLIB 10.5 to build `lib386/dos/emu387.lib`.
WLIB records input timestamps, so the stage sets all seven NASM object timestamps to
local noon on January 1, 2000. All four fresh stages produced archive SHA-256
`25aad6cff2fabba62a98a8c4c2da64683f33fbd6bc9511836d4691e1c4b0ebf3`.
The same rules assemble [dosinite](../../src/runtime/fpu_startup.asm)
and [fchop](../../src/runtime/chp.asm) into `lib386/math387r.lib`.
Its SHA-256 is `29c5d90ae9a2213c474cf6fe8984190d51bcc76ca78e39bc1061f97a1ed008ed`.
The stage omits both original math and emulator archives. WCC386 10.5
builds [hook387.c](../../src/runtime/hook387.c) in both configurations,
using the separate `CC105` rule in the older stage. WLINK searches
`hooks.lib` before the CRT. The map identifies the actual provider.

[Verification](check_emulator.py) compares all eleven initialized sections
with the loose objects and resolves the following fields in both the
linked image and the demo.

| Section | Demo address or DATA offset | Bytes | References |
| --- | ---: | ---: | --- |
| Startup transfers | `0x60322` | 10 | 2 relative jumps |
| XI and YI registrations | `0x199ba` and `0x199d8` | 12 | 2 relocated CODE pointers |
| Software emulator | `0x67a44` | 12,838 | 292 relative and 400 absolute |
| Emulator state | `0x17410` | 122 | None |

The startup and hook checks add three complete CODE segments.

| Member | Demo address | CODE bytes | OMF fields |
| --- | --- | ---: | --- |
| `fchop` | `0x60304` | 29 | None |
| `dosinite` | `0x6439c` | 603 | 4 relative and 36 absolute |
| `hook387` | `0x6ac6a` | 291 | 1 relative and 7 absolute |

The verifier checks the startup calls, the interrupt entry addresses,
73 bytes of startup state, a 16-byte vendor string, two flags and a
128-byte uninitialized reservation. In total the x87 trial covers
13,771 distinct CODE bytes, 443 CODE relocation sites and two DATA
callbacks. It overlaps the exact build's existing source owners. The
remaining precompiled CRT members receive no credit.

Optional comparisons accept `--compare-emu PATH/EMU387.LIB`,
`--compare-math PATH/MATH387R.LIB` (10.0a or 10.5) and
`--compare-crt PATH/CLIB3R.LIB` (10.0a). Use `--compare-menu PATH/menus.exe`
with the prior source-built EMU387 trial using the matching linker's
vendor math and CRT members. The [linker comparison](../../docs/HISTORICAL-LINKING.md#x87-library-and-fixup-order)
describes the expected differences.

## Linked HMI drivers and timers

WCC386 10.5 builds the 11 complete C modules with `/3r /s /od /bt=dos`.
[WLIB](hmi.lst) stores the last addition first. [WLINK](hmi.rsp) reads
the archive as a file and places all 78 functions in physical member
order from `0x10010` to `0x132ec` exclusive. The [host](hmihost.c) supplies
temporary callbacks and storage. **Do not run this image.**

Use matching-decomp 2.5.222 or newer for verification. Add
`-Watcom100a work/historical-kit` to both builds to switch to the older
linker, stub and runtime. The compiler and assembler stay at 10.5. The demo and loose
controls are verification inputs only.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target hmi
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target hmi
python experiments/conventional/check_hmi.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

The [mixer service](../../src/runtime/mixbody.inc) has one instruction
body. NASM reads it through the existing [flat wrapper](../../src/runtime/audio_service.asm).
WASM reads it through [mixserv.asm](mixserv.asm) and emits 43 symbolic
fields for WLINK. Five driver callbacks call that service. It selects
the input and output loops from [pcm.lib](#linked-pcm-mixer).

The [verifier](check_hmi.py) checks 24,596 CODE bytes, 1,116 absolute
fields and 191 relative fields. These totals include the 10,408 PCM bytes
counted in the earlier trial. The HMI group adds 14,188 distinct bytes
and 476 CODE sites. All 296 external names resolve to distinct providers
in each image. Of 1,310 named references in CODE and DATA, 1,113 point to
237 publics inside the restored modules.

The driver, timer and mixer objects supply 9,958 bytes of initialized
data. The linker inserts two bytes of alignment after the driver exchange
block. Two filenames and the pooled messages add 584 bytes of constants.
WLINK emits 30 pointers for the IRQ stack, 24 messages and five services.
Twelve lock and detector references identify the 250-byte zero-filled
block at six distinct public offsets. The verifier checks every byte,
the absence of overlapping LE sites and the independent map entry.

| WLINK and runtime | LE records | Unique sites | Repeat executable SHA-256 |
| --- | ---: | ---: | --- |
| 10.5 | 1,314 | 1,312 | `d070a194cbad5af3439b3911b2918a565c974f37a6c678fdbf9c48b5fa3faf01` |
| 10.0 and 10.0a | 1,313 | 1,311 | `597d9d6a71322f06ba2e75449fc7a29000235f7c6947295713807401c30756e8` |

Each link selects 54 CRT members and [environment setup](#source-built-dos-startup).
Two relocations cross page boundaries. Repeat builds reproduced all 22
HMI and PCM objects and the executable. Only WLIB timestamps and their
checksums changed in the HMI, PCM and startup archives. The older stub
matches the first 10,832 demo bytes. The HMI row excludes the IRQ helper,
range markers, host and runtime. The IRQ helper combines nonconsecutive
demo routines.

## Linked cache, networking and DPMI

The [netlink target](makefile) compiles 17 consecutive units and uses
[netlink.lst](netlink.lst) to preserve their physical order in WLIB.
[WLINK](netlink.rsp) links the archive, the two heap wrappers, the network
defaults and a [link-only host](nethost.c). The host provides temporary
storage and a formatter callback. Both network targets use the same
[twelve aliases](netalias.rsp). Do not run these executables.

Use matching-decomp 2.5.211 or newer and the pinned Python dependencies
for the optional verification. Run from the repository root. Repeat with
`-Watcom100a $watcom100a` on **both** build commands for the earlier kit.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Target netlink
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Target netlink
python experiments/conventional/check_netlink.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

The [verifier](check_netlink.py) compares each loose CODE segment with
its WLIB member where applicable, its exact-build control, the linked
image and the demo. Both compilers generated the same 11,891 CODE bytes,
43 public entries, 709 absolute fields and 112 relative fields before
linking. The archive covers 0x40bb4 through 0x43a1c in the demo. The
heap pair at 0x4478c adds ten bytes. Only two of those bytes are literal,
so the verifier requires both cache calls to each wrapper to distinguish
the correct placement from four other hits.

WLINK resolves all 155 external names to the expected 146 distinct
providers or storage bases. The 62 internal calls and 14 internal CODE
pointers retain their destinations, including the settings and serial port switch tables.
The packet unit has 15 direct branches into a shared compiler return.
None requires a post-link change.

The cache contributes 281 initialized DATA bytes, 387 bytes of constants
and 49,424 bytes of BSS. Its final pointer backs the first four bytes of
the broadcast history guard. [netstate.c](netstate.c) reserves the next
four and the 16 normal rows. A WLINK alias supplies the shared base.
All four references to peer zero have the original eight-byte addend.
The checks cover that adjacency and the ten bytes of network defaults.
Other overlapping packet views and complete DATA order remain open.

| DOS compiler and linker | LE records | Unique sites | Executable SHA-256 |
| --- | ---: | ---: | --- |
| 10.0a compiler, 10.0 linker | 872 | 871 | `a1e9314ac4cdfd1b0a6ba4393ec446bda1ea492a815d601c4444e246217233c0` |
| 10.5 | 873 | 872 | `91d3abc196c08a6c2a08138734f0b68c02a5f13dabffc9da579189aa45006f6a` |

Both links select 57 CLIB3R members. Each has one cross-page relocation.
The earlier DOS prefix matches the first 10,832 demo bytes. Two clean
runs per kit reproduced every loose object and the executable. The 17
archive member timestamps differed. The linked-range totals exclude the
host and the selected CLIB3R members.

## Linked multiplayer gameplay

The [syncplay target](syncplay.rsp) uses WMAKE and WLIB from 10.5 with
WCC386 and WLINK from the 10.0a kit. It links the complete [network
archive](#linked-cache-networking-and-dpmi) and heap wrappers after
twelve loose gameplay objects. The [host](synchost.c) provides temporary
storage and callbacks. Its BSS layout is local to this trial. Do not run it.

Use matching-decomp 2.5.224 or newer for the optional checks. A completed
two-profile exact build supplies the input and overlay controls under
`wat100a/` and the other controls at its root.

```powershell
$a = .\experiments\conventional\build.ps1 -Watcom $watcom -Watcom100a $watcom100a -Target syncplay
$b = .\experiments\conventional\build.ps1 -Watcom $watcom -Watcom100a $watcom100a -Target syncplay
python experiments/conventional/check_syncplay.py $a $rekit --reference work/reference.exe --controls work/exact --repeat $b
```

The [verifier](check_syncplay.py) compares all 26,102 CODE bytes and 1,704
OMF fields with the demo and the loose objects. The new ranges cover sprite
list maintenance (493 bytes), input and frame processing (3,958), and the
timer through board setup (9,760). Together they add 836 distinct LE sites
and 47 relative fields. Fifteen calls now resolve to other game objects,
including seven to the network library. Every internal destination agrees
by module and offset even though the three ranges move independently.

The map confirms 72 public names and 349 referenced names. The verifier
checks both [network](netalias.rsp) and [gameplay](syncbind.rsp) aliases,
compares 348 external names across 333 providers and uses the two cache
call pairs to rule out a second heap wrapper candidate in the linked image.
The two clean links reproduced all loose objects and the executable.
Only the 17 WLIB member timestamps differed. WLINK selected 64 CLIB3R
members and emitted 1,730 LE fixups on 11 pages. The 10,832-byte DOS
prefix matches the demo. The hosts, runtime and repeated network ranges
add no new coverage.

## Recounting the linked ranges

```powershell
python experiments/conventional/check_scope.py work/reference.exe
```

Run this optional [coverage check](check_scope.py) after the individual
trials. It uses the pinned demo and the verified function and object
ranges. It rejects partial overlaps, ignores repeated ranges, and compares
the number of distinct CODE bytes and LE field starts with each row of
the [README](../../README.md). The totals exclude archive-only trials,
test code, precompiled runtime members and relocation fields outside CODE. They measure
which parts of the demo have been linked in isolation. They do not measure
whether the complete executable can be linked with WLINK yet.
