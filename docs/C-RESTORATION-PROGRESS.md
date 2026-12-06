# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,273 | 64.459% |
| Inline assembly in C objects | 22,854 | 5.512% |
| Standalone assembly | 121,411 | 29.281% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 293,228 bytes (70.719%). Measured assembly including inline
assembly is 144,265 bytes (34.793%); counting unattributed bytes as assembly gives
a 35.541% conservative upper bound. The unattributed bytes include 2,700
instruction bytes in 64 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
