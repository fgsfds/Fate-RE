# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 272,718 | 65.772% |
| Inline assembly in C objects | 23,239 | 5.605% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). The current split combines the full marker audit at `2195367` with focused measurements for `cansee`, both mirror routines, all three slope queries, both intersection routines, both text renderers, the palette fade tables, color lookup initialization, brightness control and palette remapping. These measurements moved 1,039 bytes from inline assembly to compiler-generated C.

Remaining assembly including inline assembly totals 139,678 bytes (33.687%). Including unattributed ranges gives 141,921 bytes (34.228%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility, mirror, slope, text and palette fixtures passed. Gameplay smoke was skipped.
