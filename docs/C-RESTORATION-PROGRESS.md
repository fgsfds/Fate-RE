# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,183 | 64.437% |
| Inline assembly in C objects | 22,650 | 5.463% |
| Standalone assembly | 121,705 | 29.352% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 292,934 bytes (70.648%). Measured assembly including inline
assembly is 144,355 bytes (34.815%); counting unattributed bytes as assembly gives
a 35.563% conservative upper bound. The unattributed bytes include 2,700
instruction bytes in 64 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
