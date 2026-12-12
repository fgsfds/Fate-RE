# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 300,947 | 72.580% |
| Inline assembly in C objects | 22,166 | 5.346% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 112,194 bytes (27.058%). Including unattributed ranges gives 113,692 bytes (27.420%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 2,112 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. Wall projection and clipping transfer 331 inline bytes to C. The marker comparison verified 81 instruction ranges within 48 contiguous transfers. The mirror and wall changes together remove 466 inline bytes.

All 967 tooling tests, 462 fixtures and 23,359 LE fixups passed. The wall fixtures cover eight setup and sixteen clipping cases per image, including the register and stack handoff. Gameplay smoke was skipped.
