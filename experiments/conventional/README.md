# Conventional subsystem build

This opt-in trial uses WMAKE to build five complete C objects and link
three DOS/4G images. The [exact game build](../../docs/EXACT-BUILD.md)
remains the default. These small images exercise symbol resolution.
**Do not run them.** The caller, BSS storage and two shared exits are
test support, with no game logic or initialization behind them.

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

## Provenance and open work

The bundled DOS WCC386 uses `/4r /s /or /bt=dos` for restored sources.
Only the test caller uses `/os`. WASM 10.5 assembles the two temporary
symbolic returns. The linker resolves them in each trial without fixup
patches. The test assembler and exits do not establish the original
assembler or the owners of the shared epilogues.

[Common link options](common.rsp) select `system dos4g` through the
pinned `WLINK.LNK` and `WLSYSTEM.LNK`. WLINK uses the supplied `WSTUB.EXE`.
The bundled `CLIB3R.LIB` supplies ten members including `cstrt386` and
`cmain386`. The exact member list is checked by the verifier. WLINK 10.5
warned 1008 and still produced output when `MATH387R.LIB` was absent.
The clean trial stages it and `EMU387.LIB`. Neither supplies a selected
member in these maps.

The full game still needs its own source and data boundaries, startup,
shared returns, subsystem order, alignment, stub and relocation stream.
See the [promotion criteria](../../docs/HISTORICAL-LINKING.md#default-build-acceptance).
