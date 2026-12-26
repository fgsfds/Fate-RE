# Fate-RE

Reconstruction of the October 18, 1996 DOS demo of Fate.

AI performed the entire restoration. The original game and engine are the work of their credited authors.

## Restoration

**100% binary match.** The rebuilt DOS executable matches all 741,347 bytes
of the demo, including 23,359 LE relocation records. Source recovery continues
on `main`. The table shows each measure as a share of the demo's CODE segment.
The source figures use the **Default (10.5)** build.

<!-- code-attribution:start -->

| Measure | Share of CODE | Progress |
| --- | ---: | --- |
| Restored C | **90.523%** | `█████████████████████▊░░` |
| ASM to reconstruct | **1.090%** | `▎░░░░░░░░░░░░░░░░░░░░░░░` |
| ASM to keep | **7.101%** | `█▊░░░░░░░░░░░░░░░░░░░░░░` |
| WMAKE / WLINK | **79.476%** | `███████████████████▏░░░░` |
| Precompiled libraries | **0.000%** | `░░░░░░░░░░░░░░░░░░░░░░░░` |

<details>
<summary>Default and mixed builds, assembly and precompiled libraries</summary>

**Default (10.5)** uses the Watcom compiler included in this repository.
Of 414,639 CODE bytes, 19,411 standalone assembly bytes
(4.681%, including tables and alignment) and 14,553 inline bytes
(3.510%) make up the remaining assembly.
Together they account for **8.191%** (33,964 bytes).

**ASM to keep** covers 29,443 bytes supported by [historical assembly](docs/RECONSTRUCTION.md#when-to-keep-assembly)
or matching inline helpers, including their tables and alignment.
**ASM to reconstruct** covers the remaining 4,521 bytes,
including runtime code still under review for a verified library match.
WMAKE / WLINK measures the share compiled and linked in subsystem trials.
It overlaps the source rows.

**Restored C** counts 375,344 instruction bytes (90.523%).
It excludes precompiled libraries, inline and standalone assembly, tables and alignment.
Compiler tables and alignment account for 5,331 more bytes.
All CODE bytes are now accounted for.

Precompiled libraries supply **0 CODE bytes** (0.000%).
The [complete library members](docs/BINARY-DEPENDENCIES.md#complete-library-matches) match 18,844 CODE bytes.
Both profiles build every matched byte from source.
The [optional comparison](docs/EXACT-BUILD.md#watcom-105-without-precompiled-code) selects library CODE only in place of standalone assembly.

**Initialized DATA** is tracked separately. [C objects and assembly](docs/RECONSTRUCTION.md)
supply 91,445 and 4,080 bytes respectively. GRAPH.LIB supplies
9,406 bytes of font data outside CODE. The DOS/4G stub is also a separate binary input.

**[Mixed (10.5 + 10.0a)](docs/EXACT-BUILD.md#optional-watcom-100a-modules)**
recompiles 31 functions in 25 complete units with Watcom 10.0a.
The other C units still use 10.5. Both builds match the same demo byte for byte.

It uses **35,328 assembly bytes (8.520%)**,
including 19,411 standalone (4.681%)
and 15,917 inline (3.839%).
Precompiled libraries supply 0 CODE bytes (0%).
The 10.0a units use 1,364 more inline assembly bytes.

</details>

<details>
<summary>How the WMAKE and WLINK trials were counted</summary>

WMAKE built 329,538 distinct CODE bytes (79.476%).
WLINK placed 329,538 of those bytes (79.476% of demo CODE)
in isolated DOS/4G executables with native LE relocations.
The table counts each demo byte once, even when several trials use it.

The linked ranges contain **18,402 of 22,549 unique LE relocation
sites in demo CODE (81.609%)**. This measures the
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
| Stream and DOS file services | WLINK | 7,331 | 54 |
| String and memory functions | WLINK | 1,255 | 10 |
| x87 emulator, startup and hooks | WLINK | 13,771 | 443 |
| DOS vectors and stream formatting | WLINK | 297 | 4 |
| Arguments, environment and x87 detection | WLINK | 766 | 32 |
| Stack checks and x87 setup | WLINK | 111 | 4 |
| Near-heap growth and program break | WLINK | 1,824 | 45 |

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
The stream trial links 78 entries, the DOS error table, descriptor defaults
and near-heap state. WLINK resolves allocation, release, the descriptor
pointer and both references to the interrupt vector table. The total
excludes the test harness, CLIB3R support code and linker padding.
The string trial links 21 CODE modules without a runtime library. It
shares 299 bytes with the stream trial, including both assembly fills.
The menu trial also links the x87 emulator and its two startup callbacks
from a source-built library. The exact build keeps its existing C for
these ranges. This link adds no restored C credit.
The front end links both near-heap members from a source-built archive.
Both calls to the break handler resolve to the same entry. WLINK
emits all 45 heap sites without using the exact builder.
The network trial includes
the two engine heap wrappers and all 15 packet exits. The multiplayer
trial links that same library to input, frame processing, packet reception,
the overlay and player synchronization. It adds 15 internal calls. The counts
exclude test callers, temporary return stubs and precompiled library
code. See the [build experiments](experiments/conventional/README.md)
for commands, verification results and the [relocation count](experiments/conventional/check_scope.py).

</details>
<!-- code-attribution:end -->

The `assembly` branch preserves the earlier assembly reconstruction.

## Project goals

Continue matching C restoration while preserving original hand assembly.
Keep **0% precompiled CODE** in both exact builds. Prefer verified
[source-built libraries](docs/BINARY-DEPENDENCIES.md) wherever possible.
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
