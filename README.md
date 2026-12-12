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

| Attribution | Bytes | Share of code segment |
| --- | ---: | ---: |
| Compiler-generated instructions | 315,979 | 76.206% |
| Inline assembly in C objects | 20,361 | 4.911% |
| Standalone assembly | 76,801 | 18.522% |
| Unattributed instructions and tables | 1,498 | 0.361% |

Assembly accounts for **23.433%** of the 414,639-byte code segment,
including inline assembly and 5,406 bytes of tables and alignment.
The standalone count includes 768 bytes of executable interrupt thunks.
Counting only assembly instructions in CODE gives **22.129%**.
Two real-mode callbacks contain another 263 instruction bytes in DATA.
See the [restoration report](docs/C-RESTORATION-PROGRESS.md) for the
measurement details and unresolved ranges.

## Historical build

The exact build currently uses a custom packer and relocation inventory.
[Independent WLINK reproduction](docs/HISTORICAL-LINKING.md) is experimental.
A Watcom 10.0a control links restored C and symbolic Build assembly with
unmodified libraries. It reproduces the DOS prefix and the relocation order
for one engine function. The full historical link remains open.

Under the [dependency policy](docs/BINARY-DEPENDENCIES.md), verified vendor
libraries may remain permanent inputs. Extracted game objects are temporary.
The three complete Watcom font members supply 9,406 stored DATA bytes and
earn no source credit. The [direct object test](docs/BINARY-DEPENDENCIES.md#direct-use-of-build-objects)
links the unchanged historical Build engine, cache, multiplayer and raster
objects with the restored Fate timer. The [actor control](docs/BINARY-DEPENDENCIES.md#actor-control)
also links the dispatcher and four behavior routines under WLINK.
[Component accounting](docs/BINARY-DEPENDENCIES.md#component-inventory)
tracks each file byte and separates candidate matches from actual inputs.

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
