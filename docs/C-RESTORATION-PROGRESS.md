# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 303,433 | 73.180% |
| Inline assembly in C objects | 20,386 | 4.917% |
| Standalone assembly | 89,322 | 21.542% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,335 placements and 325,317 bytes (78.46%). The marker audit measured 13,277 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 109,708 bytes (26.459%). Including unattributed ranges gives 111,206 bytes (26.820%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,892 fewer measured inline bytes and 27,117 fewer standalone bytes remain. These net changes include attribution updates. The sector activation switches replace 533 standalone bytes with compiler output. The shared frame setup still uses 10 inline bytes.

Full validation passed, including 169 sector cases per image. The marker audit checked all 133 transferred instructions against decoded instruction boundaries. Gameplay smoke was skipped.
