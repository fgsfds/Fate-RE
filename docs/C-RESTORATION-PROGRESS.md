# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 294,981 | 71.142% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 95,279 | 22.979% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,347 placements and 319,360 bytes (77.02%). The marker audit measured 13,289 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 118,160 bytes (28.497%). Including unattributed ranges gives 119,658 bytes (28.858%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 21,160 fewer standalone bytes remain. These net changes include attribution updates. The 14 response paths moved 418 standalone bytes to C without adding inline assembly. The current actor sound, distance and response changes together replace 4,190 bytes across 147 placements.

All 967 tooling tests, 459 fixtures and 23,359 LE fixups passed. The 126 distance and response scenarios verify both the original and restored code, including rejected actions, timer stores and tile lookups. Gameplay smoke was skipped.
