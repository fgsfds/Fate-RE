# Exact C restoration progress

The current saved attribution audit covers all 414,639 CODE bytes and includes 839 compiler units. Saved full validation passed 529 tests and 349 fixtures; the 741,347-byte executable is byte-identical to the pinned reference.

| Checked attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 246,130 | 59.360% |
| Inline assembly instructions in C objects | 23,612 | 5.695% |
| Standalone assembly | 142,808 | 34.442% |
| Unattributed instructions and non-routine tables | 2,089 | 0.504% |

The unattributed category contains 1,688 instruction bytes in 61 unclassified spans and 401 non-routine table bytes. Tables are recorded as data, and the unknown instruction bytes remain uncredited. Combined remaining assembly, including inline assembly: 166,420 bytes (40.136%). C-object inventory covers 271,831 bytes (65.56%) and 7,527 C routine spans. The assembly inventory has 3,184 spans.

The board-environment trigger traversal restores 220 standalone assembly bytes across five C sections, with 17 DATA LE sites and four relative calls. It handles one-shot and repeatable sector triggers, entered-sector classification and player-list advancement. The original frame allocation and player-slot accesses remain assembled; the private model uses a different frame and receives credit only for linked sections. The routine retains 660 assembly bytes. Its fixture checks 15 original/mixed/private-prefix cases and two mutations, including callbacks that move a player and change the next-player link, signed board arguments, negative list heads and preservation of the high hitag byte. Callbacks are stubbed after their original code hashes and register contracts are checked. Seven adversarial tests cover complete context, fixups, branches, placement and attribution. Evidence: `work/board-env-integration/accepted.json`.

The board pulse phase now has 145 of 158 bytes generated from C; only 13 ingress and loop-branch bytes remain assembled. This batch replaces 60 bytes: the loop-index reset (2), plane shading and wall-count load (30), and wall-range arithmetic and frame accesses (28), with four DATA LE sites. The six small primitive functions contain ordinary C and register-only ABI declarations; private wrappers remain unlinked. Shared verification guards complete compiler contexts, all fixups, decoded RETs, branch targets and disjoint placements. Fixtures check 27 phase cases and two mutations, 35 primitive original/placed/private-call triples and eight plane original/placed pairs, including upper-register carry, signed low words, flags and frame guards. Sixteen focused tests protect context and placement contracts. Evidence: `work/board-late-build/validation.json` and `work/board-late-audit-final.json`.

The tag-10 teleport traversal adds 146 C bytes in two sections, with 16 DATA LE sites and one relative callback. It restores sector indexing, entry checks, post-callback pose copying, wrapping sprite Z and the current-player advance value. Both selected conditional branches stay within the placed body. The original head load, tag load/compare, link update and loop-control code remain assembled. Complete 201-byte context and fixup guards exclude the private RET and reject unmodeled transfers and overlapping destinations. Four original/placed/private-call fixture cases check the full player-home sequence, flags, frame and array guards, callback-driven sprite/link changes and Z wrap. One case runs the original 182-byte callback with its resolver and sector-change callees stubbed. Ten adversarial tests cover fixups, transfers, decoded returns, placement and attribution. Evidence: `work/board-late-build/validation.json` and `work/board-late-audit-final.json`.

The wall/sector panning and sprite-angle phase restores 252 of 258 bytes across 21 placements, with all 20 DATA LE sites exact. Four new C loop contexts supply 212 bytes; eight placements reuse 40 bytes of verified pulse frame/range operations. The entire 50-byte sprite-angle loop is compiler-generated. Wall-Y`s four placements retain the original instruction order; its intermediate flag differences are overwritten by the count CMP before JL, and volatile access order stays intact. Floor panning retains its original two-byte BL transfer; four wall-X branch bytes also remain assembled. Complete contexts, decoded private returns, unique destination ownership and all eight selected branch targets are guarded. The one retained frame-load continuation is explicit. Every overlapping source pair, including identical reuse, is inventoried by placement name. Sixteen original/placed/private replay triples compare ordered volatile accesses, live registers, flags, frame and table guards. Expanded primitive/plane checks cover 55 private-call triples and 16 state pairs, including poisoned upper words. Fourteen new adversarial tests protect placement and reuse. Evidence: `work/board-late-build/validation.json` and `work/board-late-audit-final.json`.

The moving-sector phase restores 465 of 555 bytes across 52 placements: 383 bytes from a coherent C traversal, 58 from twelve ordinary C frame/arithmetic helpers and 24 from existing pulse frame operations. All 38 selected DATA LE sites and both relative calls are exact. The code applies signed movement limits, wraps coordinate sums, calls dragpoint, computes the floor wave from the shifted sine sample and carries matching players through setsprite, reloading sprite and angle state afterward. The complete 610-byte traversal context, 61-byte helper object and reused pulse context are guarded; private saves, locals and RETs remain unlinked. Four original/placed/private oracle cases cover live frame writes, callback changes to sprite/angle/player links, signed limits and wraparound. Real dragpoint includes lastwall; real setsprite uses isolated updatesector and changespritesect stubs. Seventy helper triples check all registers, arithmetic flags, signed low words and frame guards. Twelve adversarial tests protect callback classes, fixups, continuations, placement and helper reuse. The phase retains 90 assembly bytes. Evidence: `work/board-late-build/validation.json` and `work/board-late-audit-final.json`.

The hinge/collision phase restores 668 of 895 bytes across 66 placements: 579 from the full C model, 59 from frame/CMP helpers and 30 reused frame operations. All 44 selected DATA LE sites and ten relative callbacks are exact. Fourteen selected branches have checked targets through mapped instructions or six explicit external continuations. Eight original/placed/private oracle cases include angle wrap, eleven repeated legacy sound entries, idle wall-link mutation, both collision endpoint exits and all 256 blocked retries with 771 rotations. RNG, rotation, interpolation removal and the disabled RET-8 sound entry execute their pinned code; near-sector and wall-hit predicates are ABI-faithful stubs. The 997-byte model, 101-byte helper object, reused frame context and every private return are guarded. Helpers receive 130 per-site comparisons and 120 private calls, checking Boolean results in EAX/EBX/ECX/EDX separately from placed CMP flags. The original 227 unmatched bytes remain assembled. Twelve new verifier tests cover callbacks, targets, helpers and ownership. Attribution now caches report-local context work; seven tests preserve object/filename, retry, log and per-slice isolation, and the complete cached report equals the uncached baseline. Evidence: `work/board-late-build/validation.json`, `work/board-late-audit-final.json` and `work/board-hinge-context-next/cache-equivalence.json`.

The late sector-rotation and grouped-motion phases restore 1,023 of 1,258 bytes across 100 placements: 870 from two readable C loop contexts, 48 from ten C field/arithmetic/predicate helpers and 105 reused frame/range operations. All 82 selected DATA LE sites and four relative callbacks match. Complete 244-byte and 1,158-byte private contexts, 27 selected branch targets and five retained continuations are guarded. The 183-byte rotation phase retains 37 assembly bytes; grouped motion retains 198 of 1,075. Thirteen original/placed/private oracle triples cover signed bounds, coordinate and angle wrap, real rotation/dragpoint, callback-driven player and controller changes, event thresholds, speed caps, INT_MIN negation and both waypoint reversals. Setsprite and event dispatch execute their original bodies with nested sector/classification/event stubs. Original/placed runs compare the full frame; private grouped comparison excludes only the dead upper wall-end word. The helpers add 77 per-site triples and 70 private calls, including all-sector guarded views, partial SI preservation and Boolean results distinct from placed CMP flags. Reused field fixtures also cover every new site. Ten adversarial tests guard complete contexts, fixup classes, branches, returns, placement and attribution. Evidence: `work/board-late-build/validation.json`, `work/board-late-audit-final.json` and `work/board-late-integration/accepted.json`.

The 999-byte `pushmove` routine has 601 compiler-generated and 398 inline bytes, with all code and 20 LE targets exact. Six guarded selections from a readable C model contribute 118 bytes and five DATA relocations: 111 newly native bytes and seven reassigned native bytes. They cover the entry frame, sector/Z saves, queue initialization, sector addressing and wall coordinates. The private 168-byte Q30 helper prefix and all unmatched code remain unlinked and receive no credit. Queue-slot allocation, reseeding order, private Q30 calls and the shared return still prevent a whole-function match.

Twelve caller-cleaned C field contexts replace another 87 inline bytes at 21 sites, covering pass status, the neighbor pointer, queue index and X/Y deltas. They use real by-value record fields and register-only ABI declarations; their private returns remain unlinked. A focused fixture checks 13 private CALL/RET and 24 placed register/frame/flag cases, including signed queue low words with nonzero high words.

The mixed-object fixture checks fourteen original/restored wall-push cases, six portal-vector cases per scope and two mutation controls. Attribution permits partial inline-helper ownership only after verifying the complete original pushmove context, executable bytes, relocations, instruction boundaries and marker ownership; all other contexts retain strict boundary checks. Evidence: `work/board-late-build/validation.json` and `work/board-late-audit-final.json`.


The inventory cell, held-item and cursor rendering setup adds 253 compiler-generated bytes across 26 spans, with 6 DATA relocations and 5 relative calls or jumps. The grid fixture checks all 36 cells and the renderer arguments. A dedicated fixture checks eight held-item/cursor cases and rejects one changed-tile mutation. Drawing is stubbed in these fixtures.

The inventory release/drop handlers add 212 compiler-generated bytes across eight spans, with 14 DATA relocations and 4 relative calls. The fixture checks six empty-cell, replacement, selection-credit and restore paths and rejects three mutations. Sound and selection are stubbed, with sound arguments, selection EAX, return sites, stack balance and resulting grid/state checked.

The inventory pickup path adds 288 compiler-generated bytes across 21 spans, with 18 DATA relocations and 1 relative call. The fixture checks twelve input-latch, direct pickup, protected-slot and grouped-replacement cases and rejects three mutations. It seeds nonzero upper counter bits and stubs sound and drawing while checking grid/state, sound arguments and stack balance.

The save-slot preview renderer adds 501 compiler-generated bytes across 23 spans, with 49 DATA relocations and 5 relative calls. Its fixture checks six interpolation/overlay cases and rejects three mutations. Rendering is stubbed while call order, camera and weapon arguments, sprite flags, descriptor bounds, preserved registers and the shared return are checked. The 579-byte routine retains 78 assembly bytes, including six signed multiply/shift pairs.

The sprite waypoint target routine requalifies 654 compiler-generated bytes across 39 spans from a preserved C candidate, with 10 DATA relocations and 15 relative calls. The 834-byte routine retains 180 assembly bytes. Its fixture checks 44 cases and rejects three mutations, including both cache-distance boundaries and the move flag byte. Absolute value, square root, visibility and movement are stubbed; the square-root model uses isqrt(abs(signed32(input))) and leaves historical lookup rounding outside this fixture. This requalification contributes accepted bytes to the timeline without measuring fresh rewrite speed.

The sprite movement/avoidance routine supplies 873 compiler-generated image bytes across 109 spans, with 24 DATA relocations and 18 relative calls. Four ordinary signed C divisions replace all 52 bytes of the sideways-probe divide sequences. The fixture checks 18 state/call-contract cases, 796 direct signed-division inputs, 612 velocity cases, 12,309 offset/counter/division checks and eight mutations. Angle, absolute value, clipping, sector lookup, visibility and RNG are stubbed. The 1,157-byte routine retains 284 assembly bytes. Identical compiler operations serve both probe sites under complete context/fixup guards; those reused placements are included in the image-byte total.

The menu heading, row origin and rendering fragments supply 1,183 compiler-generated bytes across 130 spans, with 40 DATA relocations and 20 externally bound calls/jumps. The 1,532-byte routine retains 349 assembly bytes and its original 28-byte dispatch table. This batch adds two ordinary C height accumulations (9 bytes) and 38 selections from a complete menu C model (240 bytes). Explicit unsigned arithmetic preserves 32-bit wrapping without changing the compiled context. The private model still has a different prologue and spill allocation; only verified selections enter the image.

Centered text retains its four-byte post-push row reload. The slider spacing
helper covers the complete 32-byte conditional calculation, with RET excluded;
its two independent moves are placed in original order. The toggle fragments
include both local ON/OFF branch edges. Complete compiler contexts and all
fixups are guarded, including excluded frame accesses, private prologues
and exits.

The production fixture checks 34 rendering/state/ABI cases, 224 row-layout
cases, 1,440 slider-spacing cases and eight mutations. It observes the
original stack and live registers at the loop continuation. Spacing checks
cover signed division, zero limits, wrapping offsets and absence of writes.

Scratch proofs additionally check 78 centered-text, 840 slider and 810 toggle
cases on each private and placed path. Toggle callbacks change the value
after the first draw, font/widths after strlen and font after the last draw
to test reload ordering and continuation height. The private slider/toggle
exits have stack deltas of -8/-4; the placed code keeps the original frame.
Text/sprite rendering and string length are stubbed in those tests.

The complete right-aligned case matches all 58 bytes in original order,
without a private wrapper. Its two DATA relocations and strlen/renderer-tail
transfers match. A separate proof checks 378 dispatcher-to-loop cases using
the executable's actual strlen and a stubbed draw call, including all fonts,
empty/embedded-NUL captions, alignments and wrapped width/product arithmetic.

The height prepass, now 74 of 80 bytes restored, uses a private 52-byte local frame with the original
count/index/row offsets. Its constructor, cleanup and accumulator copies are
unlinked; placed volatile accesses retain their original order. Three
compiled branch targets and one DATA relocation match. Its 181 cases per
ordinary/original/placed scope include maximum count and compare the original
and placed registers, flags, memory trace and row visits.

The toggle post-selection path is entirely compiler-backed. A 48-byte formal
and live EBP/EDI reads recover 43 additional bytes; the existing font push is
retained from its earlier C context. Each of the original, placed and private
paths passed 1,296 callback/reload/frame cases. The shared row advance is an
ordinary two-argument C function with register ABI only; 588 cases each check
ordinary return and placed fallthrough, preserved registers and no writes.

The video-mode prompt supplies 388 compiler-generated bytes across 17 spans, with 14 DATA and 4 CODE LE relocations plus 13 relative calls. It retains 229 assembly bytes, its original 24-byte switch table and invalid-mode branch. Count setup/stores and two loop-index extensions preserve their case pointer registers and flags. The complete 44-byte entry now writes default width at ESP+0x10 and height at ESP+0xc. The private 627-byte function still differs on invalid modes and singleton pointer registers, so only verified selections enter production. Scratch replay checks 90 valid-mode and two invalid-mode cases, all live-entry contracts, poisoned full-dword spills and the actual singleton bases. Rendering and color services are stubbed. Evidence: `work/video-spill-layout-next/placement.json` and `work/video-spill-layout-next/count-selections.json`.

Both new switch contexts guard all private CODE bytes, excluded tables and complete fixup records. Eight adversarial regression tests cover mutation, binding class, placement and boundary failures. Scratch evidence: `work/menu-whole-frame-next/proof.json`, `work/menu-whole-frame-next/normalized/normalization.json`, `work/menu-height-add-next/proof.json` and `work/video-spill-layout-next/placement.json`.

The accepted executable is 741,347 bytes, SHA-256 `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

