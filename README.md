# Fate-RE

Reconstruction of the October 18, 1996 DOS demo of Fate.

AI performed the entire restoration. The original game and engine are the work of their credited authors.

## Restoration

**100% binary match.** The rebuilt DOS executable matches all 741,347 bytes
of the demo, including 23,359 LE relocation records. Source recovery continues
on `main`. All percentages in the chart use the demo's CODE segment as the denominator.

<!-- code-attribution:start -->
![Restored C, remaining assembly, precompiled libraries and conventional build coverage](docs/restoration-progress.svg)

**Remaining assembly 6.387%** (26,482 bytes) · **Precompiled libraries 2.191%** (9,084 bytes)

<details>
<summary>CODE attribution and precompiled libraries</summary>

Of 414,639 CODE bytes, the default build uses 11,350 standalone assembly bytes
(2.737%, including tables and alignment) and 15,132 inline bytes
(3.649%). Together they make up the remaining assembly.

C generated **373,742 instruction bytes (90.137%)**.
Compiler tables and alignment account for 5,331 more bytes.
All CODE bytes are now accounted for.

Precompiled CODE comes from Watcom GRAPH.LIB (3,035), Watcom CLIB3R.LIB (1,172), Watcom EMU387.LIB (4,877).
These bytes count separately from both assembly and restored C.
The [complete library members](docs/BINARY-DEPENDENCIES.md#complete-library-matches) match 18,942 CODE bytes.
Our source supplies the other 9,858 bytes of those members.

**Initialized DATA** is tracked separately. [C objects and assembly](docs/RECONSTRUCTION.md)
supply 90,298 and 5,227 bytes respectively. GRAPH.LIB supplies
9,406 bytes of font data outside CODE.

</details>

<details>
<summary>How the WMAKE and WLINK trials were counted</summary>

WMAKE built 287,020 distinct CODE bytes (69.222%).
WLINK placed 287,020 of those bytes (69.222% of demo CODE)
in isolated DOS/4G executables with native LE relocations.
The table counts each demo byte once, even when several trials use it.

The linked ranges contain **16,770 of 22,549 unique LE relocation
sites in demo CODE (74.371%)**. This measures the
subsystems tested with WLINK. The full executable still uses Python to
place the objects and emit all 23,359 LE records. Cross-page records
count once per site. The 801 sites outside CODE are excluded.

| Source group | Verified through | Distinct bytes added | LE sites added |
| --- | --- | ---: | ---: |
| Interpolation and engine primitives | WLINK | 1,226 | 67 |
| Map editor | WLINK | 6,593 | 124 |
| Palette and input | WLINK | 1,936 | 107 |
| Slope renderer | WLINK | 3,480 | 254 |
| PCM mixer | WLINK | 10,408 | 640 |
| Board actors, sequences and crushers | WLINK | 54,755 | 4,719 |
| Movement and collision queries | WLINK | 18,543 | 324 |
| Board paths and actor routing | WLINK | 15,145 | 1,015 |
| Wall and slope geometry | WLINK | 5,539 | 242 |
| Cache, networking and DPMI | WLINK | 11,891 | 709 |
| VESA, room and sprite renderer | WLINK | 59,843 | 3,518 |
| Rotated sprites and overhead map | WLINK | 14,135 | 612 |
| TASM rasterizer | WLINK | 5,055 | 367 |
| Startup and gameplay | WLINK | 4,497 | 274 |
| Presentation, sound and settings | WLINK | 12,888 | 576 |
| Menus, configuration and game loop | WLINK | 12,069 | 734 |
| Board updates, hit dispatch and input | WLINK | 9,176 | 633 |
| Slot transfers, board entry and reciprocal | WLINK | 11,442 | 543 |
| HMI drivers, timers and sampled audio | WLINK | 14,188 | 476 |
| Multiplayer gameplay and input | WLINK | 14,211 | 836 |

Each demo byte counts once. The three interpolation link orders use the same
objects. The slope, collision and geometry trials reuse the 823-byte
height query module. The renderer links the VESA services, including
the DOS cleanup callback and state reset. The overhead map calls the
polygon clipper and filler. Rotated sprites use a separate four-corner
clipper. The palette loader calls the rasterizer to set the translucency
table. Together the linked objects call 38 of the 41 TASM entries.
The renderer reuses the cache, exit and DPMI routines, engine heap,
geometry and slope modules, `inside` and `clipinsideboxline`. Its new library members
are `getangle`, `updatesector` and `clipinsidebox`. The front-end trial reuses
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
