# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 327,600 | 79.008% |
| Inline assembly in C objects | 20,431 | 4.927% |
| Standalone assembly | 65,086 | 15.697% |
| Unattributed instructions and tables | 1,522 | 0.367% |

The C inventory covers 13,625 placements and 349,553 bytes (84.30%). The marker audit measured 13,567 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 425 bytes.

Remaining assembly including inline assembly totals 85,517 bytes (20.624%). Including unattributed ranges gives 87,039 bytes (20.992%). After excluding 5,382 bytes of tables and alignment, 80,135 bytes (19.326%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 80,135 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 12,808 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 3,847 fewer measured inline bytes and 51,353 fewer standalone bytes remain. These net changes include attribution updates.

The [frame state machine](../src/fate/weapon_animation.c) matches as a single 1,307-byte Watcom object. It replaces 32 compiler fragments and 21 assembly fragments. The audit moved 764 bytes from standalone assembly to compiler instructions and added no inline assembly. Register constraints carry C values and contain no instructions. All internal branches come directly from the compiler.

Watcom 10.0a and 10.5 produced the same CODE and ordered FIXUPP records for this object. The [fixture](../tools/check_weapon_animation.py) exercises 855 cases on the original and at two placements of the complete object. It visits all 289 instructions and checks 119 DATA references, one external call, stack depth, registers, flags, memory effects and callback order. The callback is modeled. Gameplay smoke was skipped.

The [adjacent C tables](../src/fate/level_animation_data.c) replace 118 board script bytes and 958 animation bytes previously supplied by NASM. The state machine uses the real board 7 array symbol for the shared word at `DS:0x12868`. The fixture verifies frame zero starts at (159, 106) and checks reads before the array for negative frames. The 1,076 bytes count only toward initialized DATA.
