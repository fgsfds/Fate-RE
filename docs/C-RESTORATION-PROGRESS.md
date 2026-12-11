# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 271,780 | 65.546% |
| Inline assembly in C objects | 24,177 | 5.831% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). Focused marker comparisons for `cansee` and `preparemirror` measured 64 and 37 bytes moved from inline assembly to compiler-generated C respectively. Other ranges retain their previous attribution.

Remaining assembly including inline assembly totals 140,616 bytes (33.913%). Including unattributed ranges gives 142,859 bytes (34.454%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility and mirror preparation fixtures passed. Gameplay smoke was skipped.
