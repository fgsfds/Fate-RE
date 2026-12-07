# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,270 | 64.941% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 119,186 | 28.745% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 295,453 bytes (71.255%) and includes inline assembly.
Measured remaining assembly, including inline assembly, is 143,280 bytes
(34.555%). Counting all unattributed bytes as assembly gives a 35.059% upper
bound. The unknown portion is 1,688 instructions in 61 routines and 401 table
bytes.
