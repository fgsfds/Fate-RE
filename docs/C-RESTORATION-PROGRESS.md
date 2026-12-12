# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 273,758 | 66.023% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 115,399 | 27.831% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,228 placements and 299,240 bytes (72.17%). The marker audit measured 10,165 placements. The 63 unresolved placements cover 1,842 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 138,638 bytes (33.436%). Including unattributed ranges gives 140,881 bytes (33.977%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,039 inline bytes and 1,040 standalone bytes moved to compiler-generated C. The actor initializer now uses 101 additional compiled stores. Four duplicate NASM sections totaling 102 bytes already had compiled providers and contribute no new credit.

Full validation passed for 1,045 Watcom units and 450 behavioral fixtures. All 23,359 LE fixups matched. Three initializer replays checked every new EDX index and all 3,079 ordered writes per run. Gameplay smoke was skipped.