The `drawalls` bunch initialization, clipping-mask fold and plane dispatch use 399 Watcom-generated bytes across 41 spans, with 22 DATA relocations and six relative calls. Two fixtures exercise ten cases and reject seven mutations. The plane dispatch fixture stubs the renderer calls and verifies their targets, arguments and continuation.

The parallax ceiling and floor add 246 Watcom-generated bytes across nine spans with 24 DATA relocations. The original horizon branch and signed multiply/shift stay in assembly. The parallax fixture verifies ten saved-horizon, palette, tile, shade and visibility cases and rejects four mutations.

Parallax texture setup adds 282 Watcom-generated bytes across 17 spans, with 28 DATA relocations and two relative animation calls. The fixture exercises eight visibility, panning, animation and height cases and rejects four mutations. It stubs the animation offset to verify the arguments, return site and resulting tile. The marker audit leaves 11 matching bytes unclassified at a shared compiler tail.

Parallax coordinate setup adds 344 Watcom-generated bytes across 24 spans with 32 DATA relocations. It computes vertical origin and scale, applies the flip, and initializes the sky index. C masks variable shift counts explicitly. The linked x86 shifts mask CL in hardware, and the original continuations preserve the live register and flag effects. A fixture covers both planes with eight cases and three mutation controls.

The parallax scan completion adds 574 matching bytes across 42 spans with 56 DATA relocations and four relative calls. It groups sky columns by tile and restores the original tile. The fixture checks ten cases, including uniform and split runs, and rejects four mutations. It stubs the renderer and checks the bounds, tile, return address and all six arguments. The audit leaves 15 matching bytes unclassified at compiler tail joins.

The parallax neighbor gate and column-angle loops add 423 matching bytes across 36 spans with 34 DATA relocations. Tests cover both projection modes, hidden neighbors, and one-way walls in ten cases and reject three mutations. Both original signed multiply/shift pairs and the loop branches remain in assembly.

Parallax depth and sky-gap rendering add 760 matching bytes across 88 spans, with 76 DATA relocations and four relative calls. The two depth paths and gap tile runs reuse 379 bytes of previously compiled helpers. Fixtures cover sixteen cases and reject seven mutations. The cosine wide multiply, constant-depth REP STOSD and original branches remain in assembly. The audit leaves 45 matching bytes unclassified at compiler tail joins.

Drawalls wall-loop entry adds 326 matching bytes across 17 spans with 28 DATA relocations. It checks the clip bounds, initializes the wall and neighbor frame, and handles editor picks for upper, lower, and one-sided walls. The fixture covers eight cases and rejects four mutations.

The one-sided wall path adds 527 matching bytes across 33 spans with 51 DATA relocations and three relative calls. It selects and anchors the texture, prepares the renderer inputs, closes the columns, and records the occluder. The fixture checks four cases and rejects four mutations. It stubs animation, column preparation, and drawing and checks their arguments and continuation.

The portal gate and ceiling profile add 521 matching bytes across 38 spans, with 34 DATA relocations and one relative projection call. Two fixtures cover portal classification, the masked-wall queue, ceiling clipping, the profile capacity check and editor picking in fourteen cases, including seven rejected mutations. The projection fixture stubs `wallmost` and checks its arguments and result handling.

Upper-wall rendering adds 685 matching bytes across 42 spans, with 61 DATA relocations and three relative calls. It reuses 303 bytes of Watcom output and covers texture setup, renderer arguments, and ceiling occlusion records. The fixture checks three cases and rejects four mutations, including an incorrect increment of the profile sample count. The original wide visibility multiply and profile copy instructions remain in assembly.

Lower portal clipping, floor profiles, and lower-wall picking add 418 matching bytes across 36 spans, with 29 DATA relocations and one relative floor-projection call. The fixture checks eight cases and rejects four mutations, including swapping the picked wall when the opposite wall supplies the texture.

Lower-wall and one-way portal rendering add 1,493 matching bytes across 88 spans, with 132 DATA relocations and seven relative calls. The lower-wall fixture distinguishes the opposite wall material from the original wall vertical repeat. The one-way fixture checks the overtexture, clip cleanup, and editor pick. Together they cover eight cases and reject eight mutations.

The wall bunch tail adds 194 matching bytes across 17 spans, with 13 DATA relocations and two relative calls. It checks adjoining sectors, restores the occlusion record when the wall is fully clipped, and advances the wall scan. The fixture covers seven cases and rejects four mutations.

