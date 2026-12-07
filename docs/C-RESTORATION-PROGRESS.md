# Current C restoration status

The 741,347-byte executable matches the pinned image, including LE relocations.
SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 269,171 | 64.917% |
| Inline assembly in C objects | 24,094 | 5.811% |
| Standalone assembly | 119,285 | 28.768% |
| Unattributed instructions and tables | 2,089 | 0.504% |

C-object coverage is 295,354 bytes (71.23%) and includes inline assembly.
Measured remaining assembly, including inline assembly, is 143,379 bytes
(34.579%). Counting all unattributed bytes as assembly gives a 35.083% upper
bound. The unknown portion is 1,688 instructions in 61 routines and 401 table
bytes.

`vlineasm4_` has six setup-pair spans restored as 132 native C bytes;
`mvlineasm4_` has four spans restored as 88 native C bytes. Both retain their
remaining assembly and use typed fixups verified against the pinned image.
