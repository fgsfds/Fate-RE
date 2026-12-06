# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,582 | 64.534% |
| Inline assembly in C objects | 23,615 | 5.695% |
| Standalone assembly | 121,353 | 29.267% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 293,286 bytes (70.733%). Measured assembly including inline
assembly is 144,968 bytes (34.962%); counting unattributed bytes as assembly gives
a 35.466% conservative upper bound. The unattributed bytes include 1,688
instruction bytes in 61 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
