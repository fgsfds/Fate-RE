# Intact Watcom 10.5 recovered from installer packages

## Root cause and recovery

The Watcom 10.5 installation disc contains an alternate copy of the
compiler in its floppy installation packages. DISKIMGS/DISK01/SETUP.INF maps
DISK02/PCK00017.1 plus DISK03/PCK00017.2 to wcc386.exe. Concatenated size: 357439.
Its SHA-256 is
`ee1b23125a9ab9a491df621e9d48dcadecfa82c617bf7844616ffc1bc7291463`.

The WPACK header has signature 0x2403, version 1.1, one file and a 27-byte info
record at offset 357412. That record describes a 567558-byte wcc386.exe with
compressed data beginning at offset 12. CRC-32 of the compressed payload is
0x4e91cf76, exactly its stored CRC.

Decoded compiler SHA-256:
`1b97a68f7b8a3efd89b05f64ce99836b1e533f398699305f96dc423254939d6a`.
Its first 65536 bytes exactly equal the ordinary BINW/WCC386.EXE on the disc.
Thus the earlier ordinary file really is a truncated compiler, not merely a
missing-installation hypothesis. The intact packaged file identifies itself as
Watcom C32 10.5 and compiles successfully under DOSBox.

## Reproduction and decoder provenance

Extract the two PCK files from the pinned ISO to reference/watcom105-full,
preserving their DISKIMGS/DISK02 and DISK03 paths. Obtain official decoder sources
from https://github.com/open-watcom/open-watcom-v2 at commit
`29a0323978834da7599500a1ed208fa4303f2ea5` in reference/open-watcom-v2.
Only bld/wpack is needed by the recovery utility.
The utility defaults to `C:/msys64/mingw64/bin/gcc.exe`. Use `--cc` to
specify another GCC installation.

```powershell
python tools/recover_watcom105.py
```

The recovery utility checks the package hash, record fields, compressed CRC and
official decoder source hashes. It builds the decoder core with its original
stable quicksort (equal-length code ordering matters), using GCC with bounded
file I/O. It retains the upstream license in generated scratch source and checks
the complete recovered compiler hash before writing the usable reference copy.
The exact build bundles the recovered compiler. The generated decoder
source stays in the working directory.

The original DOS loader W32RUN.EXE SHA-256 is
`f3b2864d171319728baaf95c1188e7b98d5b9ce2bb13768b5272e3ec5c94f4f4`.
It is copied from the verified disc, checked and used alongside the compiler.
The recovery utility and the DOS compiler were both executed successfully.

## Installation inputs

