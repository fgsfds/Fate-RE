# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 279,888 | 67.502% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 109,269 | 26.353% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 11,165 placements and 305,370 bytes (73.65%). The marker audit measured 11,102 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 132,508 bytes (31.957%). Including unattributed ranges gives 134,751 bytes (32.498%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 7,170 standalone bytes moved to compiler-generated C. Five typed C helpers now supply 468 slot promotions and scaled offsets in the actor initializer. Only the arithmetic bodies are placed. The standalone returns remain covered by the object guards.

Full validation passed for 1,051 Watcom units, 452 fixtures and 23,359 LE fixups. Three initializer replays verified the live slots, 3,079 ordered writes and return state. Gameplay smoke was skipped.
