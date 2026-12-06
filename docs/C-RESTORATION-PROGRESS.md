# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 267,153 | 64.430% |
| Inline assembly in C objects | 22,608 | 5.452% |
| Standalone assembly | 121,777 | 29.369% |
| Unattributed instructions and tables | 3,101 | 0.748% |

C-object coverage is 292,862 bytes (70.630%). Measured assembly including inline
assembly is 144,385 bytes (34.821%); counting unattributed bytes as assembly gives
a 35.577% conservative upper bound. The unattributed bytes include 2,700
instruction bytes in 64 routines and 401 table bytes.

Six m32 and six m16 integer arithmetic handlers plus two m16 compares now
match 444 bytes total with no LE relocations. Marker attribution measured 150
compiler-generated and 294 inline assembly bytes across them. Full validation
passed all 437 fixtures; gameplay smoke was skipped.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
