# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 294,563 | 71.041% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 95,697 | 23.080% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,333 placements and 318,942 bytes (76.92%). The marker audit measured 13,275 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 118,578 bytes (28.598%). Including unattributed ranges gives 120,076 bytes (28.959%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 20,742 fewer standalone bytes remain. These net changes include attribution updates. The two axis calculations moved 544 standalone bytes to C across 28 placements with no new inline assembly.

All 459 fixtures and 23,359 LE fixups passed. The distance fixture covers 126 cases on both paths including exact limits, rejected actions and wrapping coordinates. Gameplay smoke was skipped.
