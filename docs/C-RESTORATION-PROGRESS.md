# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,063 | 64.409% |
| Inline assembly in C objects | 22,440 | 5.412% |
| Standalone assembly | 122,035 | 29.432% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 292,604 bytes (70.568%). Measured assembly including inline
assembly is 144,475 bytes (34.844%); counting unattributed bytes as assembly gives
a 35.591% conservative upper bound. The unattributed bytes include 2,700
instruction bytes in 64 routines and 401 table bytes.

Six m32 integer arithmetic handlers now match 31 bytes each with no LE
relocations. Marker attribution measured 10 compiler-generated and 21 inline
assembly bytes per handler. Full validation passed all 437 fixtures; gameplay
smoke was skipped.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