Extract the Watcom 10.5 CD to `reference/watcom105-full`, including its
`DISKIMGS` and `LIB386/DOS` directories. The verified distribution archive has
SHA-256 `57a0d9ef63e51c9a9ee443664f54e46589019fc43b882997a290fef1076da677`.
The recovery tool writes the checked DOS compiler and loader under
`reference/watcom105-recovered/binw`.
[Watcom 10.5 distribution](https://winworldpc.com/product/watcom-c-c/105)

Place the Windows DOSBox 0.74-3 installation under `reference/dosbox`, with
`DOSBox.exe`, `SDL.dll`, and `SDL_net.dll` together. The checked
Windows executable has SHA-256
`dcfd46fa521f5ce89dce3bf026056f3a1d15533f80321ee887403e30d7949f5e`.
The driver mounts its generated build directory and runs the compiler there.
[DOSBox 0.74-3 Windows distribution](https://sourceforge.net/projects/dosbox/files/dosbox/0.74-3/)

The [exact build](EXACT-BUILD.md) ships the recovered compiler and DOSBox.
The external inputs above reproduce the compiler recovery.

## Comparing runtime objects

With Watcom 11.0c installed under `reference/watcom110c`, use its WLIB to
extract members from both pinned runtime libraries. Set `$original` to the
demo executable as shown in the [build guide](EXACT-BUILD.md).

```powershell
$wlib = 'reference/watcom110c/binnt/wlib.exe'
New-Item -ItemType Directory -Force work/clib105, work/clib110c | Out-Null
& $wlib '-d=work/clib105' -x reference/watcom105-full/LIB386/DOS/CLIB3R.LIB
& $wlib '-d=work/clib110c' -x reference/watcom110c/LIB386/DOS/CLIB3R.LIB
python tools/research_startup.py $original --output work/startup.json
python tools/compare_runtime_core.py $original --output work/runtime-core.json
```

These reports record runtime member provenance, startup bindings, and the
matching bytes in the selected runtime routines.

## Compiler version evidence

The recovered compiler identifies itself as 10.5. This establishes the
compiler used by the bundled build. The original game's compiler version
remains unconfirmed.

Two generic extended-number store sequences match the original under both
Watcom 10.0a and 10.5. The comparison excludes the compiler's trailing RET
because the original continues into surrounding code. These sequences
therefore cannot distinguish the two versions. The probe does not contribute
to restoration coverage.

With the original demo and a local DOS Watcom 10.0a kit, reproduce the
comparison with the following command.

```powershell
python tools/compare_watcom_runtime_probes.py $original C:\WATCOM100A
```

The report is written under `work/watcom-runtime-probes`. It records source
hashes, compiler pins and matching body hashes. A version claim would require
additional distinguishing evidence.

## Watcom 11.0c comparison

The Windows-hosted 11.0c compiler built all 1,169 units in the snapshot
with the five-function `gamekeys` object. The trial staged the same flat
source tree in a separate directory, kept each unit's DOS flags and ran
`binnt/wcc386.exe` once per unit. Both version pins are SHA-256.

| File | Digest |
| --- | --- |
| `wcc386.exe` | `61b3b0e0084522c8f9e9f9673f19a45b4f17fdd20cf06bbf39d11c9f9a187db2` |
| `wccd386.dll` | `30f8b9bdbac0b413e574f805e706c6cca7b9e76d36051551e32691200805eca3` |

The comparison pairs DOS basenames with the bundled 10.5 control. For
each nonempty CODE segment in SEGDEF order, compare its definition, bytes,
public names and offsets, and ordered symbolic fixups including addends
and frames. The totals include ten compilations with warnings.

| Result | Units | With warnings |
| --- | ---: | ---: |
| Same CODE and symbolic records | 571 | 2 |
| Same total CODE size, different contents | 92 | 0 |
| Different total CODE size | 469 | 8 |
| Neither object has nonempty CODE | 37 | 0 |

`initseq` matched all 18,114 bytes. The weapon animation object retained
its 1,307-byte length but changed instructions. `gamekeys` shrank from
1,078 to 1,047 bytes. These are compiler controls only. Overlapping trials
and private compiler contexts prevent summing their bytes as game coverage.
The 11.0c kit remains optional and supplies no production inputs.

### Whole save and load routines

Two later controls use [save_game.c](../src/fate/save_game.c) with
`/4r /s /or /bt=dos`, adding `/dLOAD_GAME` for the reader. They are
separate from the 1,169-unit comparison above.

| Routine | 10.0a and 10.5 bytes | 11.0c bytes | OMF fixups | LE pointers |
| --- | ---: | ---: | ---: | ---: |
| `read_game_data_` | 5,432 | 5,430 | 498 | 254 |
| `write_game_data_` | 5,409 | 5,405 | 495 | 253 |

The two 10.x compilers agree on every CODE byte and ordered fixup.
11.0c retains the fixup counts but changes the records. The LE column
counts the verified 10.x DATA pointers. The other 486 OMF fixups are
relative calls.

In a combined trial both 10.x compilers shared a return path, shrinking
the writer by 29 bytes. A 10.5 `/zm` trial kept both bodies but the object
listed the writer's nonempty segment first. Two ordinary translation units
keep the field order in one source and let the linker order the routines.
Computing the message delay separately and keeping the two address terms
local to the restore loop reproduced both schedules without inline code.

The [round-trip check](../tools/check_game_save.py) exercises 237 transfers
per successful path, including the linked crusher wrappers. It models file
I/O and player initialization, checks failed opens and partial animation
tables, and covers empty and maximum-sized maps. The 55 previous pieces
remain independent controls. Replacing their placements with two complete
routines changes the routine count and leaves byte ownership unchanged.

### Original Watcom 11.0 comparison

The original 1997 DOS compiler is a separate control from 11.0c. It was
worth checking because it reproduced the full Build engine and cache in
the Deer-RE source comparison. The Fate trial used the same flat staged
sources and per-unit flags as the bundled 10.5 build at `969ecd65`. It ran
the DOS tools in an isolated directory and used no 11.0 game objects as
production inputs.

| File | SHA-256 |
| --- | --- |
| `BINW/WCC386.EXE` | `ffb9d956b1e0832a0c1c8e0f980915797562e6e33e32b744cf1f50a48e9bdf68` |
| `BINW/W32RUN.EXE` | `7fadea2e43a3b9ac9a7bfad479670f4cdd0203a3a8533b3f79f1ff2828898ade` |

| Result against the 10.5 control | Units | With warnings |
| --- | ---: | ---: |
| Same CODE and symbolic records | 638 | 2 |
| Same total CODE size, different contents | 105 | 2 |
| Different total CODE size | 390 | 6 |
| Neither object has nonempty CODE | 37 | 0 |
| Rejected by compiler | 1 | 0 |

The screen covered 1,171 units, including the two new slot routines.
`initseq` retained 18,114 bytes. `gamekeys` grew to 1,088 bytes and
`wanim` grew to 1,371. The reader and writer were two and four bytes
short respectively. The 14-byte `rtfmtfp.obj` was rejected. The compiler
printed E1121 and E1119 **after** its zero-error summary. Check the DOS
exit status and full diagnostic log before counting any objects from
`omf-screen`. A matching control does not establish the compiler release
used for the original game.
