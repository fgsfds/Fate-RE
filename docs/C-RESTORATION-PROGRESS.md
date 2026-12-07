# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,339 | 64.716% |
| Inline assembly in C objects | 24,038 | 5.797% |
| Standalone assembly | 120,173 | 28.983% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,466 bytes (71.017%). In `initialize_vesa_mode`, the
mode-list loop matches 27 C bytes and the software-framebuffer setup matches
38 C bytes (12 inline-assembly, 26 compiler-generated). Five D9 constant
handlers now each use 19 bytes of native C for the extended-value store; their
45-byte setup prefixes and 5-byte continuations remain assembly. Eighteen
additional FPU stores now use 9-byte native C leaves: ten through EDI, four
through EBX, and four using BX, CX, EAX or EDX inputs.
Measured assembly including inline assembly is 144,211 bytes (34.780%); counting
unattributed bytes as assembly gives a 35.284% conservative upper bound. The
unattributed bytes include 1,688 instruction bytes in 61 routines and 401 table
bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
