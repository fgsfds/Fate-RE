# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 296,677 | 71.551% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 93,583 | 22.570% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,265 placements and 321,056 bytes (77.43%). The marker audit measured 13,207 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 116,464 bytes (28.088%). Including unattributed ranges gives 117,962 bytes (28.449%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 22,856 fewer standalone bytes remain. These net changes include attribution updates. The seven sight switches transferred 478 standalone bytes across 28 ranges. Together with the action switches this replaces 1,360 assembly bytes without adding inline assembly.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. Both images passed 672 direct sound choices and 1,092 switch cases. Gameplay smoke was skipped.
