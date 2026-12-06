# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 266,749 | 64.333% |
| Inline assembly in C objects | 21,978 | 5.301% |
| Standalone assembly | 122,811 | 29.619% |
| Unattributed instructions and tables | 3,101 | 0.748% |

The C-object inventory covers 291,828 bytes (70.381%) and includes inline and
unattributed bytes. Measured assembly, including inline, is 144,789 bytes
(34.919%). Counting every unattributed byte as assembly gives a conservative
upper bound of 35.667%. The unattributed portion is 2,700 instruction bytes in
64 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
