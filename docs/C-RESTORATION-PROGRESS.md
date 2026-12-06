# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,177 | 64.677% |
| Inline assembly in C objects | 24,038 | 5.797% |
| Standalone assembly | 120,335 | 29.022% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,304 bytes (70.978%). In `initialize_vesa_mode`, the
mode-list loop matches 27 C bytes and the software-framebuffer setup matches
38 C bytes (12 inline-assembly, 26 compiler-generated). Five D9 constant
handlers now each use 19 bytes of native C for the extended-value store; their
45-byte setup prefixes and 5-byte continuations remain assembly. Measured
assembly including inline assembly is 144,373 bytes (34.819%); counting
unattributed bytes as assembly gives a 35.323% conservative upper bound. The
unattributed bytes include 1,688 instruction bytes in 61 routines and 401 table
bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
