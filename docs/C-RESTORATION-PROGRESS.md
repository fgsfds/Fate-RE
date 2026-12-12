# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 289,823 | 69.898% |
| Inline assembly in C objects | 23,104 | 5.572% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,137 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,573 bytes (29.561%). Including unattributed ranges gives 124,816 bytes (30.102%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,174 inline bytes and 16,970 standalone bytes moved to compiler-generated C. The EGA split glyph paths moved 135 inline bytes to compiler-generated C. The aligned loop, controller I/O and selected stack and shift operations still use assembly.

Full validation passed for 1,052 Watcom units, 454 fixtures and 23,359 LE fixups. The EGA fixture checked 44 cases against both the original and rebuilt routine. Gameplay smoke was skipped.
