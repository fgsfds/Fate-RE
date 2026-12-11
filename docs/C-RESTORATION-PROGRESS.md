# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 272,261 | 65.662% |
| Inline assembly in C objects | 23,696 | 5.715% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). The current split combines the full marker audit at `2195367` with focused measurements for `cansee`, both mirror routines, all three slope queries and both intersection routines. These measurements moved 582 bytes from inline assembly to compiler-generated C.

Remaining assembly including inline assembly totals 140,135 bytes (33.797%). Including unattributed ranges gives 142,378 bytes (34.338%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility, mirror and slope fixtures passed. Gameplay smoke was skipped.
