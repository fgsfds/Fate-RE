# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 268,652 | 64.792% |
| Inline assembly in C objects | 24,084 | 5.808% |
| Standalone assembly | 119,814 | 28.896% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 294,825 bytes (71.104%) and includes inline assembly.
Assembly including inline assembly is 143,898 bytes (34.704%); counting
unattributed bytes as assembly gives a 35.208% upper bound. Unattributed bytes
include 1,688 instruction bytes in 61 routines and 401 table bytes.

`dispatch_device_line` now places its matching 52-byte C setup prefix; the
remaining 129 bytes stay in assembly. The full C draft does not match after the
prefix. See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) and the
[restoration workflow](RESTORATION-WORKFLOW.md).
