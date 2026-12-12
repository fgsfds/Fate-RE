# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 295,317 | 71.223% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 94,943 | 22.898% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,349 placements and 319,696 bytes (77.10%). The marker audit measured 13,291 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 117,824 bytes (28.416%). Including unattributed ranges gives 119,322 bytes (28.777%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 21,496 fewer standalone bytes remain. These net changes include attribution updates. Both board loaders now use matching C for the 168-byte player slot copy. Their loop control remains in assembly. The two placements transferred 336 bytes without adding inline assembly.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. Six original and restored board initialization cases check all 16 slots, register results and the entire memory image. Gameplay smoke was skipped.
