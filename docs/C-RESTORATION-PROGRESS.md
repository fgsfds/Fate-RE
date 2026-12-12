# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 315,979 | 76.206% |
| Inline assembly in C objects | 20,361 | 4.911% |
| Standalone assembly | 76,801 | 18.522% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,471 placements and 337,838 bytes (81.48%). The marker audit measured 13,413 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 97,162 bytes (23.433%). Including unattributed ranges gives 98,660 bytes (23.794%). After excluding 5,406 bytes of tables and alignment, 91,756 bytes (22.129%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 91,756 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 24,429 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,917 fewer measured inline bytes and 39,638 fewer standalone bytes remain. These net changes include attribution updates.

[Profile-two movement](../src/fate/actor_profile_two_mode_one.c) now supplies all 2,241 bytes from one C source. Five complete compilations supply 66 unchanged instruction runs. The net reduction is 2,169 assembly bytes across 531 instructions. Two earlier coordinate snapshots already accounted for the other 72 bytes. Watcom provides all 132 DATA references and 21 calls through OMF fixups.

The [actor WLINK control](BINARY-DEPENDENCIES.md#actor-control) now links four restored behaviors with the dispatcher, timer and four original Build objects. The default movement object has the correct size. Its bound code differs at 1,010 byte positions, so the exact build still uses the alternate compilations and custom packer.

The [movement fixture](../tools/check_actor_profile_two_movement.py) compares 255 cases per image, including ordered stores, calls, saved registers, stack cleanup and all 50 conditional branch sites. It exercises profile two's private arrays separately from profile one's. The dispatcher passes 368 cases and the first movement routine passes 151. Engine calls are modeled. All 469 fixtures passed and all 23,359 LE records matched. Gameplay smoke was skipped.