`getzrange` initialization and wall rejection add 505 matching bytes across 38 spans, with eight DATA relocations and one relative slope call. The fixtures cover the no-sector outputs, initial search box, wall facing, and collision masks in fourteen cases with eight rejected mutations. The entry fixture stubs the slope service and checks its arguments and output pointers.

`getzrange` adjacent sectors and face sprites add 677 matching bytes across 60 spans with 12 DATA relocations and one relative slope call. The fixtures cover queueing, slope updates, sprite alignment, and face-sprite bounds in seventeen cases and reject nine mutations. The audit leaves 33 matching bytes unclassified at compiler tail joins.

`getzrange` wall- and floor-aligned sprites add 648 matching bytes across 22 spans with 13 DATA relocations and one relative segment test call. The fixtures cover wall endpoints and bounds, floor sidedness, flips, and first corner inputs in ten cases and reject eight mutations. The wide floor projection remains in assembly.

`getzrange` floor-sprite projection, collision parity, and scan completion add 701 matching bytes across 62 spans with four DATA relocations. The fixtures cover projected corners, crossing parity, closest bounds, encoded hits, and signed traversal in seventeen cases and reject eleven mutations. The routine retains 435 assembly bytes, including wide arithmetic and branches. The audit leaves 37 matching bytes unclassified at compiler tail joins.

`clipmove` entry and line projection add 329 matching bytes across 20 spans with nine DATA relocations and two relative calls. The fixtures cover the zero-motion exit, collision-line and trace arguments, projection, and opposed lines in eleven cases and reject nine mutations. The wide division, scaled products, and original branches remain in assembly.

`clipmove` trace publication and sector search add 381 matching bytes across 37 spans with ten DATA relocations and five relative calls. The fixtures cover hit tags, trace budget and the clipped and fallback sector searches in eight cases and reject five mutations. The routine retains 163 assembly bytes.

`getcliplines` search-box setup, wall rejection, and wall masks add 546 matching bytes across 45 spans with eight DATA relocations. The fixtures cover radius scaling, all four box edges, wall facing, and mask modes in nineteen cases and reject eleven mutations. The bit scan and square-root table loads remain in assembly.

`getcliplines` portal intersection and clearance tests add 308 matching bytes across 26 spans with four DATA relocations and five relative calls. The fixture stubs intersection and slope sampling to check the arguments, editor bypass, step thresholds, and parallax exceptions in nine cases and rejects six mutations. The audit leaves 16 matching bytes unclassified at compiler tail joins.

`getcliplines` wall line emission and neighbor queue add 364 matching bytes across 47 spans with five DATA relocations and five relative calls. The fixture checks line coordinates, hit tags, and duplicate or empty neighbor queues in seven cases and rejects five mutations.

`getcliplines` sprite dispatch and face-sprite collision add 384 matching bytes across 39 spans with six DATA relocations and two relative calls. The fixture checks signed sprite lookup, masks, alignments, animated clearance, and both emitted lines in twenty cases and rejects eleven mutations. The audit leaves 25 matching bytes unclassified at compiler tail joins.

`getcliplines` wall-sprite bounds and segment setup add 349 matching bytes across 28 spans with seven DATA relocations and one relative segment call. The fixture checks signed animation offsets, flips, height boundaries, and all seven segment-test arguments in seven cases and rejects five mutations. The four wide fixed-point products remain in assembly.

`getcliplines` wall-sprite side and cap emission and floor-sprite setup add 627 matching bytes across 38 spans with eight DATA relocations and one relative line call. The fixtures check wall-sprite side and cap coordinates, floor sidedness, flips, and corner inputs in seventeen cases and reject nine mutations.

`getcliplines` floor-sprite quad projection and linked sprite traversal add 307 matching bytes across 14 spans with 22 DATA relocations. The fixture checks all four corners, clipping offsets, first-edge facing, signed sprite links, and sector cursors in ten cases and rejects six mutations. The wide fixed-point products remain in assembly.

`getcliplines` floor-sprite perimeter testing and emission add 545 matching bytes across 61 spans with 44 DATA relocations and five relative calls. The fixture checks all four edge paths, box-test arguments and offset collision lines in eight cases and rejects six mutations. The routine retains 511 assembly bytes.

`neartag` initialization and wall-tag filtering add 442 matching bytes across 29 spans with ten DATA relocations. The fixtures check the output reset, ray endpoints, sector wall bounds, and tag tests in fifteen cases and reject ten mutations.

`neartag` wall intersection, hit publication, and sector queueing add 304 matching bytes across 24 spans with four DATA relocations and one relative intersection call. The fixture checks the facing gate, all intersection arguments, the shortened ray, and duplicate sectors in eight cases and rejects five mutations.

`neartag` sprite tag and height gates, projection, hit selection, and traversal add 630 matching bytes across 63 spans with seven DATA relocations. Two fixtures cover 23 cases and reject 12 mutations. The remaining standalone assembly occupies 252 bytes.

