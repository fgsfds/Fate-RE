# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,185 | 69.985% |
| Inline assembly in C objects | 22,742 | 5.485% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,137 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,211 bytes (29.474%). Including unattributed ranges gives 124,454 bytes (30.015%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,536 inline bytes and 16,970 standalone bytes moved to compiler-generated C. The board visibility routine moved 122 inline bytes to C in 13 intervals. Its short branch annotation counts just the closing marker now that the neighbor mask is computed in C.

Full validation passed all 454 fixtures and checked 23,359 LE fixups. The board fixture verified 723 bytes, 38 LE bindings and four visibility scenarios. Gameplay smoke was skipped.
