# Fate-RE

Reconstruction of the October 18, 1996 DOS demo of Fate.

AI performed the entire restoration. The original game and engine are the work of their credited authors.

## Restoration

**100% binary match.** The rebuilt DOS executable matches all 741,347 bytes
of the demo, including 23,359 LE relocation records. Source recovery continues
on `main`. All percentages in the chart use the demo's CODE segment as the denominator.

<!-- code-attribution:start -->

| Measure | Share of CODE | Progress |
| --- | ---: | --- |
| C | **90.258%** | `█████████████████████▋░░` |
| ASM to reconstruct | **2.075%** | `▌░░░░░░░░░░░░░░░░░░░░░░░` |
| ASM to keep | **4.190%** | `█░░░░░░░░░░░░░░░░░░░░░░░` |
| WMAKE / WLINK | **74.774%** | `██████████████████░░░░░░` |

**Remaining assembly 6.265%** (25,978 bytes) · **Precompiled libraries 2.191%** (9,084 bytes)

<details>
<summary>CODE attribution and precompiled libraries</summary>

Of 414,639 CODE bytes, the default build uses 10,921 standalone assembly bytes
(2.634%, including tables and alignment) and 15,057 inline bytes
(3.631%). Together they make up the remaining assembly.

**ASM to keep** covers 17,373 bytes supported by [historical assembly](docs/RECONSTRUCTION.md#when-to-keep-assembly)
or matching inline helpers, including their tables and alignment.
**ASM to reconstruct** covers the remaining 8,605 bytes,
including runtime code still under review for a verified library match.
WMAKE / WLINK measures the share compiled and linked in subsystem trials.
It overlaps the source rows.

C generated **374,246 instruction bytes (90.258%)**.
Compiler tables and alignment account for 5,331 more bytes.
All CODE bytes are now accounted for.

Precompiled CODE comes from Watcom GRAPH.LIB (3,035), Watcom CLIB3R.LIB (1,172), Watcom EMU387.LIB (4,877).
These bytes count separately from both assembly and restored C.
The [complete library members](docs/BINARY-DEPENDENCIES.md#complete-library-matches) match 18,942 CODE bytes.
Our source supplies the other 9,858 bytes of those members.

**Initialized DATA** is tracked separately. [C objects and assembly](docs/RECONSTRUCTION.md)
supply 91,006 and 4,519 bytes respectively. GRAPH.LIB supplies
9,406 bytes of font data outside CODE.

</details>

<details>
<summary>How the WMAKE and WLINK trials were counted</summary>

WMAKE built 310,044 distinct CODE bytes (74.774%).
WLINK placed 310,044 of those bytes (74.774% of demo CODE)
in isolated DOS/4G executables with native LE relocations.
The table counts each demo byte once, even when several trials use it.

The linked ranges contain **17,862 of 22,549 unique LE relocation
sites in demo CODE (79.214%)**. This measures the
subsystems tested with WLINK. The full executable still uses Python to
place the objects and emit all 23,359 LE records. Cross-page records
count once per site. The 801 sites outside CODE are excluded.

| Source group | Verified through | Distinct bytes added | LE sites added |
| --- | --- | ---: | ---: |
| Interpolation and engine primitives | WLINK | 1,226 | 67 |
| Map editor | WLINK | 6,596 | 124 |
| Palette and input | WLINK | 1,936 | 107 |
| Slope renderer | WLINK | 3,480 | 254 |
| PCM mixer | WLINK | 10,408 | 640 |
| Board actors, sequences and crushers | WLINK | 54,755 | 4,719 |
| Movement and collision queries | WLINK | 18,543 | 324 |
| Board paths and actor routing | WLINK | 15,145 | 1,015 |
| Wall and slope geometry | WLINK | 5,539 | 242 |
| Cache, networking and DPMI | WLINK | 11,891 | 709 |
| VESA, room and sprite renderer | WLINK | 66,654 | 3,894 |
| Rotated sprites and overhead map | WLINK | 14,135 | 612 |
| TASM rasterizer | WLINK | 5,055 | 367 |
| Startup and gameplay | WLINK | 4,497 | 274 |
| Presentation, sound and settings | WLINK | 12,888 | 576 |
| Menus, configuration and game loop | WLINK | 12,069 | 734 |
| Board updates, hit dispatch and input | WLINK | 9,176 | 633 |
| Slot transfers and board entry | WLINK | 11,382 | 538 |
| HMI drivers, timers and sampled audio | WLINK | 14,188 | 476 |
| Multiplayer gameplay and input | WLINK | 14,211 | 836 |
| Playback, spawn, teleport, ripples and RNG | WLINK | 2,968 | 137 |
| Level scripts and gameplay | WLINK | 7,441 | 532 |
| Stream and DOS file services | WLINK | 5,861 | 52 |

Each demo byte counts once. The three interpolation link orders use the same
objects. The slope, collision and geometry trials reuse the 823-byte
height query module. The renderer links the VESA services, including
the DOS cleanup callback and state reset. The overhead map calls the
polygon clipper and filler. Rotated sprites use a separate four-corner
clipper. The palette loader calls the rasterizer to set the translucency
table. Together the linked objects call 39 of the 41 TASM entries.
WCC386 compiles 70,984 bytes in one renderer object. Its first 54,569
bytes follow the demo continuously from DPMI through the neighboring
sector height query. WLINK resolves three switch tables and 24 references
to the separate 696-byte video constants. The front-end trial reuses
interpolation, input, palette and the weapon update. WLINK places all
15,194 bytes together, including the video console and CD control. It
resolves 13 configuration pointers in DATA. The menu trial links
text selection, configuration and controls to startup, shutdown and the
game loop. Both paths share eight subsystem flags. The preview and
game loop use the same player state across separate public ranges.
WLINK resolves 376 pointers outside CODE, including 311 in the keyboard
tables. The private row renderer and its preceding public remain outside
the verified ranges. The menu cache uses a temporary target for the marker return.
The HMI trial links 11 driver, timer and sample modules to the mixer
service and both PCM dispatch tables. It emits 30 DATA pointers for
the timer stack, driver services and error messages.
The script trial keeps 21 empty board hooks distinct. Gameplay dispatch,
projectiles, floating sprites, teleporters, board save and restore, loading
and status use shared game state. Temporary callbacks for boards 3 and 4
are excluded.
The stream trial links 65 entries, the DOS error table, descriptor defaults
and near-heap state. WLINK resolves allocation, release and the pointer
into the descriptor table. Support
code from CLIB3R and the test harness are excluded from this total.
The network trial includes
the two engine heap wrappers and all 15 packet exits. The multiplayer
trial links that same library to input, frame processing, packet reception,
the overlay and player synchronization. It adds 15 internal calls. The counts
exclude test callers, temporary return stubs and runtime
libraries. See the [build experiments](experiments/conventional/README.md)
for commands, verification results and the [relocation count](experiments/conventional/check_scope.py).

</details>
<!-- code-attribution:end -->

The [optional Watcom 10.0a build](docs/EXACT-BUILD.md#optional-watcom-100a-modules)
also matches the demo. It compiles thirty complete functions in
twenty-four units, including [opaque and masked walls](src/engine/wall_columns.c),
[planar text](src/engine/print_text_16.c),
[packet reception](src/fate/receive_packets.c),
[frame presentation](src/engine/nextpage.c),
[ray tracing, tag search and intersections](src/engine/hitscan.c),
the [textured map](src/engine/drawmapview.c),
[sprite rotation](src/engine/rotated_sprite.c),
[world sprites](src/engine/world_sprite.c), [sector scanning](src/engine/sector_scan.c),
[wall rendering](src/engine/wall_bunch.c), [vertical collision](src/engine/vertical_range.c),
[sliding and collision lines](src/engine/clip_lines.c),
[wall separation](src/engine/wall_push.c) and the
[gameplay frame](src/fate/render_gameplay_frame.c).
The historical build has 36,930 assembly bytes (8.907%), including
20,434 standalone (4.928%) and 16,496 inline (3.978%).
It selects no precompiled CODE (0%).
The chart's source breakdown describes the bundled build. Each profile counts
its own emitted code. Several complete historical units retain original
inline helpers where the bundled build uses smaller C fragments.

The `assembly` branch preserves the earlier assembly reconstruction.

## Project goals

Continue matching C restoration while preserving original hand assembly.
Develop a [conventional WMAKE and WLINK build](docs/HISTORICAL-LINKING.md#conventional-build-migration)
alongside the exact build. The current image still depends on a custom packer.
Switch defaults only after a clean source build generates native LE relocations
and passes every byte and regression check. The original executable belongs
only in independent verification.

## Build and documentation

- [Build and verify](docs/EXACT-BUILD.md)
- [Experimental WMAKE subsystem build](experiments/conventional/README.md)
- [Restoration progress](docs/C-RESTORATION-PROGRESS.md) and [compiler attempts](docs/C-RESTORATION-ATTEMPTS.md)
- [Binary dependencies](docs/BINARY-DEPENDENCIES.md) and [historical linking](docs/HISTORICAL-LINKING.md)
- [Executable reconstruction](docs/RECONSTRUCTION.md) and [restoration workflow](docs/RESTORATION-WORKFLOW.md)

Running the game requires the original demo assets. See [license references](BUILDLIC.TXT) and [GPL-2.0](GPL-2.0.TXT).
