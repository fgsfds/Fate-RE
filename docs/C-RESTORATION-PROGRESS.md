# Current C restoration status

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

| CODE attribution | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Compiler-generated instructions | 331,318 (79.905%) | 334,394 (80.647%) |
| Inline assembly in C objects | 18,809 (4.536%) | 18,731 (4.517%) |
| Standalone assembly instructions | 58,414 (14.088%) | 55,416 (13.365%) |
| Assembly tables and alignment | 4,870 (1.175%) | 4,822 (1.163%) |
| Compiler tables and alignment | 937 (0.226%) | 985 (0.238%) |
| Unmeasured instructions | 291 (0.070%) | 291 (0.070%) |
| **Assembly including inline and tables** | **82,093 (19.799%)** | **78,969 (19.045%)** |
| Assembly instructions only | 77,223 (18.624%) | 74,147 (17.882%) |

Both columns account for the same 414,639 CODE bytes. The bundled build has 13,534 C placements covering 351,355 bytes (84.74%). The marker audit measured 13,520 placements. The remaining 14 cover 291 bytes in both builds. Counting all of them as assembly would raise the totals to 82,384 bytes (19.871%) and 79,260 bytes (19.115%) respectively. The standalone instructions include 768 bytes of indexed interrupt thunks. Another 263 instruction bytes belong to two real-mode handlers in DATA.

The planar line renderer now supplies 62 bytes of `dispatch_device_line` from C, up from 52. Empty Watcom register bindings reproduce the x-delta load in EDX and the selected step pointer in EAX without emitting inline assembly. The remaining 119-byte tail starts at the next target instruction; both compiler builds and the full executable retain their exact bytes and relocations.

The held-sprite routine now supplies one additional 30-byte C slice for the Z-range argument loads and call. It is compiled as an isolated helper so the previously accepted `heldspr.obj` sections and source remain unchanged. The target slice's four sprite relocations and relative call match exactly.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the assembly instructions by next step. Alternative vendor and engine inputs earn no credit here.

| Assembly work | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Review Fate code for C restoration | 9,936 | 6,860 |
| Review Build C-origin modules for source restoration | 27,444 | 27,444 |
| Qualify historical library members | 15,538 | 15,538 |
| Identify the provider before rewriting | 17,122 | 17,122 |
| Preserve supported original assembly | 7,221 | 7,221 |
| Investigate origin | 2 | 2 |

Since the audit at `2195367`, the bundled build has 5,469 fewer measured inline bytes and 52,919 fewer standalone bytes. The net changes include attribution updates.

Both builds use one 935-byte [numbered-board loader](../src/fate/numbered_board_loader.c) compiled by Watcom 10.5. It keeps 788 previously restored bytes and replaces 147 assembly bytes. The [slot copy](../src/fate/board_slot.c) and [tag append](../src/fate/numbered_tag_append.c) still compile as independent checks. Their 168 and 24 matching bytes are counted once inside the loader. The [loader tests](../tools/check_numbered_board.py) check all 81 DATA references, 13 calls and both angle reads after spawning a sprite.

Watcom 10.0a compiles [the whole input routine](../src/fate/collect_input.c) into 3,097 matching bytes. The bundled build still uses all five existing C files and the assembly fragments. The optional build retains their 2,098 compiler bytes and replaces the remaining 999 assembly bytes. All 278 DATA references and three calls agree. The [whole-function test](../tools/check_collect_input.py) checks 200 scenarios across the bundled routine and two placements of the new object. Each run visits all 776 instructions. Mouse and brightness callbacks are modeled.

The [board routing setup](../src/fate/sprite_route_dispatch.c) now compiles the cache reset, the 25-way dispatch and the waypoint scan as one continuous 1,032-byte prefix. Watcom 10.5 and 10.0a both generate those bytes and the 100-byte jump table. That retains 833 compiler bytes and replaces 199 inline bytes. Only this prefix and table enter the link from this object. The [continuations](../src/fate/route_sectors.c) still provide the last 754 bytes, including 150 inline bytes. The [routing tests](../tools/check_route_sectors.py) exercise the complete frame through the shared return on cache hits and misses.

