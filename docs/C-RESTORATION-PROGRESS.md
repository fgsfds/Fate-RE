# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 302,522 | 72.960% |
| Inline assembly in C objects | 20,591 | 4.966% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 110,619 bytes (26.678%). Including unattributed ranges gives 112,117 bytes (27.040%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,687 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. The visibility routine moved 177 inline bytes to C across 44 instructions in 13 intervals. Both diagnostic marker formats agree on the remaining 78 inline bytes.

All 462 fixtures and 23,359 LE fixups passed. The visibility fixture verified 16 cases per image. Gameplay smoke was skipped.
