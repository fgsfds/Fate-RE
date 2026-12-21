# Fate-RE

Reconstruction of the October 18, 1996 DOS demo of Fate.

AI performed the entire restoration. The original game and engine are the work of their credited authors.

## Restoration

The rebuilt DOS executable matches all 741,347 bytes of the demo, including
23,359 LE relocation records. Source recovery continues on `main`.

<!-- code-attribution:start -->
**Known assembly remaining 10.349%** of 414,639 CODE bytes.
This includes 24,843 standalone bytes (5.991%, including tables and alignment)
and 18,068 inline bytes (4.358%).

C generated **369,006 instruction bytes (88.995%)**.
Compiler tables and alignment account for 2,722 more bytes.
All CODE bytes are now accounted for.

The default build uses **10,282 bytes (2.480%)** of precompiled CODE
from Watcom GRAPH.LIB (3,067), Watcom CLIB3R.LIB (1,172), Watcom EMU387.LIB (6,043).
These bytes are included in the standalone total and receive no C credit.
GRAPH.LIB also supplies 9,406 bytes of font data outside CODE.
<!-- code-attribution:end -->

The [optional Watcom 10.0a build](docs/EXACT-BUILD.md#optional-watcom-100a-modules)
also matches the demo. It compiles twenty-eight complete functions in
twenty-five units, including [opaque and masked walls](src/engine/wall_columns.c),
[planar text](src/engine/print_text_16.c),
[packet reception](src/fate/receive_packets.c),
[frame presentation](src/engine/nextpage.c),
[ray tracing](src/engine/hitscan.c), [tagged object search](src/engine/neartag.c),
the [textured map](src/engine/drawmapview.c),
[sprite rotation](src/engine/rotated_sprite.c),
[world sprites](src/engine/world_sprite.c), [sector scanning](src/engine/sector_scan.c),
[wall rendering](src/engine/wall_bunch.c), [vertical collision](src/engine/vertical_range.c),
[sliding and collision lines](src/engine/clip_lines.c),
[wall separation](src/engine/wall_push.c) and the
[gameplay frame](src/fate/render_gameplay_frame.c).
The historical build has 10.527% known assembly, including 4.643% inline.
The percentages above describe the bundled build. Each profile counts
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
