# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 266,763 | 64.336% |
| Inline assembly in C objects | 21,992 | 5.304% |
| Standalone assembly | 122,783 | 29.612% |
| Unattributed instructions and tables | 3,101 | 0.748% |

The C-object inventory covers 291,856 bytes (70.388%) and includes inline and
unattributed bytes. Measured assembly, including inline, is 144,775 bytes
(34.916%). Counting every unattributed byte as assembly gives a conservative
upper bound of 35.664%. The unattributed portion is 2,700 instruction bytes in
64 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
