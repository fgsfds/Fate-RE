# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 290,791 | 70.131% |
| Inline assembly in C objects | 22,881 | 5.518% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,142 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,350 bytes (29.508%). Including unattributed ranges gives 123,848 bytes (29.869%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,397 fewer measured inline bytes and 16,970 fewer standalone bytes remain. These net changes include attribution updates. Measuring the formerly unresolved 154 bytes of runtime table traversal gives 111 inline bytes before and 67 after. Initializers moved 14 bytes and finalizers moved 30 bytes to C with no reverse transitions.

All 457 fixtures and 23,359 LE fixups passed. The priority fixture checks 26 scenarios on both implementations, including callback order, thresholds, missing callbacks, processed entries and segment restoration. Gameplay smoke was skipped.
