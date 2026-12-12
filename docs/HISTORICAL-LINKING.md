# Historical source and linker reconstruction

## Two milestones

The [production build](EXACT-BUILD.md) already reproduces all 741,347 bytes
and 23,359 LE records. It uses a custom packer, a recovered stub and
[ordered relocation metadata](../tools/data/le-relocation-order.json).
This proves image identity. The independent historical build remains open.

Allocate roughly 80% of effort to source restoration and 20% to toolchain
research. Keep the exact pipeline usable while the experiments evolve.
Continue matching C when linking is blocked. Carry verified compiler or
layout findings back into source work early.

- Prefer credible declarations, named fields, ordinary expressions, symbolic
  calls and relocatable OMF symbols. Preserve FIXUPP records. Check natural
  code with the right ABI and optimization before using register constraints.
  Keep original assembly where provenance or instruction evidence supports it.
- Treat one-function objects, synthetic frames and register helpers as
  provisional. For example, the sector activation entry shares an assembly
  frame and uses empty register bindings. Its exact bytes and fixture results
  establish the handoff. They leave the original source form and unit open.
- Test groups of adjacent functions for shared statics, string pooling,
  public order, alignment, padding and flag consistency. Check global
  declaration order and BSS separately. Distinguish compiled sources,
  hand assembly, archive members and opaque objects in every result.
- Keep existing byte, LE binding and behavioral gates. Avoid new manual
  relocation lists, address patches or custom link transformations. Store
  experiments and maps in ignored work directories.

## Evidence from related projects

These are observations from build recipes. We did not establish complete
binary identity for either project or infer Fate's original flags from them.

