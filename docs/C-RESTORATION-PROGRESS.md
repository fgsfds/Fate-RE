# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 297,826 | 71.828% |
| Inline assembly in C objects | 22,632 | 5.458% |
| Standalone assembly | 92,683 | 22.353% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,295 placements and 321,956 bytes (77.65%). The marker audit measured 13,237 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 115,315 bytes (27.811%). Including unattributed ranges gives 116,813 bytes (28.172%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,646 fewer measured inline bytes and 23,756 fewer standalone bytes remain. These net changes include attribution updates. The sight and action state updates transfer 609 standalone bytes across 23 placements, preserving the existing inline count.

All 967 tooling tests, 460 fixtures and 23,359 LE fixups passed. The sound fixture covers 1,890 cases on each image, including 126 silent and played state transitions. Gameplay smoke was skipped.
