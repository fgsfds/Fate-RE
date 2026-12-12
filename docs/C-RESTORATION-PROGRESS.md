# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 302,900 | 73.051% |
| Inline assembly in C objects | 20,386 | 4.917% |
| Standalone assembly | 89,855 | 21.671% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,335 placements and 324,784 bytes (78.33%). The marker audit measured 13,277 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 110,241 bytes (26.587%). Including unattributed ranges gives 111,739 bytes (26.949%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,892 fewer measured inline bytes and 26,584 fewer standalone bytes remain. These net changes include attribution updates. The sector activation entry moved 173 standalone bytes into a C object. The shared frame setup uses 10 inline bytes and Watcom generates the remaining 163 bytes.

Full validation passed, including five sector lookup cases per image. The marker audit checked both transfers against decoded instruction boundaries. Gameplay smoke was skipped.
