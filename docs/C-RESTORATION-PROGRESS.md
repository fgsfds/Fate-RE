# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 289,688 | 69.865% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 99,469 | 23.989% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 13,200 placements and 315,170 bytes (76.01%). The marker audit measured 13,137 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 122,708 bytes (29.594%). Including unattributed ranges gives 124,951 bytes (30.135%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 16,970 standalone bytes moved to compiler-generated C. Existing typed C contexts supply 272 hoisted field and slot values and 119 index instructions. Three intervening shifts already belonged to another C context. The actor initializer retains 626 standalone assembly bytes.

Full validation passed for 1,052 Watcom units, 454 fixtures and 23,359 LE fixups. Three replays checked intermediate values, original consumers, all 3,079 ordered writes and the return state. Gameplay smoke was skipped.
