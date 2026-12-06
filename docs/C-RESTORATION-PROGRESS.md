# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,029 | 64.642% |
| Inline assembly in C objects | 24,026 | 5.794% |
| Standalone assembly | 120,495 | 29.060% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,144 bytes (70.940%). Measured assembly including
inline assembly is 144,521 bytes (34.855%); counting unattributed bytes as
assembly gives a 35.358% conservative upper bound. The unattributed bytes
include 1,688 instruction bytes in 61 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
