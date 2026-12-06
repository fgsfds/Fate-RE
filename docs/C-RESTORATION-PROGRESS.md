# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,637 | 64.547% |
| Inline assembly in C objects | 23,870 | 5.757% |
| Standalone assembly | 121,043 | 29.192% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 293,596 bytes (70.808%). Measured assembly including inline
assembly is 144,913 bytes (34.949%); counting unattributed bytes as assembly gives
a 35.453% conservative upper bound. The unattributed bytes include 1,688
instruction bytes in 61 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
