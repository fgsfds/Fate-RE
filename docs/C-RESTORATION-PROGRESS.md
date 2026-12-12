# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 302,063 | 72.850% |
| Inline assembly in C objects | 21,050 | 5.077% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 111,078 bytes (26.789%). Including unattributed ranges gives 112,576 bytes (27.150%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,228 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. Screen text rendering moved 271 inline bytes to C across 74 instructions in 26 intervals. Both diagnostic marker formats agree on the remaining 29 inline bytes in this routine.

All 462 fixtures and 23,359 LE fixups passed. The screen text fixture verified 12 cases per image. Gameplay smoke was skipped.
