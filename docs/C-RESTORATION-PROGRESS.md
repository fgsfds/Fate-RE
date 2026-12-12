# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,063 | 69.956% |
| Inline assembly in C objects | 22,864 | 5.514% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,137 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,333 bytes (29.503%). Including unattributed ranges gives 124,576 bytes (30.044%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,414 inline bytes and 16,970 standalone bytes moved to compiler-generated C. The permanent sprite queue now uses typed C indexing, page flags, tile dimensions and clipping bounds. The audit measured 206 inline bytes transferred to compiler-generated C in 18 intervals.

All 454 fixtures and the whole-image comparison passed with 23,359 LE fixups. The expanded sprite fixture then passed 15 cases each on the original and reconstructed routines, including wraparound and each individual coverage predicate. Gameplay smoke was skipped.
