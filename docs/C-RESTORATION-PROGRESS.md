# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 274,379 | 66.173% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 114,778 | 27.681% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,228 placements and 299,861 bytes (72.32%). The marker audit measured 10,165 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 138,017 bytes (33.286%). Including unattributed ranges gives 140,260 bytes (33.827%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 1,661 standalone bytes moved to compiler-generated C. The actor initializer now uses 101 additional compiled stores with their index calculations. Four duplicate NASM sections totaling 102 bytes already had compiled providers and contribute no new credit.

The exact build passed for 1,045 Watcom units and all 23,359 LE fixups. The full suite of 450 fixtures passed at `39e501e`. After expanding the index calculations, all 17 affected fixtures passed. Three initializer replays checked the input slots, EDX indices and all 3,079 ordered writes per run. Gameplay smoke was skipped.
