# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 296,968 | 71.621% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 93,292 | 22.500% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,272 placements and 321,347 bytes (77.50%). The marker audit measured 13,214 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 116,173 bytes (28.018%). Including unattributed ranges gives 117,671 bytes (28.379%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 23,147 fewer standalone bytes remain. These net changes include attribution updates. The 21 actor responses transfer 291 standalone bytes to C, including the signed slot loads and seven sight timers. No inline assembly was added.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. The 147 response and distance cases cover signed actor slots, timers, tile selection and live registers. Gameplay smoke was skipped.
