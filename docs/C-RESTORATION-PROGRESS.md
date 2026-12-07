# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,655 | 65.034% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 118,801 | 28.652% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 295,838 bytes (71.348%) and includes inline assembly and
unattributed tables. Measured remaining assembly, including inline assembly, is
142,895 bytes (34.463%). Counting unattributed bytes as assembly gives a
34.966% upper bound. The unknown portion is 1,688 instructions in 61 routines
and 401 table bytes.

The latest batch restored masked and translucent horizontal-line setup prefixes
as C: 140 native bytes with 22 CODE and 6 DATA fixups. Full validation passed
437 fixtures and reproduced the pinned executable. At 137.3 native C bytes/hour,
remaining work is roughly 1,041 hours or 29.7 35-hour work weeks; this linear
estimate varies by routine.