# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 288,535 | 69.587% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 100,622 | 24.267% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 12,809 placements and 314,017 bytes (75.73%). The marker audit measured 12,746 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 123,861 bytes (29.872%). Including unattributed ranges gives 126,104 bytes (30.413%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 15,817 standalone bytes moved to compiler-generated C. The direct startup context supplies 1,040 field assignments and 604 register loads. The placement check verifies the value after each selected load and at each original store.

Full validation passed for 1,052 Watcom units, 453 fixtures and 23,359 LE fixups. Three initializer replays verified all 3,079 ordered writes and the return state. Gameplay smoke was skipped.
