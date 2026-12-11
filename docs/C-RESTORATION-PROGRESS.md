# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 272,653 | 65.757% |
| Inline assembly in C objects | 23,304 | 5.620% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). The current split combines the full marker audit at `2195367` with focused measurements for `cansee`, both mirror routines, all three slope queries, both intersection routines, both text renderers, the palette fade tables as well as color lookup initialization and brightness controlcolor lookup initialization and brightness control. These measurements moved 974 bytes from inline assembly to compiler-generated C.

Remaining assembly including inline assembly totals 139,743 bytes (33.702%). Including unattributed ranges gives 141,986 bytes (34.243%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility, mirror, slope, text and palette fixtures passed. Gameplay smoke was skipped.
