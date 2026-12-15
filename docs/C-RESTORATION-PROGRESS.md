# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| CODE attribution | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Compiler-generated instructions | 328,830 (79.305%) | 330,907 (79.806%) |
| Inline assembly in C objects | 19,842 (4.785%) | 19,764 (4.767%) |
| Standalone assembly instructions | 59,063 (14.244%) | 57,064 (13.762%) |
| Assembly tables and alignment | 5,066 (1.222%) | 5,018 (1.210%) |
| Compiler tables and alignment | 741 (0.179%) | 789 (0.190%) |
| Unmeasured instructions | 1,097 (0.265%) | 1,097 (0.265%) |
| **Assembly including inline and tables** | **83,971 (20.252%)** | **81,846 (19.739%)** |
| Assembly instructions only | 78,905 (19.030%) | 76,828 (18.529%) |

Both columns account for the same 414,639 CODE bytes. The bundled build has 13,613 C placements covering 350,510 bytes (84.53%). The marker audit measured 13,555 placements. The remaining 58 cover 1,097 bytes in both builds. Counting all of them as assembly would raise the totals to 85,068 bytes (20.516%) and 82,943 bytes (20.004%) respectively. The standalone instructions include 768 bytes of indexed interrupt thunks. Another 263 instruction bytes belong to two real-mode handlers in DATA.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the assembly instructions by next step. Alternative vendor and engine inputs earn no credit here.

| Assembly work | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Review Fate code for C restoration | 11,578 | 9,501 |
| Review Build C-origin modules for source restoration | 27,444 | 27,444 |
| Qualify historical library members | 15,538 | 15,538 |
| Identify the provider before rewriting | 17,122 | 17,122 |
| Preserve supported original assembly | 7,221 | 7,221 |
| Investigate origin | 2 | 2 |

Since the audit at `2195367`, the bundled build has 4,436 fewer measured inline bytes and 52,310 fewer standalone bytes. The net changes include attribution updates.

The [initial actor state](../src/fate/actor_initial_state.c) supplies 2,431 DATA bytes, bringing initialized C data to 64,840 bytes. Both compiler versions produce the same object. The [board loader](../src/fate/restore_board_actor_sprites.c) and the initializer share the 29-byte sprite template. Both GAMEDATA transfers use the names and sizes of all 13 C objects. The [check](../tools/verify_actor_initial_state.py) verifies 190 incoming references, 44 symbolic operands and both transfer layouts. The movement and board code still matches 1,900 bytes and 153 LE references. No extra CODE credit comes from these changes.

The [actor patrols](../src/fate/actor_patrol.c) compile as seven whole functions under Watcom 10.0a. Of the 11,274 matching bytes, 9,275 were already generated from C. The other 1,999 replace standalone assembly. All seven functions use symbolic fixups for 707 DATA references and 182 calls. The [fixture](../tools/check_actor_patrol.py) reaches all 2,799 instructions across 945 scenarios at each placement. It checks the waypoint loop, the inclusive and exclusive view angles, sound selection, movement arguments, timer wrap and state changes. External calls are modeled.