`hitscan` output initialization, first-sector selection, and ceiling slope preparation add 282 matching bytes across 18 spans with five DATA relocations. The fixture covers six cases and rejects six mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` floor slope setup, ceiling and floor projection inputs, and ceiling hit publication add 353 matching bytes across 22 spans with two DATA relocations. The floor fixture covers seven cases and rejects six mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` flat-plane gates, projection terms, nearest-hit selection, and floor hit publication add 445 matching bytes across 52 spans with no relocations in the restored spans. The fixture covers ten cases and rejects six mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` wall iteration, facing and distance checks, hit publication, and portal queueing add 353 matching bytes across 30 spans with four DATA relocations. The fixture covers eight cases and rejects six mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` face-sprite traversal, projection, height and width checks, and hit publication add 557 matching bytes across 34 spans with six DATA relocations. The fixture covers eleven cases and rejects six mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` wall-aligned sprite edges, sidedness, intersection arguments, and height checks add 430 matching bytes across 31 spans with six DATA relocations and one relative call. The fixture covers ten cases and rejects five mutations. The START.MAP door replay passes with the rebuilt routine.

`hitscan` floor-aligned sprite projection, sidedness, texture offsets, and quadrilateral containment add 650 matching bytes across 47 spans with six DATA relocations. The fixture covers thirteen cases and rejects four mutations, including the final containment decision. The START.MAP door replay passes with the rebuilt routine. The audit leaves 42 matching bytes unclassified.

`hitscan` call setup and the rotated sprite entry add 376 matching bytes across 19 spans with six DATA relocations and four relative calls. The rotated-sprite fixture covers six cases and rejects five mutations. The START.MAP door replay passes with the rebuilt hitscan routine.

`draw_rotated_sprite` viewport scaling, projected corners, and polygon clipping arguments add 510 matching bytes across 26 spans with 22 DATA relocations and one relative call. The fixture covers eight cases and rejects four mutations.

`draw_rotated_sprite` edge scanning, tile residency, locks, and palette setup add 469 matching bytes across 31 spans with 17 DATA relocations and one relative tile-load call. The fixture covers five cases and rejects four mutations.

`draw_rotated_sprite` inverse texture steps, backend choice, VESA page activation, and four-column setup add 395 matching bytes across 25 spans with 16 DATA relocations and three relative calls. The fixture covers nine cases and rejects six mutations.

`draw_rotated_sprite` generic column clipping, texture scanline setup, and opaque and masked span calls add 650 matching bytes across 38 spans with 18 DATA relocations and four relative calls. The fixture covers thirteen cases and rejects six mutations.

`draw_rotated_sprite` generic edge records, forward and reverse texture stepping, and span flushing add 767 matching bytes across 40 spans with 28 DATA relocations and eight relative calls. The fixture covers eleven cases and rejects five mutations.

`draw_rotated_sprite` vertical column setup, viewport clipping, texture stepping, raster calls, and VESA page restoration add 734 matching bytes across 33 spans with 14 DATA relocations and nine relative calls. The fixture covers eighteen cases and rejects six mutations.

`draw_rotated_sprite` four-column lane clipping, common bounds, and solid and masked prefix calls add 913 matching bytes across 38 spans with 48 DATA relocations and eight relative calls. The fixture covers fifteen cases and rejects six mutations. The audit leaves 154 matching bytes unclassified.

`draw_rotated_sprite` common four-column spans and the solid and masked lane prefixes and suffixes add 1,070 matching bytes across 40 spans with 80 DATA relocations and eighteen relative calls. The fixture covers six cases and rejects five mutations. The audit leaves 353 matching bytes unclassified.

`draw_rotated_sprite` offscreen rejection, horizontal raster setup, final scanline flushing, and timer calls add 496 matching bytes across 50 spans with 18 DATA relocations and thirteen relative calls. The fixture covers eight cases and rejects six mutations. The audit leaves 18 matching bytes unclassified.

`drawmapview` viewport area, clip bounds, axes, and sector and wall traversal setup add 349 matching bytes across 18 spans with 21 DATA relocations. The fixture covers eight cases and rejects six mutations.

`drawmapview` wall projection setup, polygon vertex and successor writes, and reference corner setup add 285 matching bytes across 18 spans with 10 DATA relocations. The fixture covers four cases and rejects three mutations.

`drawmapview` polygon gating, floor sprite selection, and floor palette and tile setup add 360 matching bytes across 27 spans with 24 DATA relocations and three relative calls. This reuses 26 bytes of the floor tile bitmap helper. Eight fixture cases and eight mutation controls check clip, animation and cache call arguments and resulting state.

`drawmapview` floor shade, visibility, and texture projection add 392 matching bytes across 21 spans with 29 DATA relocations. The batch reuses 246 bytes of existing C helpers for matching floor and sprite projection operations. The fixture covers four cases and rejects three mutations.

`drawmapview` floor raster setup, axis exchanges and reflections, panning, and aligned-wall length add 661 matching bytes across 30 spans with 71 DATA relocations and two relative calls. The reused length helper contributes 36 counted inline bytes across both placements. The fixture covers sixteen cases and rejects five mutations.

`drawmapview` sector advancement, floor sprite ordering by depth, and sprite tile offset, flip and axis setup add 312 matching bytes across 26 spans with nine DATA relocations. Nine fixture cases cover sorting, empty and single-sprite passes, and geometry inputs. Three mutations are rejected.

`drawmapview` floor sprite corner construction and initial projection inputs add 325 matching bytes across 21 spans with four DATA relocations. The fixture checks four corner cases and rejects three mutations.

`drawmapview` floor sprite polygon clip, tile cache, shade and palette selection add 371 matching bytes across 26 spans with 29 DATA relocations and three relative calls. The batch reuses 73 bytes of existing C helpers. Six fixture cases and four mutation controls check clipping, animation, caching, shade and visibility.

`drawmapview` floor sprite inverse axes, viewport centering and masked and translucent raster setup add 543 matching bytes across 32 spans with 30 DATA relocations and three relative calls. Ten fixture cases and five mutation controls check axis rejection, centering, mirroring and raster arguments.

`drawmapview` aligned-wall basis, signed reciprocal division and slope normalization add 319 matching bytes across 26 spans with 24 DATA relocations. The batch reuses 38 bytes of texture axis setup. Four fixture cases check the basis, signed origins, slope scaling and zero-length rejection, and reject three mutations.

`drawmapview` sprite projection and shared viewport mask packing add 428 matching bytes across 48 spans with 13 DATA relocations. Twenty fixture cases cover projected vertices, whole-polygon rejection and all edge-mask combinations, and reject four mutations.

`clippoly` viewport setup and first left-edge pass add 445 matching bytes across 34 spans with 25 DATA relocations. Six fixture cases verify clipping intersections, linked loops, rejection and bypass, and reject three mutations.

`clippoly` top-edge pass adds 363 matching bytes across 34 spans with 21 DATA relocations, including 18 bytes reused from the left-edge pass. Five fixture cases verify the buffer swap, linked loops, intersections and rejection, and reject three mutations.

`clippoly` right- and bottom-edge passes add 601 matching bytes across 59 spans with 36 DATA relocations. Opposite edge traversal reuses 437 bytes of verified code. Eight fixture cases check the buffer swap, clipped vertices, loop links, and rejection, and reject three mutations.

`clippoly` cost-based loop stitching for all four viewport edges adds 1,402 matching bytes across 129 spans with 102 DATA relocations. One C source compiles for all four original register and frame layouts. Twenty-four fixture cases check pair ordering, swaps, ties and small cut counts, and reject three mutations.

`fillpolygon` scanline bounds, bucket initialization and fixed-point edge sampling add 463 matching bytes across 52 spans with 14 DATA relocations. Five fixture cases check signed bounds, fractional edge stepping and both bucket directions, and reject four mutations.

`fillpolygon` texture mapping and edge-pair selection add 377 matching bytes across 33 spans with 25 DATA relocations and one relative call. Seven cases cover planar and packed row setup, tied edge samples and empty spans, and reject three mutations. The texture setup fixture stubs the horizontal renderer setup call.

Packed and planar opaque `fillpolygon` spans add 258 matching bytes across 17 spans, with 12 DATA relocations and two relative calls. Four fixture cases check the renderer arguments and VGA plane masks and reject three mutations. The VGA output instruction remains in assembly.

Packed masked and translucent `fillpolygon` drawing, planar setup and scanline continuation add 281 matching bytes across 12 spans, with 19 DATA relocations and two relative calls. Seven cases exercise span dispatch, step scaling, pair exhaustion and row bounds and reject three mutations. The packed fixture stubs both horizontal renderers.

Planar masked and translucent `fillpolygon` drawing adds 435 matching bytes across 38 spans, with nine DATA relocations and four relative calls. Watcom's `outp` intrinsic supplies all eight VGA writes, including the opaque path's write. Four fixture cases verify port order, renderer arguments and step restoration and reject three mutations.

`draw_2d_map` entry, wall visibility and selection colors add 255 matching bytes across 24 spans with 15 DATA relocations and three relative timer calls. Eleven cases cover mode gates, duplicate-portal suppression and colors, and reject three mutations. The entry fixture stubs the timer and background calls. The audit leaves 4 matching bytes unclassified.

2D-map wall projection, thick outlines and editor marker gates add 377 matching bytes across 38 spans with four DATA relocations and four relative drawing calls. Six fixture cases stub the line renderer and verify projected endpoints, outline offsets, colors and the editor marker boundary. Three mutations are rejected.

2D-map wall marker colors, pixel offsets and VGA latch handling add 666 matching bytes across 111 spans with six DATA relocations. Four cases verify selection colors, all 16 pixels, VGA register writes and the latch reads and writes. Three mutations are rejected.

2D-map sprite marker visibility, projection and VGA drawing add 850 matching bytes across 123 spans with 16 DATA relocations and one relative timer call. The batch reuses 519 bytes from the wall marker and timer objects. Seven cases check visibility, colors, screen gating and VGA write order, and reject four mutations.

2D-map sprite arrows, sector traversal and the camera crosshair add 502 matching bytes across 49 spans with 10 DATA relocations and eight relative calls. Seven cases stub the line renderer and verify signed projection, outline orientation, colors and all crosshair endpoints. Five mutations are rejected.

The `drawrooms` camera, viewport and stereo setup add 431 matching bytes across 24 spans with 61 DATA relocations. Four cases check fixed-point projection, both stereo eyes and framebuffer selection, and reject three mutations.

The `drawrooms` clipping, sector scan setup and wall-bunch ordering add 440 matching bytes across 35 spans with 45 DATA relocations and five relative calls. Six cases verify clip bounds, scan inputs, bunch selection, automap bits and early exits, and reject three mutations. The audit leaves 8 matching bytes unclassified.

The `scansector` entry, sprite filtering, and wall bounds add 390 matching bytes across 18 spans with 30 DATA relocations. Four cases verify invalid sectors, hidden sprites, alignment, capacity, and copied sprite ownership. Three mutations are rejected. The original sprite copy loop remains in assembly.

The `scansector` portal queue and wall projection setup add 310 matching bytes across 21 spans with 15 DATA relocations. Nine cases check portal admission, camera-relative endpoints and projection reuse, and reject four mutations.

The `scansector` wall-scan records and bunch chaining add 370 matching bytes across 23 spans with 30 DATA relocations. Four cases verify scan records, shared columns, discontinuous walls and sector-stack continuation, and reject two mutations.

The `scansector` viewport clipping adds 455 matching bytes across 36 spans with 37 DATA relocations. Eight cases check signed projection, both screen edges, minimum depth, back-facing walls, and tight column bounds. Three mutations are rejected. The audit leaves 22 matching bytes unclassified.

The `grouscan` raster-column setup and advancement add 400 matching bytes across 15 spans with 37 DATA relocations and two relative calls. Eight cases check packed and planar addressing, reciprocal lookup, VGA plane selection and timer cadence. Five mutations are rejected.

The `grouscan` column clipping and shade interpolation add 334 matching bytes across 29 spans with 18 DATA relocations and two relative calls. Both shade loops reuse the same reciprocal code. Five cases check clip bounds, near and far shade calls, and palette updates. Three mutations are rejected.

The `grouscan` depth setup and wall-aligned texture axes add 536 matching bytes across 23 spans with 42 DATA relocations. Six cases check signed projection, normalization, and wall-aligned texture rotations. Four mutations are rejected.

The `grouscan` texture orientation, scaling, and panning add 595 matching bytes across 25 spans with 64 DATA relocations. Four cases check swapped and flipped axes, tile-size shifts, and separate ceiling and floor panning. Three mutations are rejected.

The `grouscan` palette and column raster startup add 350 matching bytes across 24 spans with 29 DATA relocations and one relative call. Three cases verify sector visibility, rasterizer arguments, and both shade-step directions, and reject three mutations.

The PCM mixer word readers replace 320 inline bytes with Watcom-generated loads. All 128 functions retain their 6,976 code bytes and 480 normalized OMF fixups. Five cases cover unaligned signed, unsigned and swapped inputs and reject two wrong-channel mutations.

PCM high-byte loads replace another 96 inline bytes: 10 through ordinary union updates in two caller shapes, and 86 through 37 guarded placements from four C parameter contexts. All 6,976 mixed PCM bytes and 480 DATA LE sites/targets remain exact. The four private RETs stay unlinked; the 55 previously native matching loads receive no new credit. The focused fixture checks 16 private calls, 164 placed register/flag/bounded-read cases and four wrong-destination mutations. Eight adversarial tests guard complete contexts, fixup forms, ownership, private returns, binding overrides and attribution rows. A reporting test requires all publics sharing one verifier to pass its complete ownership check. PCM retains 3,232 inline bytes for other operations. Evidence: `work/pcm-byte-integration/accepted.json`.

The sloped-plane depth cast replaces 60 assembly bytes at five sites with nine matching Watcom spans and 10 DATA relocations. Five cases verify x87 stack balance, rounded float bits and the preserved reciprocal carry path, and reject two wrong-source mutations.

The overhead-map sector setup replaces 43 assembly bytes in six matching Watcom spans with four DATA relocations. Three cases verify signed wall ranges, sector heights, and the wall pointer, and reject two mutations.

The overhead-map portal checks replace 199 bytes in 12 matching Watcom spans with seven DATA relocations. Eleven cases verify paired-wall visibility, plane heights, flags and color mode, and reject two mutations. The audit leaves 39 matching bytes unclassified because two private compiler contexts jump to shared tails.

The overhead-map floor filter replaces 141 assembly bytes in nine Watcom spans with eleven DATA relocations. Six cases exercise flat sectors, unequal heights, portal flags, textures and shade, and reject two mutations. The two independent index instructions retain their original order at placement.

Overhead-map wall projection and line dispatch replace 262 assembly bytes in seven Watcom spans with five DATA relocations and one relative rasterizer call. Three cases check both projected endpoints and the register and stack arguments at the stubbed rasterizer and reject two mutations.

Overhead-map sprite traversal and interpolation replace 348 assembly bytes in 28 Watcom spans with 16 DATA relocations. Twelve cases cover sprite selection, signed classification, and all five interpolation phases, and reject four mutations.

Facing-sprite projection replaces 266 assembly bytes in 12 Watcom spans with seven DATA relocations. Three cases check the projected center, wrapped sprite angle and listener arrow override, and reject two mutations.

The first two overhead-map arrow edges replace 193 assembly bytes in ten Watcom spans, with five DATA relocations and two relative line calls. Three cases check the coordinates, projection scale and stack color argument, and reject two mutations.

The final overhead-map arrow edge and billboard selection replace 142 assembly bytes in six Watcom spans with four DATA relocations. Seven cases check the shared line handoff, sector visibility, zoom threshold and listener centering, and reject two mutations.

Overhead-map billboard rendering replaces 123 assembly bytes in nine Watcom spans, with seven DATA relocations and the relative rotatesprite call. Three cases check projection, clipping, shade, palette and all eight outgoing stack arguments, and reject two mutations.

Overhead-map wall sprites replace 472 assembly bytes in 17 Watcom spans with six DATA relocations. Six cases verify signed sprite and animation offsets, texture flips, both projected endpoints and the line handoff, and reject four mutations.

Overhead-map floor-sprite setup replaces 260 assembly bytes in nine Watcom spans with eight DATA relocations. Two spans reuse the existing wall-sprite X-flip code. Four cases check mode gating, signed offsets, both flips and the first corner, and reject two mutations.

Overhead-map floor-sprite corner construction replaces 315 assembly bytes in ten Watcom spans. Three cases check the four corners, first view projection and the next camera-relative inputs, and reject two mutations.

Overhead-map floor-sprite outlines replace 379 assembly bytes in 22 Watcom spans with seven DATA relocations and four relative rasterizer calls. Six cases check the remaining three corner projections, all four edges, and the drawing ABI, and reject four mutations.

Overhead-map sprite traversal and outer-wall checks replace 299 assembly bytes across 20 Watcom spans, with eight LE data relocations and one relative line call. Eleven spans reuse earlier wall projection and sprite traversal C. Eight fixture cases reject two behavioral mutations.

The overhead-map outer-wall sector range, paired endpoint, and rasterizer arguments use 155 compiler-generated bytes across five exact Watcom spans with four LE data relocations. The expanded traversal fixture exercises 13 cases and rejects four mutations.

The overhead-map basis and register updates replace 187 assembly bytes across 21 Watcom spans, with eight checked LE data relocations. The basis fixture checks four cases and rejects two mutations.

Thirteen overhead-map transfers and loop guards replace 71 assembly bytes with Watcom-generated control flow. The verifier checks all 13 relative branch targets. The fixture checks 17 transfer cases and rejects two mutations.

The overhead-map C routines now include 22 near conditional branches and their checked relative targets, replacing 132 assembly bytes. This audit also classifies 39 previously unmeasured compiler-generated bytes.

Inventory-panel setup restores 325 bytes across 26 Watcom spans, with ten checked LE data relocations and one relative renderer call. Four fixture cases check viewport-specific bounds, renderer arguments and the occupied-row mask, with two rejected mutations. The audit leaves 23 matching bytes unclassified.

Inventory scrolling and the up/down arrow draws use 354 Watcom-generated bytes across 32 exact spans, with 23 checked LE data relocations and three relative calls. The fixture checks seven cases, including scroll limits and renderer arguments, and rejects two mutations.

Inventory-grid traversal, cursor hit testing, and replacement-item selection replace 406 assembly bytes across 31 exact Watcom spans, with nine checked LE data relocations and 12 relative calls and branches. Nine fixture cases cover hit boundaries, replacements, and grid rendering order with a renderer stub. Three mutations are rejected. Attribution audit file `work/board-late-audit-final.json`.

The masked-wall renderer now uses 2,821 Watcom-generated bytes and covers all 191 DATA fixups. Its remaining 316 assembly bytes carry exact branches, wide arithmetic, division, and VGA port writes.

The opaque-wall renderer uses 2,696 Watcom-generated bytes, including 1,895 shared with the masked path. Its verified placements cover 177 DATA fixups and 23 relative calls, including the timer call and shared RET 8 epilogue.

`update_weapon_animation` now supplies 528 measured native C bytes in 31 exact phases, with 40 DATA LE sites and one relative projectile call. The readable whole algorithm compiles to three private contexts of 1,175, 1,167 and 1,191 bytes; the original is 1,307 bytes, and 779 instruction bytes remain in 21 assembly runs. The latest weapon change completed all 116 bytes of the frame-offset calculation and return, replacing the remaining 51 tail assembly bytes. A whole-array character view stages the nonzero row in EDX before reading the frame into BX; separate mutable X/Y word views, both bound to the actual DATA base, retain the two indexed load displacements. Fourteen internal branch sites are checked, with eleven displacement changes; no opcode or width changes. All three complete raw contexts, their 107/107/108 OMF fixup records (106/106/107 DATA fields and one call each), every external name/addend, and all zero-offset publics are guarded before cropping. All original neighbors and the five-register production frame remain exact; the complete C tail restores that same frame. The earlier 55 reused slot-index/direction bytes add no new unique compiler bytes and retain individual input/continuation contracts.

Weapon slot zero has zero base/ready/lowering tiles. Its reachable frame index -1053 resolves to DATA offsets `0x117f4` and `0x117f6`, before the nominal frame table. The C lookup therefore uses a mutable word view of the actual `0x28a300`-byte LE DATA object, with valid definition slots 0..7 and in-object lookup bounds. The fixture verifies that extent from the LE object table. Enlarging the initial probe's table-only view and correcting emulator-slack bounds changed no compiled instructions.

The weapon fixture passes 851 original/placed state-machine cases and 851 complete cases for each private C context, with 35 stubbed projectile callbacks per context. It checks final DATA and ordered calls, clock wrap and threshold, both animation directions, switching/firing boundaries, slot-zero reads, callback mutations, saved registers, stack, and the original raw EAX/arithmetic flags. The improved transfer context additionally requires original EAX, arithmetic flags and maximum stack depth in every case: all 851 pass with zero differences. The base/state contexts still have 73/520 EAX-result differences and 422 flag differences each. None of the complete contexts is byte-identical to the original routine. A separate negative frame -1 case seeds distinct pairs before the nominal table; private-code mutations that alias its read to frame -1053 are rejected in all contexts. Twelve context controls and one private-code control run per context, plus eleven placed-code controls. The model does not establish volatile access traces, clock-interrupt interleavings, malformed-save C equivalence or projectile gameplay; selected access order is checked separately from the original instruction groups.

`initialize_board_actors` now has 5,569 native C bytes and 415 DATA sites in 139 placed runs. The original three compact operations supply 85 bytes; a full typed configuration context adds 4,271 bytes in 281 complete operations, coalesced into 71 runs. These comprise 37 saved-position X/Y pairs (1,521 bytes) and 244 scalar sequence, health, lotag, Z-offset, profile, projectile, mode and first-waypoint assignments (2,750 bytes). A truthful signed-short AX slot identity retains all 1,524 runtime-indexed stores in the 30,235-byte private translation instead of folding the slots into constants. Source reconstruction builds on the previously recovered typed field layout; this coverage increment is not a fresh-rewrite speed measurement. The remaining 26,734 assembly bytes occupy 121 runs, including the original return and remaining configuration setup.

All eight actor objects are guarded in full before slicing: the 105-byte three-public compact object and the 30,235/31,119/31,347/30,234/31,425/31,450/31,450-byte indexed, destination, destination-value, disable-loop, clobber, offset and EAX contexts. CODE hashes, public/segment layouts, raw semantic OMF EXTDEF/PUBDEF/LNAMES/SEGDEF/GRPDEF records, and all parsed fixup forms, names and raw addends are pinned. The indexed context guards all 2,579 DATA fixups, including the 2,261 outside its selected operations. The typed views have distinct external names wherever an existing translation unit exposes a flat array. Expanding the two original address macros produced the exact original 32,303 bytes before omitted C ranges were removed; both source and compiler intervals coalesce only when adjacent. The destination context separately guards all 2,579 DATA fixups, including 2,561 outside its selected operations.

The compact actor fixture still passes 48 operation-model and 48 private-helper cases, plus two whole original/placed replays. The new indexed fixture passes 562 typed operation cases using complementary poisoned register bits. Exact operation-kind field tuples and complete partitions of every original/compiler run reject incomplete coordinate metadata. Five whole original/placed runs preserve 3,079 ordered DATA writes, all registers/flags, and all 281 masked entry contracts. Five complete private-C runs match final DATA, the write multiset, all 501 ordered disable writes and saved registers, but return different EAX in all five cases; flags happen to agree. Private full store-order and raw-EAX equivalence are not claimed, and no whole-routine byte-exact C replacement is claimed. Eight new context controls, three code controls and three metadata controls reject hidden code/relocation changes, wrong field values/strides, missing Y writes, interval gaps and an omitted AX input bit. The earlier compact fixture's ten context and three code controls remain active.

The destination context adds 18 complete field assignments, 250 native bytes and 18 DATA sites in nine runs. Actual zero and byte-offset identities in EBX and EDX reproduce the original address and value lifetimes. Eight intervals also contain the compiler-generated next-slot EAX load at its original position. Their 40 bytes are included in the 250-byte increment; no assembly instructions are injected. The fixture passes 36 complementary-register operation cases and five strict whole original/placed replays. Five complete private runs match final DATA, write multiset, ordered disables and saved registers, with zero observed EAX/flag differences; full private store order and byte identity are still not claimed. Eight context, three code and 44 metadata controls check all eight interleaved setup records, all 18 store offsets/widths, complete fields, partitions and live AX inputs. Independent review found the initially unchecked later setup metadata; all records are now checked against decoded original and private instructions, with deletion and alteration controls for every setup.

The next 401 native bytes comprise 27 destination-value assignments (368 bytes, 27 DATA sites, 19 runs) and the complete 501-slot disable loop with its entry frame (33 bytes, one DATA site). The value context passes actual ESI/EDI/EAX values through truthful identities. It preserves 175 of the earlier 250 destination bytes, so the original destination context continues to supply all of its existing ranges; only new disjoint operations are counted. Its fixture passes 54 operation cases and five whole replays, with eight context, three code and 34 metadata controls covering all six additional interleaved next-slot records. All 2,579 private DATA fixups are guarded, including 2,552 outside the selected value operations.

The loop condition's conservative EDX identity matches only in the complete constructor allocation context. The prefix includes all six register saves, both unchanged internal branches, 501 ordered byte writes and the fallthrough into retained assembly. Ten prefix cases independently check the complete DATA result, every write, EAX/ECX/EDX, arithmetic flags, stack depth and all six saved words. Five whole original/placed replays preserve the original 3,079 writes, registers, flags and frame restoration; five complete private-loop contexts check final DATA/write multiset and saved registers, with five diagnostic EAX differences and zero flag differences. Four code controls change the final slot bound, entry jump, back-edge condition and saved EBX; eight context controls include excluded return/addend and structural/fixup changes. The complete 30,234-byte loop context guards all 2,579 DATA fixups. Review also caught a fixture address dictionary shadowing its mode flag; the dictionary was renamed and all three indexed/destination modes were rerun before full validation.

A prior 115-byte increment comprises six destination assignments (87 bytes, six DATA sites, six runs) from conservative ESI/EDI value clobbers, plus two complete destination-X assignments (28 bytes, two DATA sites) from the existing value context. The clobber context pins all 2,579 DATA fixups, including 2,573 outside its selected assignments. Its fixture passes 12 operation cases, five whole replays, eight context controls, three code controls and nine metadata controls. All earlier contexts remain active because the clobber context loses 210 of the prior 618 destination bytes. Related compiler flags are derived from one selector to keep the DOS argument tail short.

Actor 104/105 X each use two compiler fragments around an omitted waypoint store. Only the register-only MOVSX is moved past that store; it reads AX, writes EDX and changes no flags, and the store reads no EDX alias or memory and writes no register or flags. The complete assignment and typed DATA relocation remain at their original addresses. Separate fragment metadata preserves both parts and leaves the waypoint store excluded; existing contiguous-operation partitions stay strict. The fragment fixture passes 30 independent typed operation cases and 15 whole original/placed plus natural/commuted replays, each preserving 3,079 ordered writes, final registers/flags and frame. It checks original/placed AX, private AX and suffix EDX, all omitted-store addresses/values and site visitation. Fourteen controls reject omitted/partial fragments, wrong metadata and fields, an EDX-dependent gap with a runtime counterexample, and two byte-identical wrong-actor placements; eight full-context controls remain active. Independent review found the missing original-entry check before those duplicate-site controls were added. These 28 bytes requalify preserved compiler output without another compile; they are not a fresh-rewrite speed measurement.

The offset context adds another 433 native bytes and 29 DATA sites in 29 complete assignments and 25 runs. A conservative EDI clobber at the empty EDX-offset capture keeps zero preparation after the shift, reproducing actor 104 Y and related lifetimes. Its fixture passes 58 complementary-register operation cases and five whole replays, with eight context, two code and four metadata controls. It guards all 2,579 private fixups, including 2,550 outside the selected operations. The source still carries the actual slot and byte offset; no instructions or fake return values are inserted. The new context retains only 335 of the earlier 733 destination bytes, so every previous context remains active.

A conservative EAX clobber on the actual fourth-field value adds the complete actor 104 parameter-two assignment: 14 native bytes and one DATA site. Its full 31,450-byte context and all 2,579 DATA fixups are pinned; earlier contexts remain because it reproduces only 782 of their 1,166 destination bytes. Two complementary-register operation cases and five whole replays pass, with eight context, two code and four metadata controls. The omitted-AX-bit control explicitly poisons the omitted bit opposite its required value, supporting even slot indices as well as odd ones.

`collect_input_` now supplies 2,000 native C bytes, 195 DATA sites and three relative CODE calls in 61 phases. A compact void clamp service adds 172 bytes for complete cursor X/Y and map-scale operations, with seven DATA sites and twelve branches; every earlier byte remains in its original context. All 80 selected branches retain logical successors, opcodes and widths. Five complete private contexts (1,300, 2,412, 3,195, 3,204 and 176 bytes) guard all 123, 199, 277, 281 and seven OMF fixups, including excluded calls, wrappers, stack operations and raw addends. Their two/two/three/three/zero relative CODE calls are fully guarded; only the original three are placed, and none creates an LE pointer. Remaining input assembly occupies 1,097 bytes in 17 runs.

The new helper uses an EBX argument and a signed-short scale argument via ESI, preserving every other GPR. Its EBX-only returned-value ABI still used EAX for joins; operation-scoped locals fixed X/Y, and removing the last returned local by making the helper void fixed scale. Its 172 selected bytes exclude the private three-byte SI sign extension and RET. The source documents coherent register/DATA samples and stable memory. It is a private normalization service, not a whole-input ABI substitute.

The clamp guard/ABI fixture passes 287 independent private-service cases with two poisoning patterns and every branch outcome. It verifies the mathematical clamp stores, signed SI, all promised GPRs and return through a sentinel; thirteen controls reject incomplete phases, missing stores, wrong branches/bindings, hidden code, DATA target/form/frame/addend changes and private SI signedness/clobber errors. Void has no C return-value contract. The original/placed cursor replay separately covers the actual mode-dependent fragment `0x2d9fe..0x2de0c`, its added twelve branch sites, coherent X/Y/scale EBX inputs and preserved SI high bits.

The earlier vertical-offset operation remains 83 bytes, including its 57-byte clamp/continuation extension. Its final jump to view adjustment stays checked.

The FIFO context uses distinct volatile byte aliases bound to the actual read/write DATA locations. Its 52-byte phase retains all four read-cursor samples per nonempty iteration and the original write-cursor observation. Both exits reach the retained POP EBP before the incumbent C return; private local cleanup stays excluded. The full context changes 17 earlier action bytes, so it does not replace the existing action context. A dedicated guard fixture rejects 12 metadata, opcode, cleanup, return and typed-fixup mutations, including an altered addend with both digest checks disabled. Metadata controls cross-check the manifest; the production binder independently verifies every placed byte and LE site against the pinned image. The existing action fixture replays the newly installed FIFO in the full original/placed tail.

The new action fixture passes 6,066 original/placed cases with two complementary register patterns. It verifies ordered writes, configurable-key aliases, signed brightness wrapping, all allowed brightness-call clobbers, phase-boundary GPRs and masked arithmetic flags, and the real six-save caller frame through the retained POP EBP and compiler-generated five-pop/RET suffix. Each seed has 4,051 terminating and 2,015 cyclic cases; stable malformed FIFO states are observed for 64 updates and a repeated 32-step cycle. Fifteen controls reject metadata gaps, wrong logical branches, changed normalization/sign extension/return registers, omitted volatile reads and private-context/CODE fixup mutations. Brightness hardware is stubbed; asynchronous FIFO producers and a whole private-function ABI substitution are not modeled.

The supplemental history view covers the actual `0x28a300`-byte LE DATA object. Signed index post-increment may wrap and only has an upper reset, so stores can reach DATA bytes `0x75292..0x85299`. A declared four-word table or invented enlarged history object would not prove those accesses valid. Five rebased full-DATA addends preserve the dynamic store and four volatile sample loads. No volatile access is moved. The independent map-pan pair commutes through distinct registers; the private X-coordinate load also commutes across its AX-based Y store. The production BX-based Y store retains its original position. Excluded private DX/AX spills and DX reload do not enter the six-save production frame: retained paths carry the actual motion words, and selected instructions never access ESP.

The existing selection, keyboard and post-poll fixtures still pass 1,096, 3,762 and 5,766 cases respectively. Their primary private context and 817 selected bytes are unchanged. The post-poll model uses two complementary register/clobber patterns and stubbed mouse BIOS/scaling calls; DATA/writes/calls agree in the private algorithm, but its raw registers remain diagnostic. Whole-input C or private-frame substitution is not claimed.

The new cursor fixture passes 4,941 cases with two complementary register patterns against original and freshly bound production execution. Its mutable-byte model checks all ordered DATA writes, final modeled/written bytes, complete GPRs and masked arithmetic flags at fragment boundaries and protected stack. Live DX, AX/CH, EBX and SI/ECX contracts are checked explicitly, including full signed EBX at vertical-clamp entry. All 24 selected cursor and clamp branch sites cover every conditional outcome. Negative history indices include aliases into active buttons, cursor words, smoothing state and the packed forward byte; incoming index -14798 changes that byte before the forward blend rereads it. Both positive-view exits are exercised. Sample reads must occur in order 1,0,2,3. A mutation with correctly moved relocation sites preserves every result, GPR and flag but is rejected solely for changing that volatile observation order. Twenty-one controls cover metadata/branch provenance, signed ring bounds, view increments, vertical lower/upper bounds and continuation, dependencies, excluded private stack/store/return instructions and DATA target/form/frame/addend changes. A same-opcode branch from another C condition is rejected by its logical successor map and independent private fragment bounds. Stable memory is assumed; no interrupts, live BIOS behavior or action-packing continuation is modeled here.

Fresh routine and fragment probes pass 40 and 14 exact spans respectively, with four input fixtures each. The focused workflow builds and freshness-checks fixture object prerequisites while preserving the requested verification/fixture scope. Input fixtures declare and use their assembly directory, so fresh builds do not depend on a hidden prior NASM output. Research-public probes still require one object. The existing CLI regression also checks prerequisite freshness, assembly opt-in and conservative reported scope.

The encounter spawn prefix supplies 591 native C bytes and 23 DATA LE sites; compiler-managed EBP save/restore adds two more bytes. Three readable sources provide four full-algorithm contexts and two compact witnesses, supplying 36 selected aliases. An ordinary long local keeps the spawn height in EBP across calls. Truthful empty identities stage signed tags, the partial clock and the full unsigned initial counter. The placed slices preserve the original six-save frame, 184-byte locals, ten call destinations and checked branch targets. Full private code, four 160-byte literal prefixes, both compact witnesses' zero-byte prefixes and every ordered OMF fixup record are guarded before cropping. One retained assembly run contains the remaining six instruction bytes, `IMUL EBX; SHRD EAX,EDX,7`; the 160-byte tables remain assembly data. No complete private context is claimed as an exact replacement.

The prior 34-byte increment comprises 23 byte-conversion/mask bytes and 11 signed shift-count bytes. Real register projections and disjoint byte-lane joins express the zero-extended RNG byte without changing EAX. The same pure DX conversion is independently placed at three original draws; the BX copy and XOR omit only a private spill that changes none of their inputs or flags. All original calls remain in their previous C spans. The shifted-count context writes the complete four-byte local through a union, then reads its initialized low signed word; actual counts are 0 or 1. A full RNG trial grew the frame to 188 bytes and was not integrated. Only the compact witness's pure conversion/mask slices qualify.

The latest 42 native bytes cover position masking/indexing (13), low-word tile staging (16), and width/repeat operands (13). A real DX word is promoted into EBX before the two position loads. Capturing the tile word in EDX may leave its upper word unspecified; unsigned addition followed by the short tile store ignores those bits, and the placed original byte conversion supplies zeroes. The AX width load and DL-to-AL repeat transfer come from the operand context. A standalone four-byte C function supplies the exact signed AX-to-EBX promotion while preserving EAX; its private RET is excluded. Both newly selected absolute fields remain DATA relocations. The compiler's size-optimized low-product and shift/OR probes did not emit the final six original bytes and receive no coverage credit.

The 78-case fixture reconstructs all 597 prefix bytes from current production C objects and retained assembly, checks typed relocations before execution, and compares an independent DATA/frame/call model plus original register and defined-flag results. It covers clock and doubled-tick wrap, strict trigger boundaries, poisoned upper ECX bits, seeded sector hints, signed tile widths and RNG endpoints. Another 91 cases execute the complete byte witness, and 27 check the signed-width witness with poisoned input upper words. The natural operand prefix separately matches modeled DATA, frame and calls in all 78 cases; terminal registers differ in 71 cases and flags differ in none, so that private order is not a shared-ABI replacement. Seven semantic code mutations and 42 context/relocation mutations are rejected, including a zero-extension control that leaves the clipped byte unchanged but produces the wrong EBX result. Two checksum-valid moved-public controls preserve their bodies and complete fixup sets; explicit empty-prefix guards reject them before binding. RNG, sound, sector lookup, spawning and list insertion are stubbed; no map/assets/live allocator behavior is claimed. The frame fixture binds both EBP instructions from C objects and reports all 58 frame bytes as C.

The encounter actor-state decisions add 95 native C bytes and four DATA LE sites, with no inline instructions. Five slices from the existing latch context provide 86 bytes; a new C reset helper provides the nine-byte immediate word store. Dead private EAX/ECX copies and a redundant TEST are excluded after successor/register/defined-flag proofs. The complete 1,249-byte public and 160-byte literal prefix are guarded; all 85 OMF fixups are pinned, including internal targets, frames, displacements and excluded external names. Five existing branches are placed with checked displacements. The 180-case fixture compares both handoffs, full DATA/frame/register state and defined flags with stubbed near-condition calls, including synthetic signed and poisoned high-word returns. Two code controls and nine context mutations are rejected with diagnostic checks and an unchanged OMF re-encoding control.

`play_sound` is entirely compiler-generated C: 755 native bytes and 57 LE sites, with no inline or standalone assembly. Its 18 linked spans cover the complete routine; the assembly source and all three assembly registrations are removed. Slot scanning, cache lookup, archive loading, descriptor initialization, positioning, options and queue/results supply 659 bytes. The final entry and return supply 96 bytes from a valid 760-byte full-algorithm context and a separate 15-byte signed-predicate context. Their selected slices contain 8/43/6/30 entry bytes and 2/7 return bytes. Neither complete private context is a byte-identical replacement by itself.

The kept MOV EDI,EAX dominates an omitted idempotent MOV EAX,EDI. Both registers retain the incoming sound number through readiness checks; the fixture asserts that equality at the original comparison. The independent predicate supplies the exact CMP EDI,163, whose flags feed the compiled signed JLE. Two existing near-jump displacements are checked against the private epilogue and rebound to the original shared epilogue. The eight-byte scratch frame and ESI/EDI/EBP saves/restores remain exact. All 760/15 private bytes and all 64 ordered frame-context fixups are guarded, including excluded callback CODE pointers and the five-byte success load. That load and its DATA LE site are checked against the independently compiled queue success path. The legacy `update_audio` audio-enable declaration now agrees with the unsigned-byte producers; its linked code is unchanged.

The body contexts retain their full guards, including the 109-byte scan's excluded cache guard and the 79-byte cache lookup's private return. Queue placement restores the original order of two independent MOVs; natural-order equivalence is tested only under mapped, writable, normal-completion conditions. Each linked C span verifies exact bytes and typed LE sites before replay. The sound fixture passes 60 placed and 60 natural-queue-order cases, 60 cases executing the full private context, 21 private predicate cases, and a direct archive guard case with the original frame. It rejects 85 context/placement controls and seven relocation-class controls, including private callback typing and reversed predicate suffixes. Formatting, memset, seek/read, positional audio and queue operations are stubbed; callbacks are checked as addresses without invocation. Production IDs are 0..163, with -1 backed only by the fixture. These checks do not establish live asset or driver behavior.

The bounded agent trial completes the remaining gameplay row setup (18 bytes, one LE site) and status-panel entry (84 bytes, five LE sites). Both routines now link entirely from compiler-generated C, with no inline instructions; their assembly sources are removed. Full private-context hashes and fixup identities guard all selected and excluded code. Empty register identities and independent setup slices preserve the original handoffs without emitting handwritten instructions. These are preserved C candidates requalified against current tools, not a measurement of fresh rewrite speed. The gameplay fixture covers the complete controller and 256 placed/private row handoffs; the panel fixture covers 40 placed and 80 private-context cases. Drawing, formatting and controller callees are modeled by fixture callbacks.

The first revised-agent trial used a bounded Luna probe and an independent Sol review. The probe freshly compiled both candidates with zero cache hits and passed exact checks in 3.70 seconds (2.59 seconds compiling), after one parent correction for a premature script-path blocker. Review accepted without corrective intervention. CI discovery also needed one correction from a PR-only wrapper to the generic paginated push-run API. Both corrections were added to those profiles. The full parent gate passed 406 tests and 145 fixtures. That trial removed three overlapping helper roles; the subsequent [controlled comparison](WORKFLOW-COMPARISON.md) retires probe and CI-monitor roles as well. Research and review remain, with ready commands and CI observation handled directly. Per-agent token counters are unavailable, so this trial establishes no token-saving percentage or fresh-rewrite speedup. The broader restoration goal was paused during that configuration trial.

`update_level_sector_puzzle_` is restored in readable C: 932 bytes and 59 LE sites, with no inline instructions. One C translation unit compiles twice into three selected phases (410/64/458 bytes); five existing branch edges change displacement only. Neither full compiler public matches by itself. Its differential fixture passes 128 cases and rejects both activation-tag and exit-destination code mutations.

`level_encounter_exit_`, its tile latch, frame operations, and second actor update contribute 569 exact native C body bytes and 37 LE sites from one C source compiled in two private contexts, with no inline assembly. The exit phase is 261 bytes; the latch phases total 138 bytes. The latch fixture passes 360 cases and rejects the state and sound machine-code mutations. It compares natural compiler order with linked order; the index and zero phases commute. The frame fixture covers four cases and rejects a typed CODE pointer mutation and a POP EDI mutation. Its 56 bytes span four aliases of 5/39/6/6 bytes with two typed CODE fields. The original 184-byte frame and six saves remain; PUSH/POP EBP are two retained ASM instructions, and the 13-byte return path is stitched from a C release, ASM POP EBP, and C register restore. The second actor update adds 114 bytes and seven LE sites from the existing latch context. The encounter retains 599 assembly body bytes and 160 assembly table bytes. The private publics are 1,225 and 1,249 bytes, each preceded by a separate 160-byte literal prefix; only selected exact slices are linked, with no C credit for those prefixes or tables.

Save and load are fully compiler-generated C: 5,432 load bytes with 254 LE sites and 5,409 save bytes with 253 LE sites. All 10,841 original instruction bytes link from 55 checked C spans, with no inline instructions. Both assembly sources are removed. A bounded character view of the complete DATA object preserves the serialized field order and widths; pointer-table conversions use unsigned 32-bit address arithmetic. Complete private-context hashes, fixup forms/addends and branch destinations are guarded. The attribution checker also verifies 156 pre-existing native C bytes that were previously unmeasured; those are separate from the 10,841 assembly bytes replaced here.

The seven save/load fixtures cover 465 literal field records, dynamic lengths, all 512 pointer-table indices, status fields/messages, slot opening, player chains and frame returns. They test partial/empty transfers, caller-clobber poison, complete DATA/frame guards, native forward-overlapping append and native string lengths. Primitive stream operations and player initialization are modeled where hooked. The four round trips concern pointer-word conversion only; these fixtures do not establish end-to-end DOS save/load or malformed-file handling. Shared-tail marker classification requires matching relocated E8 callees, operands, FLAT frames/addends and a terminal near RET; regression tests reject indirect and unverified LOOP-family transfers.

`animate_ripple_texture` is entirely compiler-generated C: 855 bytes, 37 LE sites and no inline instructions. Its 81 linked C spans cover the complete routine. A readable 865-byte full-algorithm context supplies the final 43 save/restore and control-transfer bytes; raw context bytes, all 39 fixup forms/targets/addends, compiler branch targets and placed destinations are guarded. Packed row and tile types preserve the original unaligned four-pixel operations. The initializer's offset-array declarations now agree with the unsigned dword readers while retaining its existing store code.

Eight ripple fixtures cover toroidal borders, seven-neighbor filtering, radial setup/sampling, particle updates, output packing, borrowed frame slots and register restoration. The control fixture verifies 399 edges, two save/restore cases, 32 private-model cases, 32 production cases and six mutations. Whole-routine behavior uses a stubbed RNG and three synthetic samples per radius; separate radial fixtures cover 9,600 setup cases and 7,680 sample cases. The actual RNG ABI was checked against the pinned executable. The standalone ripple assembly source and registration are removed.

Video-mode setup links all 834 body bytes and 75 LE sites from C contexts: 826 compiler-generated bytes and eight inline bulk-clear bytes. Its generated dispatch table supplies another 32 data bytes and eight CODE relocations. Both standalone assembly source units have been removed. Twelve compiler branch operands retain their opcodes and widths while targeting the original shared paths. The 37-case initialization fixture covers allocator failures, zero/one/multiple planar pages, state fields and the full register frame. Its three checksum-valid object mutations guard the complete 883-byte display context, including unlinked instructions.

The final dispatch fixture installs the compiler-generated table and compares 1,280 placed dispatch cases and 40 private-table cases. It checks all 256 mode bytes, signed multiplication overflow, poisoned high register bits, ordered reads and all eight entry consumers. Six controls reject private context mutations, a wrong table target and incorrect CODE/DATA typing. The complete 490-byte context and all 60 fixup forms and identities are pinned.

Both stereo state blocks contribute 125 native bytes and 16 LE sites from two ordinary-memory C contexts. Independent register assignments and disjoint stores link in original order; all 13 reordered instruction pairs commute. The 129-byte raw group, both public layouts and all fixup identities/forms are pinned. The dedicated fixture passes 20 cases (60 original/placed/natural executions), four state-code mutations and four checksum-valid mutations of excluded private stack/return instructions. It checks high-bit backend bytes, poisoned live registers, CH preservation, ordered state writes, flags and shared return restoration.

The masked-wall renderer links 1,171 compiler-generated bytes, 106 LE sites, and eleven relative calls. C supplies the complete animation call and wrapped tile update, and the fill count tests, shifts, and arithmetic. The original alignment tests and string stores remain in assembly. The 151-case fixture checks frame and material arithmetic, clipping, picking, stubbed renderer handoffs, and fill memory guards across all four alignments.

The large sprite renderer links 9,456 compiler-generated bytes, 581 DATA LE sites, and 14 relative calls. Floor-sprite picking, material state, mapping setup, the raster calls, and shared frame release add 517 bytes, 52 DATA LE sites, and four relative calls. Six material cases and four mutations check the loader and rasterizer arguments, mapping fields, and frame handoff with stubbed callees. Wide products, selected branches, and the jump to the shared restore routine remain in assembly.

The screenshot encoder uses 471 compiler-generated bytes and 45 LE sites. Its new final-flush and error phases keep the original stack loads and branches. The 33-case fixture checks header guards, filename digits, sequence wraparound, palette handoff, and empty, complete, short, and failed writes. File calls are stubbed. The 848 assembly bytes include pixel and palette loops and the shared return.

The masked renderer projection links 359 exact bytes with 25 LE sites from the historical Build C context. Marker verification attributes 309 bytes to the compiler and 50 to five inline helper invocations. The next instruction remains the original assembly jump into the 930-byte sort and draw continuation.

The receiver has 916 native C bytes, 0 retained ASM bytes, and 65 LE sites, with no inline assembly. Its behavior oracle passes 104 cases and two controls. Private RETs remain unlinked and guarded.

`getpacket_` has 1,429 native C bytes, 0 retained ASM bytes, and 80 LE sites. Its behavior oracle passes 110 cases and three controls. Both routines use selected compiler contexts; neither full main public is byte-identical by itself.

`dispatch_main_menu` has 507 C-linked image bytes and 2 retained ASM body bytes, with 30 C LE sites. Four instruction-aligned C phases cover source bytes 0–41 once. The original 32-byte jump table and alignment byte remain assembly; the checked compiler table is unlinked. Watcom emits the shared guard once, linked at two disjoint original addresses: this adds 13 linked image bytes and zero new unique compiler bytes. The only body blocker is the final 2-byte false-path JMP: Watcom merges the source flow, so keep its original opcode width. The behavior oracle passes 1,442 cases and two controls.

The palette lookup clearing loop contributes 19 compiler-generated bytes and one LE site. Empty register identities preserve EBX without emitted inline instructions; the private compiler RET remains unlinked. Three guarded cases check empty, one-slot and full-table clears, EIP at the handoff, and EAX/EBX/ECX/EDX/ESP. Two code and pointer mutation controls are rejected.

## Reproducible evidence

The saved full validation and audit artifacts verify the pinned image:

- Current full validation: `work/board-late-build/validation.json`.
- Weapon animation state machine, private replay and controls: `work/reset-82ae95d/weapon-animation.json`.
- Encounter spawn prefix and context controls: `work/reset-82ae95d/encounter-spawn.json`.
- Encounter frame behavior: `work/encounter-frame-build/encounter-frame-behavior.json`.
- Video initialization handoff: `work/setmode-display-handoff.json`.
- Video setup and allocation behavior: `work/reset-82ae95d/setgamemode-init-behavior.json`.
- Stereo original/placed/natural behavior: `work/reset-82ae95d/setgamemode-stereo-behavior.json`.
- Dispatch and generated table: `work/reset-82ae95d/setgamemode-dispatch-behavior.json`.
- Ripple control and full-routine replay: `work/reset-82ae95d/ripple-control.json`.
- Ripple texture oracle: `work/reset-82ae95d/ripple-texture-behavior.json`.
- Save field transfers: `work/reset-82ae95d/save-field-io.json`.
- Save pointer conversions: `work/reset-82ae95d/save-restore-steps.json`.
- Save slot opening and frames: `work/reset-82ae95d/save-slot-open.json`.
- Save player and finish paths: `work/reset-82ae95d/save-players-finish.json`.
- Trial agent outcomes: `work/agent-role-trial/outcomes.json`.
- Gameplay row and controller: `work/reset-82ae95d/gameplay-update-behavior.json`.
- Status-panel placed and private contexts: `work/reset-82ae95d/status-panel-behavior.json`.
- Attribution audit: `work/sprite-floor-material-audit.json`.
- Actor completed-offset models and replay: `work/reset-82ae95d/board-actor-offsets.json`.
- Actor EAX-lifetime assignment: `work/reset-82ae95d/board-actor-eax.json`.
- FIFO exact placement and context controls: `work/reset-82ae95d/input-fifo.json`.
- FIFO production context and attribution: `work/input-fifo-nov27/production-evidence.json`.
- Action/latch/brightness/FIFO model and return frame: `work/reset-82ae95d/input-actions.json`.
- Parent return-suffix evidence: `work/input-actions-nov27/production-evidence.json`.
- X/Y/scale clamp guard and private service: `work/reset-82ae95d/input-clamps.json`.
- Compact clamp production context and attribution: `work/input-clamp-abi-nov28/production-evidence.json`.
- Vertical clamp production context and attribution: `work/input-clamps-nov27/production-evidence.json`.
- Cursor/map/blending model and volatile history order: `work/reset-82ae95d/input-cursor.json`.
- Fresh routine/fragment probes: `work/input-cursor-fresh-routine/targeted-validation.json` and `work/input-cursor-fresh-fragment/targeted-validation.json`.
- Mouse polling, backward acceleration and strafe decay: `work/reset-82ae95d/input-mouse.json`.
- Keyboard motion and toggle/reset: `work/reset-82ae95d/input-motion.json`.
- Input toggle and selection prefix: `work/reset-82ae95d/input-selection.json`.
- Actor fragmented destination models and replay: `work/reset-82ae95d/board-actor-fragments.json`.
- Actor conservative-clobber models and replay: `work/reset-82ae95d/board-actor-clobbers.json`.
- Actor destination-value models and full replay: `work/reset-82ae95d/board-actor-values.json`.
- Actor disable loop and frame: `work/reset-82ae95d/board-actor-disable.json`.
- Destination actor models and full replay: `work/reset-82ae95d/board-actor-destinations.json`.
- Indexed actor models and full replay: `work/reset-82ae95d/board-actor-indexed.json`.
- Actor operation and whole-initializer replay: `work/reset-82ae95d/board-actor-groups.json`.
- Unit test log: `work/reset-82ae95d/logs/unit-tests.log`.
- Encounter latch behavior: `work/encounter-latch-build/encounter-latch-behavior.json`.
- Puzzle exact slices, relocations, and behavior: `work/sector-puzzle-build/sector-puzzle-behavior.json`.

Earlier routine-specific artifacts remain available:

- Receiver behavior: `work/menu-guard-build/game-receive-behavior.json`.
- Getpacket behavior: `work/menu-guard-build/receivepacket-behavior.json`.
- Main-menu behavior: `work/menu-guard-build/main-menu-behavior.json`.
