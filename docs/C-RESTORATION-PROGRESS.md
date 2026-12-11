# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 271,743 | 65.537% |
| Inline assembly in C objects | 24,214 | 5.840% |
| Standalone assembly | 116,439 | 28.082% |
| Unattributed instructions and tables | 2,243 | 0.541% |

The C inventory covers 10,127 routines and 298,200 bytes (71.92%). The focused marker audit for `cansee` moved 64 bytes from inline assembly to compiler-generated C. Its 482 bytes now include 227 compiler-generated and 255 inline bytes. Other ranges retain their previous attribution.

Remaining assembly including inline assembly totals 140,653 bytes (33.922%). Including unattributed ranges gives 142,896 bytes (34.463%).

The exact build passed for 1,044 Watcom units. All 23,359 LE fixups matched. The visibility fixture passed. Gameplay smoke was skipped.
