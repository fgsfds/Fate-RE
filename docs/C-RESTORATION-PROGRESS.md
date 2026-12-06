# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,123 | 64.423% |
| Inline assembly in C objects | 22,578 | 5.445% |
| Standalone assembly | 121,837 | 29.384% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 292,802 bytes (70.616%). Measured assembly including inline
assembly is 144,415 bytes (34.829%); counting unattributed bytes as assembly gives
a 35.577% conservative upper bound. The unattributed bytes include 2,700
instruction bytes in 64 routines and 401 table bytes.

Six m32 and six m16 integer arithmetic handlers now match 384 bytes in total,
with no LE relocations. Marker attribution measured 120 compiler-generated and
264 inline assembly bytes across them. Full validation passed all 437 fixtures;
gameplay smoke was skipped.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