The [optional 10.0a build](EXACT-BUILD.md#optional-watcom-100a-modules) compiles [sector panning](../src/fate/sector_panning.c) into a single object. Its 262 instruction bytes retain the 184 bytes already generated from C and recover the other 78 from inline assembly. The compiler also emits the 48-byte dispatch table. The [nine scenarios](../tools/check_sector_panning.py) exercise the generated table and loop, including tag 23 falling through to tag 24. A separate rebuild matched the entire executable with both former panning inputs absent.

The [interaction configuration](../src/fate/interaction_configuration.c) supplies 280 initialized DATA bytes under Watcom 10.0a and 10.5. The gameplay and replay functions share the configuration symbols. Replay reads two elements of a single key array. Both functions retain all 1,207 code bytes and 104 LE references. The [configuration check](../tools/verify_interaction_configuration.py) covers all 28 public offsets and 140 incoming references. Names for unused fields are provisional. This changes DATA ownership only.

The [sprite view](../src/fate/sprite_view.c) matches all 895 bytes under Watcom 10.0a and 10.5. Its C switch generates 52 tile IDs and 53 jump targets, replacing 316 bytes of NASM tables. The 579-byte routine keeps all 397 previously compiler-generated instruction bytes and adds 152 more. The two `klabs` and three `mulscale16` operations account for the remaining 30 inline bytes. Empty register constraints still guide Watcom's instruction scheduling. The [fixture](../tools/check_update_sprite_view.py) verifies all 69 LE pointers, the call to `getangle` and 73 scenarios at the original and relocated addresses.

The [terminal and inventory defaults](../src/fate/terminal_and_inventory_defaults.c) supply 3,864 initialized DATA bytes under Watcom 10.0a and 10.5. They replace the same NASM block without changing CODE coverage. The terminal scan shares the 24-byte [record definition](../src/fate/terminal.h) with the table for all 26 boards. The [board writer](../src/fate/save_board_sprites.c) now references the same animation count as the animation routines. All 56 LE references into the block and all 11 public offsets match. The meaning of the unreferenced word after the release timer remains unknown.

The [teleporter destination](../src/fate/resolve_teleport_destination.c) and [terminal scan](../src/fate/teleport_terminals.c) match all 501 and 334 bytes respectively under Watcom 10.0a and 10.5. Both compile without inline assembly or register constraints. All 588 previously compiler-generated bytes remain compiler-generated. The audit attributes 247 more bytes to C across 25 ranges. The [destination](../tools/check_resolve_teleport_destination.py) and [terminal](../tools/check_teleport_terminals.py) checks cover 24 scenarios at the original and relocated addresses, including missing wall links, signed wrap, projectile removal and the level 5 special case.

The [spawn position search](../src/fate/find_spawn_position.c) matches all 507 bytes under Watcom 10.0a and 10.5. C now handles sector selection, bounds, centroid division, the call to `pushmove` and all loop branches. The Build `mulscale16` operation accounts for six inline bytes, down from 196 inline bytes in the function. Its [nine scenarios](../tools/check_find_spawn_position.py) exercise the original, compiled and relocated bodies, including the final retry and signed integer wrap.

The [sequence and sprite diagnostics](../src/fate/sequence_messages.c) occupy 384 initialized DATA bytes. Ten named C arrays replace 166 bytes of standalone strings and 218 bytes of residual strings and padding. Nine CODE objects each refer to their expected messages. This change affects no CODE counts.

The [sequence starter](../src/fate/start_sequence.c) now supplies 1,011 of 1,017 bytes from one Watcom object. Previously the same routine used 14 C fragments from three files. The original `start_sequence.c` supplied 296 bytes, `sequence_argument_context.c` supplied 56 and `sequence_positive_tile.c` supplied 18. The consolidated function retains all 370 bytes. This moves 641 bytes from standalone assembly to compiler instructions with no new inline assembly. All 14 calls and 50 DATA fields use the object's symbolic fixups. Two independent argument moves still compile in the opposite order at offset `+0x355`. The exact build retains those [six NASM bytes](../src/fate/start_sequence.asm).

The [sequence checks](../tools/check_sequence_start_phase.py) compare the original, the compiled object, the exact placement and a relocated placement. They include 30 scenarios with compiled sequence initialization data, advancement and movement-list insertion, eight scalar cases, 48 position cases and 155 negative controls. The callbacks are modeled with near returns.

The [frame state machine](../src/fate/weapon_animation.c) matches as a single 1,307-byte Watcom object. It replaces 32 compiler fragments and 21 assembly fragments. The audit moved 764 bytes from standalone assembly to compiler instructions and added no inline assembly. Register constraints carry C values and contain no instructions. All internal branches come directly from the compiler.

Watcom 10.0a and 10.5 produced the same CODE and ordered FIXUPP records for this object. The [fixture](../tools/check_weapon_animation.py) exercises 855 cases on the original and at two placements of the complete object. It visits all 289 instructions and checks 119 DATA references, one external call, stack depth, registers, flags, memory effects and callback order. The callback is modeled. Gameplay smoke was skipped.

The [adjacent C tables](../src/fate/level_animation_data.c) replace 118 board script bytes and 958 animation bytes previously supplied by NASM. The state machine uses the real board 7 array symbol for the shared word at `DS:0x12868`. The fixture verifies frame zero starts at (159, 106) and checks reads before the array for negative frames. The 1,076 bytes count only toward initialized DATA.
