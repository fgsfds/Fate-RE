# Binary dependencies and source ownership

## What can ship in a final build

Keep the [exact build](EXACT-BUILD.md) working during the move to
[conventional linking](HISTORICAL-LINKING.md). A byte-identical executable,
a source reconstruction and an independent historical link are separate
results.

| Component | Required end state |
| --- | --- |
| Fate game logic, content and data | Rebuild readable C, symbolic assembly and declared data from source. Replace every provisional extract. |
| Build engine, cache and multiplayer | Prefer the closest verified historical sources. Preserve attribution and [Build terms](../BUILDLIC.TXT). Use precompiled snapshots to test versions and ABI. |
| Original hand assembly | Preserve the symbolic routines and data. Emit relocatable objects, including the original instruction encodings, ABI, alignment and patchable operands. |
| Assembly standing in for compiled code | Continue restoring readable C for owned code. Keep inline instructions visible in the accounting. |
| Compiler runtime, standard, graphics, audio and other SDK libraries | An authentic unmodified matching binary can remain permanently when its use is authorized. Prefer that to reimplementing the library. Reconstruct missing portions when necessary. |
| DOS extender and loader | Prefer the authentic stub processed by the vendor linker and the matching runtime. Distinguish an external runner from bytes inside the executable. |
| Unknown material | Record the range and unresolved evidence. Investigate before assigning a vendor, an original language or source credit. |

A game object lifted from an executable, wrapped in OMF, manufactured for a
link test or represented as opaque byte literals remains temporary. Keep
such inputs in ignored research stages. Record owner, extraction method,
hash, exact scope, missing symbols, replacement task and deletion test.
Block final acceptance while any such dependency is required. Rebuilding a
source unit into a library preserves its source attribution. An OBJ suffix,
an archive entry or a matching checksum alone cannot establish origin.

## Admission and accounting

1. Identify the package, release, patch level, distribution, source or
   supplier status, use terms and SHA-256. Pin configuration, archive,
   member ordinal and payload, including aliases and duplicate names.
   Record compiler flags and segment declarations when known. Mark
   inferences and missing information explicitly.
2. Compare the complete initialized segment. Check public and local symbols,
   calls, ABI, globals, data layout, initializers, BSS, frames, FIXUPP and
   encoded LE records. Use other releases as controls. Correlate inferred
   names across modules and explain competing matches.
3. Link in a separate stage using original libraries, ordinary objects and
   WLINK. Check the actual map, unrequested transitive members, padding and
   order. Keep the original image and extracted placement and relocation
   metadata out of generation. Compare independently afterward.
4. Keep the current owner until the replacement passes whole-image size,
   SHA-256, raw byte and relocation comparisons and the repository gate.
   Remove its old placement and credit in the same change. Verify clean
   builds independently before retiring the packer.
5. Count every stored byte once per build. Separate generated instructions,
   inline and standalone assembly, non-instruction tables and alignment,
   vendor inputs, temporary binary objects and unknowns. Report original
   language evidence separately from current implementation. Keep any
   unmeasured spans visible. Neither candidates nor reused binaries earn
   source credit. Never add overlapping matches or virtual BSS to file size.

Check use and redistribution permissions for each historical package.
Possession, an upstream repository and a hash identify inputs without
granting a redistribution license. Keep research packages outside Git.
Preserve the existing notices and obtain the necessary permissions before
adding or publishing vendor material. These experiments add no binary
packages to the checkout.

## What the comparison projects establish

- Redneck Rampage's [first response](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFILE.LNK)
  searches BUILD.LIB, AUDIO_WF.LIB and MACT386.LIB. The
  [alternate response](https://github.com/NBlood/Redneck-Rampage-RE/blob/main/MAKEFIL2.LNK)
  names separate engine, cache, assembler and multiplayer objects, plus
  libraries such as SOSW1CR.LIB with FILE directives. Compare the actual
  selection and order when moving an archive member to an explicit object.
- Blood's [QTools](https://github.com/NBlood/Blood-RE/blob/main/qtools/makefile)
  and [Helix](https://github.com/NBlood/Blood-RE/blob/main/helix32/makefile)
  makefiles create WLIB archives from build outputs. The
  [game makefile](https://github.com/NBlood/Blood-RE/blob/main/blood/makefile)
  combines those with explicit drivers, engine and variant-specific
  objects, graphics, audio and SDK libraries. Trace the rules producing
  each object and retain source-built libraries in the source count.

The recipes demonstrate useful layouts. Their dependency choices, exact
identity, license rights and the origin of unexplained objects need separate
evidence. No Fate-specific extraction is legitimized by another project's
link recipe.

## Production dependencies

- The [font inventory](../tools/data/matching-graphics-font-dependency.json)
  pins the available Watcom 10.5 GRAPH.LIB and three full members.
  The same member hashes occur in the tested Watcom 10.0 GRAPH.LIB.
  The 2,598-byte standard font, 3,224-byte 8x8 member and 3,584-byte
  Hercules font provide 9,406 bytes of stored DATA. The 8x8 member has two
  segment-local 80386 FIXUPP entries and fourteen trailing zero bytes.
  [The reader](../tools/graphics_font_dependency.py) binds both from the
  member, including its addends, and checks the complete payload and LE
  targets. This retired two assembly fragments and moved 22 bytes from
  source DATA to dependency DATA. The packer still encodes the ordered LE
  table. The independent link lets WLINK generate those references.
- The [DOS prefix](RECONSTRUCTION.md) currently comes from a pinned
  10,832-byte image. Watcom 10.0a WSTUB.EXE is 10,822 bytes before linking.
  WLINK produces the exact prepared prefix without any game image. The
  bundled DOS4GW.EXE matches the tested distribution by SHA-256 and is a
  separate executable. It contributes zero bytes to FATE.EXE.
- Production CODE still comes from the repository's source inventories.
  Reconstructed runtime code stays in the measured implementation totals
  while it is built. Treat compatible library members as alternatives
  until they actually replace those sources in the production link.
