# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 302,737 | 73.012% |
| Inline assembly in C objects | 20,376 | 4.914% |
| Standalone assembly | 90,028 | 21.712% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,334 placements and 324,611 bytes (78.29%). The marker audit measured 13,276 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 110,404 bytes (26.627%). Including unattributed ranges gives 111,902 bytes (26.988%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,902 fewer measured inline bytes and 26,411 fewer standalone bytes remain. These net changes include attribution updates. The segment and ray routines moved 215 inline bytes to C across 61 instructions in 34 intervals. Both marker formats agree on 46 and 54 remaining inline bytes respectively. Standalone assembly includes 6,174 bytes of declared tables.

All 463 fixtures and 23,359 LE fixups passed. Direct intersection tests checked 17 cases per routine on each image. Gameplay smoke was skipped.
