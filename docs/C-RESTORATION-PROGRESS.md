# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 312,371 | 75.336% |
| Inline assembly in C objects | 20,361 | 4.911% |
| Standalone assembly | 80,409 | 19.393% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,389 placements and 334,230 bytes (80.61%). The marker audit measured 13,331 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 100,770 bytes (24.303%). Including unattributed ranges gives 102,268 bytes (24.664%). After excluding 5,406 bytes of tables and alignment, 95,364 bytes (22.999%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 95,364 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 28,037 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,917 fewer measured inline bytes and 36,030 fewer standalone bytes remain. These net changes include attribution updates.

[Profile one, mode two](../src/fate/actor_profile_one_mode_two.c) now supplies all 1,718 bytes from C. The [placement list](../tools/actor_profile_one_ranged.py) uses 18 unchanged instruction blocks from three complete compilations. The build resolves 89 DATA references and 14 calls from symbolic OMF records, replacing all 89 manual sites. No whole compilation matches alone. The dispatcher now uses the signed low-word argument types for this profile.

The [actor WLINK control](BINARY-DEPENDENCIES.md#actor-control) links the unmodified Build objects and both restored behaviors. The dispatcher now resolves a single tile table and the original engine sprite symbol. It matches in full under both Watcom versions.

All 468 fixtures passed. The [actor check](../tools/check_actor_profile_one_ranged.py) covers every branch site across 197 cases per image, including overlapping sectors and retained search hints. The placed routine reproduces the exact trace. The independent compiler contexts preserve all writes and calls and can reorder ordinary reads between them. The marker audit confirmed 437 instructions transferred to C. Gameplay smoke was skipped.
