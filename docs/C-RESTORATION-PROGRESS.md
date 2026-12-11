# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 271,791 | 65.549% |
| Inline assembly in C objects | 24,166 | 5.828% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). Focused marker comparisons for `cansee`, `preparemirror` and `completemirror` measured 64, 37 and 11 bytes moved from inline assembly to compiler-generated C respectively. Other ranges retain their previous attribution.

Remaining assembly including inline assembly totals 140,605 bytes (33.910%). Including unattributed ranges gives 142,848 bytes (34.451%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility and both mirror fixtures passed. Gameplay smoke was skipped.
