# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 313,810 | 75.683% |
| Inline assembly in C objects | 20,361 | 4.911% |
| Standalone assembly | 78,970 | 19.045% |
| Unattributed instructions and tables | 1,498 | 0.361% |

The C inventory covers 13,407 placements and 335,669 bytes (80.95%). The marker audit measured 13,349 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 401 bytes.

Remaining assembly including inline assembly totals 99,331 bytes (23.956%). Including unattributed ranges gives 100,829 bytes (24.317%). After excluding 5,406 bytes of tables and alignment, 93,925 bytes (22.652%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 93,925 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 26,598 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,917 fewer measured inline bytes and 37,469 fewer standalone bytes remain. These net changes include attribution updates.

[Profile two, mode two](../src/fate/actor_profile_two_mode_two.c) now provides all 1,515 bytes from C. The [placement list](../tools/actor_profile_two_ranged.py) selects 23 unchanged instruction blocks from three complete functions with the original seven arguments. It replaces the private eight-argument wrapper and six NASM ranges. The net change is 1,439 bytes across 362 instructions. The other 76 bytes already had C credit. Watcom now supplies all 83 DATA and 12 call fixups symbolically.

The [actor WLINK control](BINARY-DEPENDENCIES.md#actor-control) links the dispatcher, timer and three behavior functions to four original Build objects. The new default behavior object has the right size but differs in 40 bytes after binding. The full production match still depends on the other two compilations and the existing packer.

The [profile-two check](../tools/check_actor_profile_two_mode_two.py) exercises 211 cases per image. Both profiles use the [same ABI checks](../tools/actor_ranged_fixture.py), including callback cleanup, the incoming sector hint at entry ESP−28 and every branch site. The placed bytes reproduce the exact trace. Each complete compilation preserves every call, write and group of reads between side effects. Tests reject altered frame increments, sampling masks and sector hint slots. Gameplay smoke was skipped.
