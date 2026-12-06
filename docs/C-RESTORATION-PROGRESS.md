# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,003 | 64.394% |
| Inline assembly in C objects | 22,314 | 5.382% |
| Standalone assembly | 122,221 | 29.476% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 292,418 bytes (70.524%). Measured assembly including inline
is 144,535 bytes (34.858%); counting unattributed bytes as assembly gives a
35.606% conservative upper bound. Unattributed bytes include 2,700 instruction
bytes in 64 routines and 401 table bytes.

`ficom_m32int` and `ficomp_m32int` each match all 28 bytes: 15 compiler-generated
and 13 inline-assembly bytes, with no relocations. Full validation passed all
437 fixtures; gameplay smoke was skipped.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