The [sprite effect](../src/fate/sprite_blast.c) now matches all 532 bytes from ordinary C under Watcom 10.0a and 10.5. It retains 324 compiler bytes and replaces 208 inline bytes, including the frame setup, coordinate handling and x87 conversions. Watcom emits the three `__CHP` calls for the casts to the velocity fields. The original doubles `clipdist` at byte 18 of the sprite and leaves `xrepeat` at byte 20 unchanged. The [fixture](../tools/check_apply_sprite_blast.py) covers ten cases at three placements, including coincident coordinates and both sides of the scale clamp. It rejects both accesses when redirected to the adjacent field. The [historical link](BINARY-DEPENDENCIES.md#sprite-blast-and-x87-control) independently resolves the four float operands and all three conversion calls.

The [resolution prompt](../src/fate/prompt_video_mode.c) matches all 617 instruction bytes and its 24-byte switch table. It retains the 388 compiler bytes previously spread across 17 placements. C replaces 229 standalone instruction bytes and all six table entries. The [prompt checks](../tools/check_prompt_video_mode.py) cover 108 cases at three placements, both directly and through the compiled settings screen. The external default record stays fixed when the code and switch table move.

The [video menu](../src/fate/apply_video_mode.c), [command-line help](../src/fate/command_line_help.c) and [startup parser](../src/fate/parse_startup_arguments.c) compile together into 1,275 exact bytes. Watcom generates three six-entry tables and shares the last seven bytes of the menu with the parser. All 903 previous compiler instruction bytes remain covered. C replaces 233 standalone instruction bytes, 67 inline bytes and 72 table bytes. The adjacent [video settings help](../src/fate/video_settings_help.c) still matches all 109 bytes as a separate object.

The [menu replay](../tools/check_apply_video.py) exercises all 18 table slots across 94 cases. The [argument replay](../tools/check_startup_arguments.py) checks 30 cases including option order, map names, help output and register restoration. Both check original, compiled and relocated code. The tests model external calls and deliberately let the exit stub return to exercise cleanup.

The [marker audit](../tools/compare_watcom_markers.py) now verifies loops that jump between public symbols when the entire code group, public offsets, external symbols and fixups agree and the diagnostic build contains no markers. It checks instruction boundaries and external calls across the group. This identified 806 previously unmeasured compiler bytes across 45 placements in 15 objects. The code itself was unchanged.

The [palette transitions](../src/fate/palette_fade.c) and [palette update](../src/fate/update_palette_fade.c) match 335 and 574 bytes under both Watcom versions. The four transition sources now compile together. Watcom places the first 64 bytes of loop code after the dimmed test and shares its return. The loop starts at `0x366a5`. The update still exits through the existing register restore in the fade table builder. These changes preserve 782 compiler bytes and replace 127 inline bytes. The [transition tests](../tools/check_palette_fade_dispatch.py) and [update tests](../tools/check_update_palette_fade.py) cover 67 LE references, 24 transition cases and 16 update cases with two clock pairs. They exercise three placements and reject 11 mutations.

The [small text](../src/fate/draw_small_tile_text.c) and [menu text](../src/fate/draw_menu_text.c) sources now compile together. Watcom emits the shared return and all 524 bytes in one object. This preserves the earlier 410 compiler bytes and replaces 114 inline bytes. The [renderer fixture](../tools/check_menu_text.py) checks 14 LE references and exercises 19 cases at three placements. Six negative controls cover both bodies, the return and DATA bindings.

The [selection marker](../src/fate/draw_menu_selection_marker.c) now compiles to 242 bytes with no inline instructions, replacing 57 inline bytes. The [marker fixture](../tools/check_menu_marker.py) checks nine LE references, both renderer calls, 22 cases at three placements and four negative controls. It changes the row, viewport and animation frame between calls to check that the second marker reads them again.

The [menu frame](../src/fate/draw_menu_frame.c) matches all 298 bytes under both compilers. Watcom now generates the frame setup, entries and marker calls, replacing 60 inline bytes. Three inline bytes still release the local highlight before the shared return in the small text renderer. The [fixture](../tools/check_menu_frame.py) checks all eight LE references, six calls and the tail jump. It runs 38 cases on the original, compiled and relocated code and rejects five mutations.

The [save-slot name editor](../src/fate/edit_save_slot_name.c) now compiles as one 370-byte function under both DOS compiler versions. This preserves 251 compiler-generated bytes and replaces 119 inline bytes. Six placements from two compilations became one, reducing the placement count by five without losing any coverage. The [fixture](../tools/check_edit_save_slot_name.py) checks 17 LE sites and 12 calls. It exercises 44 cases on the original, compiled and relocated editor and rejects seven mutations.

[Actor movement](../src/fate/actor_movement.c) matches all 326 bytes with DOS Watcom 10.5 and 10.0a. The same C file retains 244 compiler-generated bytes and replaces 82 inline bytes. Two empty register bindings keep the signed angle comparisons at 32 bits. The compiler now generates the frame, all branches and the return. The [movement fixture](../tools/check_actor_movement.py) checks 12 LE references, six calls and 72 cases, including angle wrap, a half turn and the signed distance limits. Four negative controls check the state write, range branch, stack cleanup and saved register.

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
