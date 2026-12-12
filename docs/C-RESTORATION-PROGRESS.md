# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 320,843 | 77.379% |
| Inline assembly in C objects | 20,379 | 4.915% |
| Standalone assembly | 71,919 | 17.345% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,519 placements and 342,720 bytes (82.66%). The marker audit measured 13,461 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 92,298 bytes (22.260%). Including unattributed ranges gives 93,796 bytes (22.621%). After excluding 5,406 bytes of tables and alignment, 86,892 bytes (20.956%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 86,892 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 19,565 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,899 fewer measured inline bytes and 44,520 fewer standalone bytes remain. These net changes include attribution updates.

The [destination board loader](../src/fate/board_loader.c) replaces 2,823 standalone bytes and absorbs 436 bytes previously supplied by smaller C fragments. The matching build selects 54 runs of whole instructions from five complete Watcom compilations. The [placement map](../tools/board_loader.py) pins each whole object's code and symbolic FIXUPP records. The placed code contains 3,259 bytes, 259 data references and 27 calls. No standalone or inline assembly remains in this loader.

The original register allocation and stack layout still differ in each complete object. A direct WLINK build of this function remains open. The [pickup WLINK control](BINARY-DEPENDENCIES.md#pickup-and-text-archive-control) continues to use four unmodified Build objects and nine complete game objects.

The [board-loader fixture](../tools/check_board_loader.py) compares calls and final data for the original and each compiler context in 11 scenarios. It reaches all 775 original instructions, including the two missing-map paths and the failure on door 32. All 471 fixtures passed and all 23,359 LE records matched. Gameplay smoke was skipped.