| Evidence | Technique to test here |
| --- | --- |
| Redneck Rampage [MAKEFILE](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFILE) identifies Watcom 10.5, numbered C units and /5r /otexan DOS builds with variant flags. | Test adjacent routines together and compare public order, instruction selection and padding against the current /4r /s /or /bt=dos baseline. |
| [MAKEFILE.LNK](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFILE.LNK) and [MAKEFIL2.LNK](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFIL2.LNK) select DOS4G and maps. The latter changes object order, requests low code/data placement, supplies engine objects explicitly and changes the stack from 90k to 100k. | Vary link order independently of compilation order. Compare explicit objects with archive extraction. Neither stack size is evidence for Fate. |
| Blood [makefile](https://github.com/NBlood/Blood-RE/blob/main/blood/makefile) uses WCC386, WPP386 and TASM with separate profiles, including a /4r exception to /5r C++ compilation. It generates variant-specific response files with explicit drivers and libraries. | Generate responses from ordered source manifests. Keep per-unit exceptions and compare actual selected members in maps. |
| Blood [Helix makefile](https://github.com/NBlood/Blood-RE/blob/main/helix32/makefile) rebuilds a four-member WLIB archive and keeps two drivers separate. | Rebuild one available library subset from source, list members and check public resolution. A library named in a response file alone proves no source recovery. |

The recipes delegate linking to WLINK. They do not establish exact FIXUPP
contents, final LE encoding, segment alignment or the provenance of every
library. Inspect those outputs directly. Fate's pinned WCC386 10.5 is a
[working compiler](WATCOM-105-RECOVERY.md). The original assembler, linker,
CRT version, library member order, flags by unit and extender configuration
remain research questions. NASM 3.02 is a reconstruction tool.

## Reproduce the isolated link

Use the repository Python 3.12 environment on Windows and matching-decomp
2.5.14. Supply the DOS BINW WLINK.EXE from Watcom 10.5 with SHA-256
`a0f1162b3e68a80bdee2cf6d10db9b33235fb1f074146e3d0a08f928f4a1685c`.
The linker is external. Do not use the BINNT version. The tested Windows
10.5 candidate exited with access violation 0xC0000005 before producing a map.

```powershell
$rekit = "$HOME/.codex/plugins/cache/decomp-tools/matching-decomp/2.5.14/scripts/rekit.py"
python experiments/probe_wlink.py C:\WATCOM\BINW\WLINK.EXE $rekit
```

The [probe](../experiments/probe_wlink.py) stages pinned tools and
[krand.c](../src/engine/krand.c), compiles with the project defaults, and
assembles six symbolic controls using NASM -f obj. It writes a
fresh set of response files, links in one hidden DOSBox session and
waits for exit. Inspect the printed directory for OMF, responses, logs,
maps, LE files and extracted JSON. No Fate executable, layout inventory
or manually specified relocation participates in any link.

These are link-only controls using format os2 le, no default libraries
and krand_ as entry. Warning 1014 is expected because there is no stack
segment. Never execute the probe images.

| Measurement | Base | Preceding four-byte datum | Fate reference |
| --- | --- | --- | --- |
| Code object base | 0x10000 | 0x10000 | 0x10000 |
| Data object base | 0x20000 | 0x20000 | 0x80000 |
| Seed offset in data | 0 | 4 | 0x287e78 |
| Operand offsets in krand_ | 2, 12 | 2, 12 | 2, 12 |
| LE header offset | 128 | 128 | 10,832 |
| Pages | 2 | 2 | 128 |

The compiler emitted two 32-bit OMF location-9 references to _randomseed
in 20 bytes of _TEXT. WLINK resolved both to object 2 and generated type-7
LE records. Both followed the symbol when its DGROUP offset changed.
The base image uses two-byte target offsets. Fate's seed requires four.
The instruction bytes outside the two operands match. This is evidence
for automatic fixups in one function. It leaves the DOS stub, startup,
archive selection and full relocation order unresolved.

## Width, page and segment controls

All six cases use the same compiler object. The verifier reads its two
fixups, predicts page membership and checks ordered LE records, source
objects, target objects, offsets, flags and target widths.

| Control | Change and observed result |
| --- | --- |
| narrow | A preceding 65,532-byte array gives a two-byte target with flags 0. |
| wide | Increasing that array to 65,536 bytes gives a four-byte target with flags 0x10. |
| cross | Put 4,092 bytes of test code before krand_. Its first operand starts at 4,094. WLINK emits offsets 4,094 and -2 on consecutive pages, then 8 on the second page for the next operand. |
| reverse | Keep the same link order as cross but declare _DATA before _TEXT in the first object. Data becomes object 1 and code becomes object 2. The same three records move one page later. |

The padding exists only in these controlled inputs. Keep it out of the
production sources. The reverse control shows why segment declaration order
inside the first object matters even with an unchanged response file order.

For independent verification after linking, run
`python $rekit le-summary work/trial/FATE.EXE` with the actual build path.
The reference has 23,359 records and 23,350 unique object-relative sites.
Nine operands cross a page boundary. Of the target offsets, 2,058 use two
bytes and 21,301 use four. Page consistency does not establish ordering
or full file identity. Keep the raw image and relocation comparisons.

## Archive selection and reference frames

Add `--librarian C:\WATCOM\BINW\WLIB.EXE` to the command above for five
more links. Use the DOS Watcom 10.5 librarian with SHA-256
`2e8a9e945d8c739dfbf851c056fa5db985629ede05908d6ce36930c49afab3a8`.
The probe builds two archives from identical objects, checks their member
hashes and physical order, then checks the maps and ordered LE records.
With these two `-+` commands in a new library, physical order was the
reverse of command order. The names in the archive come from THEADR.

| Control | Observed object 1 source offsets and object 2 target offsets |
| --- | --- |
| eager | Naming both data objects explicitly keeps the unused word at offset 0. Seed references at 2 and 12 target offset 4. |
| lazy | Only the seed member is selected. Sites 2 and 12 target offset 0. |
| both, bothrev | The seed is selected first for either physical member order. Sites 2 and 12 target 0, then site 21 targets 4. |
| refrev | Swapping the requesting objects selects the extra member first. Site 1 targets 0. Sites 8 and 18 target 4. |

Check the OMF frame as well as the external symbol. With a plain NASM
`[_extra]` reference, the frame was `_TEXT`. WLINK placed the symbol in
object 2 but emitted an LE reference to object 1 at the same offset. Using
`[_extra wrt FLAT]` with an explicit FLAT group gives the same frame as
WCC386 and the correct object. The controls exercise these two symbols
only. Verify selection again for real archives, including any transitive
references.

## Next controls and acceptance

1. Test adjacent units and a real Watcom library. Change one ordering,
   segment alignment or grouping choice at a time. Compare SEGDEF, GRPDEF,
   PUBDEF, EXTDEF and FIXUPP with maps and linker padding. Record failures.
2. Recover startup, runtime, stub, stack and extender configuration. Test
   DOS4G responses and compare headers, objects, page maps and encoded
   relocation streams. Rebuild libraries where source is available and
   document versions and provenance of retained historical inputs.
3. Promote only after a clean checkout builds with conventional tools and
   approved libraries, without the original executable, extracted layout,
   enumerated relocation sites, targets or order, or post-link patches.
   Keep all necessary LE relocations. Verify independently afterward against
   the [pinned size and SHA-256](EXACT-BUILD.md), full bytes, relocation
   stream and repository checks. Retain inventories for verification only.
