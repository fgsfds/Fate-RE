# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 310,653 | 74.921% |
| Inline assembly in C objects | 20,361 | 4.911% |
| Standalone assembly | 82,127 | 19.807% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,371 placements and 332,512 bytes (80.19%). The marker audit measured 13,313 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 102,488 bytes (24.717%). Including unattributed ranges gives 103,986 bytes (25.079%). After excluding 5,406 bytes of tables and alignment, 97,082 bytes (23.414%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 97,082 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 29,755 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,917 fewer measured inline bytes and 34,312 fewer standalone bytes remain. These net changes include attribution updates.

[Registered sector activation](../src/fate/sector_activation.c) is now entirely C. Ten unmodified blocks from two complete compilations cover all 3,079 bytes. This replaces 2,257 standalone assembly bytes and the 10-byte inline entry. The compiler supplies 141 absolute references and 29 calls, retiring 114 manually listed sites. The [independent WLINK control](BINARY-DEPENDENCIES.md#door-and-animation-control) uses one compilation and the original Build objects. Six stack displacements still differ in that single object.

All 467 fixtures passed. The [sector oracle](../tools/check_sector_activation.py) checks 169 dispatch and 56 motion cases on the reference, the placed routine and each complete compiler output. The marker audit verified 601 transferred instructions. Gameplay smoke was skipped.
