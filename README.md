# Fate-RE

Byte-identical reconstruction of the October 18, 1996 DOS demo of Fate.

**AI disclosure** — AI performed the entire restoration of this demo.
The original game and engine are the work of their credited authors.

The `main` branch tracks the ongoing C restoration. The
[`assembly` branch](https://github.com/fgsfds/Fate-RE/tree/assembly) preserves
the earlier assembly reconstruction.

## Restoration progress

The rebuilt executable matches **all 741,347 bytes** of the original demo,
including all 23,359 LE relocations. The C restoration is still in progress.

Both builds produce the same 414,639-byte CODE segment. The optional
[Watcom 10.0a build](docs/EXACT-BUILD.md#optional-watcom-100a-modules)
compiles seven [actor patrol functions](src/fate/actor_patrol.c), the
[sector panning loop and table](src/fate/sector_panning.c) and the entire
[input routine](src/fate/collect_input.c) from ordinary C.
The bundled build keeps the earlier C and NASM implementations for users
without that kit.

| CODE attribution (bundled 10.5) | Bytes | Percent |
| --- | ---: | ---: |
| Compiler-generated instructions | 332,160 | 80.108% |
| Inline assembly in C objects | 18,846 | 4.545% |
| Standalone assembly, tables and alignment | 62,245 | 15.012% |
| Unattributed tables and C bytes | 1,388 | 0.335% |
| **Known assembly including inline assembly** | **81,091** | **19.557%** |

The current bundled inventory has 13,595 C placements covering 352,394 bytes (84.99%).
The latest marker retry audit measured 13,579 routines and left 291 routine
bytes across 13 routines unresolved, plus 1,097 non-routine bytes unattributed.
It does not separately classify compiler-generated tables. This recovered
marker attribution without changing the standalone assembly inventory.
Treating all unattributed bytes as assembly gives a conservative remainder of
82,479 bytes (19.892%) for the bundled build. With local Watcom 10.0a modules,
the carried-forward estimate is 78,493 known assembly bytes (18.930%) and a
conservative 79,769 bytes (19.238%). It applies the three verified red/blue
instruction slices in `nextpage_`, both existing `nextpage_` tails, the
line-renderer C slices, three profile-one C slices,
the inventory-panel epilogue, the reused 52-byte BIOS setup slice, the
25-byte far-copy kernel, the 29-byte DPMI allocation slice, the 20-byte IPX
discovery guard, the profile-one short-walk range check, the two mouse-input
delta clamps, the CGA pixel-address prefix and 160 bytes of encounter tables.
The input routine now also credits the two-byte `xor esi,esi` that prepares the zero value stored in `smoothed_mouse_dx`. The exact C-generated instruction comes from the existing Watcom input context; `ESI` remains unchanged by the following delta subtraction.

The bundled build also reuses a 17-byte keyboard-turn clamp slice, three
18-byte graphics-line copy slices, and seven additional IPX slices from the existing
`serialin.obj` C context: 11-byte driver-probe argument setup, a 10-byte
driver result check, a 9-byte socket-open setup, a 17-byte peer-ID decode, a
17-byte interrupt argument setup, a 15-byte socket failure path, and a
58-byte interrupt-result and packet-copy prefix with seven data fixups. Four
bytes across the socket-open and socket-failure slices are inline `int 0x7a`
instructions; the other 133 bytes are compiler-generated. The
optional 10.0a estimate retains its last audited split for these newer slices.
The existing `collect_input_actions_context_` object also supplies an
18-byte forward upper clamp and a 27-byte strafe-left key guard. Their four
data relocations resolve to the pinned addresses; these slices are not yet
credited to the optional 10.0a estimate.
The same object now supplies a 12-byte key-action load and input-action store
with both LE relocations verified against the pinned image. The cursor context
also supplies a 10-byte signed `input_turn` load and delta scale with its LE
fixup verified. The optional 10.0a build already owns the full input routine in
C, so its estimate does not change.
The cursor object also supplies three 9-byte keyboard-choice spans for forward, strafe and turn. Their OMF relocations match the pinned LE targets; the input-selection fixture covers all three spans and the exact full-image build. This removes another 27 bytes of standalone assembly.
The same object also supplies 20 bytes of mouse-delta, button and vertical-motion loads, with all three LE relocations validated.
It also supplies a 15-byte signed forward-input delta sequence with its LE data reference validated.
A further 12 bytes store the clamped strafe input and load the next key byte, with both LE references validated.
The cursor object also contributes a 10-byte delta adjustment and two 9-byte map-coordinate operations, with both map references relocation-checked.
The existing `get_vesa_mode_info_` object also supplies a 32-byte compiler
generated copy and DPMI-call sequence inside the video DOS allocation routine;
its data relocation and both calls match the pinned image. The optional 10.0a
estimate does not credit this slice.
See the [restoration report](docs/C-RESTORATION-PROGRESS.md) for the
measurement details and unresolved ranges.

## Precompiled inputs

**No precompiled object or library supplies any of the 414,639 bytes in
the protected-mode CODE segment.** The exact build compiles C and assembles
NASM for this region. It uses no objects extracted from the game. The
following [pinned files](tools/inputs.sha256) supply **20,238 bytes
(2.730% of FATE.EXE)** outside CODE. None counts as reconstructed source.

| Input in `tools/inputs/` | What goes into FATE.EXE | Bytes | Share of file |
| --- | --- | ---: | ---: |
| `demo/dos-stub.bin` | DOS/4G launcher from `EDITART.EXE`, before the LE header | 10,832 | 1.461% |
| `watcom/lib386/dos/GRAPH.LIB` | Watcom 10.5 [font data](tools/data/matching-graphics-font-dependency.json) from `std` (2,598), `font8x8` (3,224) and `hercfont` (3,584) | 9,406 | 1.269% |

The launcher contains real-mode code. `DOS4GW.EXE` runs separately.
The [build tools](docs/EXACT-BUILD.md) and external runner contribute zero
file bytes. The rest of the file also includes generated headers, relocation
tables, padding and game data. File share and source coverage use different
denominators.

### Historical objects tested separately

The [WLINK experiments](docs/BINARY-DEPENDENCIES.md#direct-use-of-build-objects)
link four unmodified Build objects directly. Their matching ranges total
**132,731 bytes (32.011% of CODE)**. The exact build still rebuilds
these ranges from source.

| Build object | Matching CODE bytes | Share of CODE |
| --- | ---: | ---: |
| `ENGINE.OBJ` | 116,475 | 28.091% |
| `MULTI.OBJ` | 8,928 | 2.153% |
| `A.OBJ` | 5,055 | 1.219% |
| `CACHE1D.OBJ` | 2,273 | 0.548% |

The [library survey](docs/BINARY-DEPENDENCIES.md#reproducing-the-library-survey)
also found 37,565 matching CODE bytes in Watcom 10.0a `CLIB3R.LIB`,
`GRAPH.LIB` and `MATH387R.LIB`, plus 19,294 in HMI `SOSW1CR.LIB`.
Including the four objects, these alternatives cover 189,590 unique CODE
bytes (45.724%). They overlap the source totals above and earn no extra
credit.

## Historical build

The exact build currently uses a custom packer and relocation inventory.
[Independent WLINK reproduction](docs/HISTORICAL-LINKING.md) is experimental.
A Watcom 10.0a control links restored C and symbolic Build assembly with
unmodified libraries. It reproduces the DOS prefix and the relocation order
for one engine function. The [sprite blast test](docs/BINARY-DEPENDENCIES.md#sprite-blast-and-x87-control)
links four Build objects alongside restored game code. Twenty-three complete
game objects match 29,142 CODE bytes and five more match 5,620 DATA bytes.
These bytes are already included in the restoration totals. The full
historical link remains open.

The [dependency policy](docs/BINARY-DEPENDENCIES.md) permits verified
historical libraries as permanent inputs. Extracted game objects are
temporary. The [actor patrol control](docs/BINARY-DEPENDENCIES.md#actor-patrol-and-movement-control)
matches ten complete game objects (13,594 CODE bytes) and 2,431 actor
DATA bytes alongside the four external Build objects. The
[frame and table control](docs/BINARY-DEPENDENCIES.md#frame-and-table-control)
links 18 game CODE objects and one DATA object. Thirteen complete CODE
segments (6,887 bytes) and all 1,076 table bytes match the original.
[Component accounting](docs/BINARY-DEPENDENCIES.md#component-inventory)
tracks every file byte and separates candidate matches from actual inputs.

## Documentation

- [Exact build and verification](docs/EXACT-BUILD.md)
- [Unresolved compiler attempts](docs/C-RESTORATION-ATTEMPTS.md)
- [Matching assembly to C and validating the result](docs/RESTORATION-WORKFLOW.md#choosing-a-matching-c-implementation)
- [Executable layout and dependency evidence](docs/RECONSTRUCTION.md)
- [START.MAP movement and object behavior](docs/GAMEPLAY.md)
- [START dispatcher and hook](docs/START-HOOK.md)
- [wcdatool and wdump verification](docs/WCDATOOL-FULL.md)
- [Watcom 10.5 compiler recovery](docs/WATCOM-105-RECOVERY.md)

## Licenses and assets

License references include [BUILDLIC.TXT](BUILDLIC.TXT) and
[GPL-2.0.TXT](GPL-2.0.TXT). For the bundled tools, see the
[NASM license](tools/inputs/nasm/LICENSE),
[DOSBox license](tools/inputs/dosbox/COPYING.txt),
[SDL 1.2 license](https://github.com/libsdl-org/SDL-1.2/blob/release-1.2.13/COPYING),
[SDL_net 1.2 license](https://github.com/libsdl-org/SDL_net/blob/release-1.2.7/COPYING),
[Capstone 5.0.9 license](https://github.com/capstone-engine/capstone/blob/5.0.9/LICENSE.TXT),
and [Unicorn 2.1.4 license notices](https://github.com/unicorn-engine/unicorn/tree/2.1.4#license).

Running the game requires the original demo assets.
