# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 318,020 | 76.698% |
| Inline assembly in C objects | 20,379 | 4.915% |
| Standalone assembly | 74,742 | 18.026% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,470 placements and 339,897 bytes (81.97%). The marker audit measured 13,412 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 95,121 bytes (22.941%). Including unattributed ranges gives 96,619 bytes (23.302%). After excluding 5,406 bytes of tables and alignment, 89,715 bytes (21.637%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 89,715 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 22,388 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,899 fewer measured inline bytes and 41,697 fewer standalone bytes remain. These net changes include attribution updates.

[Sector pickups](../src/fate/sprite_interaction.c) now compile as one 2,104-byte function with all 84 DATA references and 25 calls in the OMF records. It replaces 2,059 standalone assembly bytes and two earlier C fragments totaling 45 bytes. Build’s three `klabs` expansions contribute 18 inline bytes, including two bytes previously credited to a fragment of `abs`. The net increase in compiler-generated instructions is 2,041 bytes. Both Watcom 10.0a and 10.5 produced the same code and external fixups.

The [actor WLINK control](BINARY-DEPENDENCIES.md#actor-control) links four restored behaviors with the dispatcher, timer and four original Build objects. Four behavior objects still differ from the original layout. The exact build uses the custom packer.

The [pickup fixture](../tools/check_sprite_interaction.py) compares 1,113 scenarios per image, covering all 490 instructions, all 51 cases, list changes on deletion, distance limits, full grids, register preservation and ordered stores and calls. External functions are modeled. All 469 fixtures passed and all 23,359 LE records matched. Gameplay smoke was skipped.
