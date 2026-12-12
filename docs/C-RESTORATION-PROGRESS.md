# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 301,514 | 72.717% |
| Inline assembly in C objects | 21,599 | 5.209% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 111,627 bytes (26.921%). Including unattributed ranges gives 113,125 bytes (27.283%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 2,679 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. The texture projection and horizontal flip paths move 232 inline bytes to C across 64 instructions in 36 contiguous intervals. Together with flat wall projection this removes 567 inline bytes.

All 967 tooling tests, 462 fixtures and 23,359 LE fixups passed. Eleven texture projection cases per image exercise the restored code. Gameplay smoke was skipped.
