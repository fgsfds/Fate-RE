# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 304,896 | 73.533% |
| Inline assembly in C objects | 20,386 | 4.917% |
| Standalone assembly | 87,859 | 21.189% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,336 placements and 326,780 bytes (78.81%). The marker audit measured 13,278 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 108,245 bytes (26.106%). Including unattributed ranges gives 109,743 bytes (26.467%). The standalone total includes assembler-owned tables.

Since the audit at `2195367`, 3,892 fewer measured inline bytes and 28,580 fewer standalone bytes remain. These net changes include attribution updates. The complete simulation timer replaces 1,347 standalone bytes with Watcom output. Its 134 LE target sites are checked from the compiler object.

All 465 fixtures passed, including 71 timer cases per image. The marker audit verified all 333 transferred instructions. Gameplay smoke was skipped.
