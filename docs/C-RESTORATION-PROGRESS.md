# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 328,431 | 79.209% |
| Inline assembly in C objects | 20,241 | 4.882% |
| Standalone assembly | 64,445 | 15.542% |
| Unattributed instructions and tables | 1,522 | 0.367% |

The C inventory covers 13,613 placements and 350,194 bytes (84.46%). The marker audit measured 13,555 placements. The 58 unresolved placements cover 1,097 bytes, and non-routine C spans account for another 425 bytes.

Remaining assembly including inline assembly totals 84,686 bytes (20.424%). Including unattributed ranges gives 86,208 bytes (20.791%). After excluding 5,382 bytes of tables and alignment, 79,304 bytes (19.126%) are assembly instructions in CODE. This includes 768 bytes of indexed interrupt thunks. The two real-mode handlers in DATA contain another 263 instruction bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the 79,304 instruction bytes by next step. The totals refer to the current implementation. Alternative vendor and engine inputs earn no credit here.

| Assembly work | CODE bytes |
| --- | ---: |
| Review Fate code for C restoration | 11,977 |
| Review Build C-origin modules for source restoration | 27,444 |
| Qualify historical library members | 15,538 |
| Identify the provider before rewriting | 17,122 |
| Preserve supported original assembly | 7,221 |
| Investigate origin | 2 |

Since the audit at `2195367`, 4,037 fewer measured inline bytes and 51,994 fewer standalone bytes remain. These net changes include attribution updates.

The [spawn position search](../src/fate/find_spawn_position.c) matches all 507 bytes under Watcom 10.0a and 10.5. C now handles sector selection, bounds, centroid division, the call to `pushmove` and all loop branches. The Build `mulscale16` operation accounts for six inline bytes, down from 196 inline bytes in the function. Its [nine scenarios](../tools/check_find_spawn_position.py) exercise the original, compiled and relocated bodies, including the final retry and signed integer wrap.

The [sequence and sprite diagnostics](../src/fate/sequence_messages.c) occupy 384 initialized DATA bytes. Ten named C arrays replace 166 bytes of standalone strings and 218 bytes of residual strings and padding. Nine CODE objects each refer to their expected messages. This change affects no CODE counts.

The [sequence starter](../src/fate/start_sequence.c) now supplies 1,011 of 1,017 bytes from one Watcom object. Previously the same routine used 14 C fragments from three files. The original `start_sequence.c` supplied 296 bytes, `sequence_argument_context.c` supplied 56 and `sequence_positive_tile.c` supplied 18. The consolidated function retains all 370 bytes. This moves 641 bytes from standalone assembly to compiler instructions with no new inline assembly. All 14 calls and 50 DATA fields use the object's symbolic fixups. Two independent argument moves still compile in the opposite order at offset `+0x355`. The exact build retains those [six NASM bytes](../src/fate/start_sequence.asm).

The [sequence checks](../tools/check_sequence_start_phase.py) compare the original, the compiled object, the exact placement and a relocated placement. They include 30 scenarios with compiled sequence initialization data, advancement and movement-list insertion, eight scalar cases, 48 position cases and 155 negative controls. The callbacks are modeled with near returns.

The [frame state machine](../src/fate/weapon_animation.c) matches as a single 1,307-byte Watcom object. It replaces 32 compiler fragments and 21 assembly fragments. The audit moved 764 bytes from standalone assembly to compiler instructions and added no inline assembly. Register constraints carry C values and contain no instructions. All internal branches come directly from the compiler.

Watcom 10.0a and 10.5 produced the same CODE and ordered FIXUPP records for this object. The [fixture](../tools/check_weapon_animation.py) exercises 855 cases on the original and at two placements of the complete object. It visits all 289 instructions and checks 119 DATA references, one external call, stack depth, registers, flags, memory effects and callback order. The callback is modeled. Gameplay smoke was skipped.

The [adjacent C tables](../src/fate/level_animation_data.c) replace 118 board script bytes and 958 animation bytes previously supplied by NASM. The state machine uses the real board 7 array symbol for the shared word at `DS:0x12868`. The fixture verifies frame zero starts at (159, 106) and checks reads before the array for negative frames. The 1,076 bytes count only toward initialized DATA.
