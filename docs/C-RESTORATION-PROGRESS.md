# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 300,481 | 72.468% |
| Inline assembly in C objects | 22,632 | 5.458% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 112,660 bytes (27.171%). Including unattributed ranges gives 114,158 bytes (27.532%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 1,646 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. The waypoint and direct destination paths transfer 1,202 standalone bytes to C across 11 ranges. Four actor-index loads into EBP remain in assembly.

All 967 tooling tests, 462 fixtures and 23,359 LE fixups passed. The new movement fixture checks 42 cases per image including sentinel resets, sector rejection, both argument layouts and conditional route advancement. Gameplay smoke was skipped.
