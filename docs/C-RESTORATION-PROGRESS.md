# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,592 | 64.777% |
| Inline assembly in C objects | 24,038 | 5.797% |
| Standalone assembly | 119,920 | 28.922% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,719 bytes (71.078%). In `initialize_vesa_mode`, the
mode-list loop matches 27 C bytes and the software-framebuffer setup matches
38 C bytes (12 inline-assembly, 26 compiler-generated). Five D9 constant
handlers now each use 19 bytes of native C for the extended-value store; their
45-byte setup prefixes and 5-byte continuations remain assembly. Eighteen
additional FPU stores now use 9-byte native C leaves: ten through EDI, four
through EBX, and four using BX, CX, EAX or EDX inputs. Two more D9 handlers use
a shared 15-byte native C store for the low, high, and exponent fields.
One 13-byte native C leaf handles double-rounding overflow repair and masking;
the carry logic and final jump remain assembly. Three projectile branches now replace 14 sprite-field stores each with 70-byte native C leaves; setup and continuation remain assembly.
Measured assembly including inline assembly is 143,958 bytes (34.719%); counting
unattributed bytes as assembly gives a 35.223% conservative upper bound. The
unattributed bytes include 1,688 instruction bytes in 61 routines and 401 table
bytes.

See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md). The reproducible marker audit
is documented in [RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).
