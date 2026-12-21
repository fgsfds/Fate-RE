# Fate-RE

Reconstruction of the October 18, 1996 DOS demo of Fate.

AI performed the entire restoration. The original game and engine are the work of their credited authors.

## Restoration

**100% binary match.** The rebuilt DOS executable matches all 741,347 bytes
of the demo, including 23,359 LE relocation records. Source recovery continues
on `main`. All percentages in the chart use the demo's CODE segment as the denominator.

<!-- code-attribution:start -->
![Restored C instructions, assembly and conventional build coverage](docs/restoration-progress.svg)

<details>
<summary>CODE attribution and precompiled libraries</summary>

**Known assembly remaining 9.156%** of 414,639 CODE bytes.
This includes 22,795 standalone bytes (5.498%, including tables and alignment)
and 15,168 inline bytes (3.658%).

C generated **371,906 instruction bytes (89.694%)**.
Compiler tables and alignment account for 4,770 more bytes.
All CODE bytes are now accounted for.

The default build uses **10,282 bytes (2.480%)** of precompiled CODE
from Watcom GRAPH.LIB (3,067), Watcom CLIB3R.LIB (1,172), Watcom EMU387.LIB (6,043).
These bytes are included in the standalone total and receive no C credit.
GRAPH.LIB also supplies 9,406 bytes of font data outside CODE.

</details>

<details>
<summary>How the WMAKE and WLINK trials were counted</summary>

WMAKE built 133,924 distinct CODE bytes (32.299%).
WLINK placed 107,025 of those bytes (25.812% of demo CODE)
in isolated DOS/4G executables with native LE relocations. The other
trials stop at source-built WLIB archives.

The linked ranges contain **6,994 of 22,549 unique LE relocation
sites in demo CODE (31.017%)**. This measures the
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
| Board actors and object sequences | WLINK | 50,417 | 4,535 |
| Movement and collision queries | WLINK | 15,359 | 242 |
| Board path initializers | WLINK | 13,259 | 839 |
| Wall and slope geometry | WLINK | 4,347 | 186 |
| Shared engine returns | WLIB | 15,493 | — |
| Walls and EGA text | WLIB | 6,909 | — |
| Startup and gameplay | WLIB | 4,497 | — |

Each demo byte counts once. The three interpolation link orders use the same
objects. The slope, collision and geometry trials reuse the 823-byte
height query module. Geometry also reuses the renderer and its two
support functions. The 225 bytes of
`clipinsideboxline` count under collision once linked. The counts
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
The historical build has 9.342% known assembly, including 3.952% inline.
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
