# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 296,199 | 71.435% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 94,061 | 22.685% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,293 placements and 320,578 bytes (77.31%). The marker audit measured 13,235 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 116,942 bytes (28.203%). Including unattributed ranges gives 118,440 bytes (28.565%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 22,378 fewer standalone bytes remain. These net changes include attribution updates. Fourteen complete action switches replace the individual choice fragments and transfer 882 standalone bytes to C across 56 ranges without adding inline assembly.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. Both images passed 672 direct sound choices and 728 action dispatch cases. Gameplay smoke was skipped.
