# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 299,279 | 72.178% |
| Inline assembly in C objects | 22,632 | 5.458% |
| Standalone assembly | 91,230 | 22.002% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,323 placements and 323,409 bytes (78.00%). The marker audit measured 13,265 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 113,862 bytes (27.461%). Including unattributed ranges gives 115,360 bytes (27.822%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,646 fewer measured inline bytes and 25,209 fewer standalone bytes remain. These net changes include attribution updates. The actor visibility paths transfer 1,453 standalone bytes to C across 28 placements without adding inline assembly. Scratch operations using EBP stay in assembly.

All 967 tooling tests, 461 fixtures and 23,359 LE fixups passed. The visibility fixture exercises 84 cases on each image with controlled engine calls, timer wraparound and angle boundaries. Gameplay smoke was skipped.
