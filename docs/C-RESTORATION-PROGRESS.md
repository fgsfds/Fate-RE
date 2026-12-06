# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,082 | 64.654% |
| Inline assembly in C objects | 24,038 | 5.797% |
| Standalone assembly | 120,430 | 29.045% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,209 bytes (70.954%). In `initialize_vesa_mode`, the
mode-list loop matches 27 C bytes and the software-framebuffer setup matches
38 C bytes (12 inline-assembly, 26 compiler-generated). Measured assembly
including inline assembly is 144,468 bytes (34.842%); counting unattributed
bytes as assembly gives a 35.346% conservative upper bound. The unattributed
bytes include 1,688 instruction bytes in 61 routines and 401 table bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
