# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,711 | 64.806% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 119,745 | 28.879% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,894 bytes (71.121%) and includes inline assembly.
Assembly including inline assembly is 143,839 bytes (34.690%); counting
unattributed bytes as assembly gives a 35.194% upper bound. Unattributed bytes
include 1,688 instruction bytes in 61 routines and 401 table bytes.

`setupslopevlin_` is 69 bytes of C, including 10 inline-assembly bytes.
`dispatch_device_line` places a matching 52-byte C prefix; its 129-byte tail
remains assembly. See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md).
