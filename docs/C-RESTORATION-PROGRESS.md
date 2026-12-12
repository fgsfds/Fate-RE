# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 322,919 | 77.880% |
| Inline assembly in C objects | 20,383 | 4.916% |
| Standalone assembly | 69,839 | 16.843% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,489 placements and 344,800 bytes (83.16%). The marker audit measured 13,431 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 90,222 bytes (21.759%). Including unattributed ranges gives 91,720 bytes (22.120%). After excluding 5,406 bytes of tables and alignment, 84,816 bytes (20.455%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 84,816 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 17,489 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,895 fewer measured inline bytes and 46,600 fewer standalone bytes remain. These net changes include attribution updates.

The [startup loader](../src/fate/board_setup.c) replaces 11 fragmented C sources and the remaining 2,080 standalone bytes of the routine with eight complete compilations of one function. The exact build uses 71 [instruction ranges](../tools/board_setup.py). Of the 3,204 bytes, 3,200 come from compiler instructions and four from inline `int 10h` and `rep movsd`. Each object supplies all 243 data references and 26 call targets through symbolic OMF fixups. No hand-listed pointer sites remain in either loader.

The [startup checks](../tools/check_board_setup.py) cover every instruction of the original and all eight variants in eight scenarios each. They include the map failure path, 32nd door, signed sector bounds, ordered input writes and 4,096 position snapshots. The [destination loader](../src/fate/board_loader.c) separately passes 11 scenarios. Both routines still need placement for an exact rebuild. The consolidated suite passed all 462 fixtures and matched all 23,359 LE records. Gameplay smoke was skipped.
