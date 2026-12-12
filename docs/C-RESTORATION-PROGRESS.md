# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 302,345 | 72.918% |
| Inline assembly in C objects | 20,768 | 5.009% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 110,796 bytes (26.721%). Including unattributed ranges gives 112,294 bytes (27.082%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,510 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. Mirror preparation and reversal moved 282 inline bytes to C across 66 instructions in 36 intervals. Both marker formats agree on 185 and 188 remaining inline bytes, respectively.

All 462 fixtures and 23,359 LE fixups passed. The mirror fixtures verified 10 preparation and 8 reversal cases per image. Gameplay smoke was skipped.
