# Fate-RE

Byte-identical reconstruction of the October 18, 1996 DOS demo of Fate.

**AI disclosure** — AI performed the entire restoration of this demo.
The original game and engine are the work of their credited authors.

The `main` branch tracks the ongoing C restoration. The
[`assembly` branch](https://github.com/fgsfds/Fate-RE/tree/assembly) preserves
the earlier assembly reconstruction.

## Restoration progress

The [FPU probe type test](src/runtime/fpu_probe_initial.c) now emits the
two-byte register test from C, preserving the flags used by the next branch.

The [FPU probe type load](src/runtime/fpu_probe_initial.c) now emits six
additional bytes from C with the original high-byte register binding.

The [FPU probe update](src/runtime/fpu_probe_update.c) now includes its
nine-byte guard alongside the two status stores. The compiler and relocation
checks confirm the original branch and data reference.

The [FPU probe presence store](src/runtime/fpu_probe_initial.c) now emits
six more bytes from C using the verified high-byte register binding.

The [FPU probe update](src/runtime/fpu_probe_update.c) now publishes both
status bytes in C. Object and relocation checks confirm 12 fewer standalone
assembly bytes.

The [path builder](src/runtime/spawn_path.c) now clears the saved separator
in C. The Watcom marker comparison confirms two fewer inline bytes.

The [heap release](src/runtime/dos_free.c) now generates the high-byte clear
in C. The marker comparison confirms two fewer inline bytes.

The [format conversion](src/runtime/format_value.c) now generates the
decrement in C. Marker instrumentation changes scheduling in this routine.
The [reviewed transfer](tools/data/watcom-format-transfer.json) records the
one-byte attribution change after comparing the complete ordinary objects.

The [heap growth store](src/runtime/near_heap_growth.c) now uses C for two
previously inline instruction bytes. Corrected diagnostic branch targets also
allow the marker audit to measure additional heap routines. The table includes
those newly attributed bytes, so its assembly total can rise despite the store
conversion.

The Watcom marker audit now measures 23 additional heap routines using
diagnostic branch widening. It attributes 119 previously unknown bytes to
inline assembly and 327 to compiler instructions. The increase in known
assembly reflects the improved measurement.

The [heap cursor](src/runtime/near_heap_allocate.c) now clears its skipped
size in C. CODE and fixups match. The marker audit still leaves the enclosing
object unattributed, so the published assembly total does not decrease.

The [substring search](src/runtime/strstr.c) now advances both scan positions
in C, removing two more inline bytes. The complete object and fixups match.

The [substring search](src/runtime/strstr.c) now loads both scan bytes in C,
removing four inline bytes. The marker audit verifies the original branches.

The [concatenation intrinsic](src/runtime/string_format_helpers.c) now binds the
destination register in C, matching four additional entry bytes. The exact
executable remains unchanged.

The [format converter](src/runtime/format_value.c) now advances and stores argument cursors in C. The [string search](src/runtime/strstr.c) also loads the pattern byte in C, removing 11 inline bytes in total.

The [environment copy](src/runtime/environment_copy.c) now initializes its string counter in C, removing two inline bytes. CODE and fixups remain identical.

The [environment allocation](src/runtime/environment_copy.c) now computes the allocation size in C, removing four inline bytes. CODE and fixups remain identical.

The [environment copy](src/runtime/environment_copy.c) now clears the vector offset in C, removing two inline bytes. CODE and fixups remain identical.

The [DOS access translation](src/runtime/dos_access.c) now copies the error word in C, removing three inline bytes. CODE and fixups remain identical.

The [DOS access helper](src/runtime/dos_access.c) now initializes the service register in C, removing four inline bytes. CODE and fixups remain identical.

The [DOS access helper](src/runtime/dos_access.c) now sets the error-code high byte in C, removing two inline bytes. CODE and fixups remain identical.

The [string copy](src/runtime/string_format_helpers.c) now includes its epilogue in the C object, replacing three standalone bytes with two inline bytes and a compiler-generated return. Corrected markers also attribute the previously unresolved body.

The marker audit now accepts branch annotations with or without a space after the comma. This resolves eight routines and attributes 144 previously unknown bytes to the compiler.

The [command-line parser](src/runtime/parse_command_line.c) now initializes its counter and stores argument pointers in C, removing 10 inline bytes. The exact build and 499 fixtures pass.

The [DOS path parser](src/runtime/spawn_path.c) now reads and binds more cursor bytes in C, removing 15 inline bytes. The exact build and 499 fixtures pass.

The [DOS path parser](src/runtime/spawn_path.c) and [stream formatter](src/runtime/format_stream.c) now bind their arguments in C, removing 10 inline bytes. The exact build and 499 fixtures pass.

The [DOS access error path](src/runtime/dos_access.c) now copies its result registers in C, removing six inline bytes. The exact build and 499 fixtures pass.

The [DOS path parser](src/runtime/spawn_path.c) now advances and binds its cursors in C, removing 17 inline bytes. The exact build and 499 fixtures pass.

The [heap growth path](src/runtime/near_heap_growth.c) now sets its allocation bit in C. CODE and fixups match, and all 499 fixtures pass. The marker audit still leaves this routine unattributed.

The [format engine](src/runtime/format_engine.c) now clears its flag byte in C, removing two inline bytes. The exact build and 499 fixtures pass.

The [heap resize path](src/runtime/near_heap_resize.c) now computes the backing address and page rounding in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [heap rounding helper](src/runtime/heap_request_rounding.c) now masks and clears the size bytes in C, removing 11 inline bytes. The full build and 499 fixtures pass.

The [format converter](src/runtime/format_value.c) now initializes and advances length scans in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [stream formatter](src/runtime/format_stream.c) also binds the flush argument in C, removing two inline bytes. The full build and 499 fixtures pass.

The [stream formatter](src/runtime/format_stream.c) now expresses mode handling and status restoration in C, removing 47 inline bytes. The full build and 499 fixtures pass.

The [hex formatter](src/runtime/format_numeric.c) and [stream formatter](src/runtime/format_stream.c) now use C register bindings for four more bytes. The full build and 499 fixtures pass.

The [segmented scans](src/runtime/bounded_far_strlen.c) and [fixed-point formatter](src/runtime/format_numeric.c) now bind their entry registers in C, removing 12 inline bytes. The full build and 499 fixtures pass.

The [radix formatter](src/runtime/format_radix.c) now binds its output and radix in C after frame setup, removing four inline bytes. The full build and 499 fixtures pass.


[The fixed-point formatter](src/runtime/format_numeric.c) now sets up the radix and integer registers in C, removing nine inline bytes. The stack load remains inline.

[The substring search](src/runtime/strstr.c) now uses the Watcom strlen intrinsic to measure the needle, removing ten inline bytes. The complete public still matches.

[The hexadecimal formatter](src/runtime/format_numeric.c) now uses the Watcom strlen intrinsic for its scan. Both public bodies still match.

[The hexadecimal formatter](src/runtime/format_numeric.c) now initializes the scan value and adjusts the count in C. The scan instruction remains inline.

[The hexadecimal formatter](src/runtime/format_numeric.c) now initializes its scan count in C, removing three inline bytes. Both formatter publics retain their original code.

[The DOS search status helper](src/runtime/dos_search_status.c) now clears the result in C. Both carry paths retain the original branch layout.

[The float widening helper](src/runtime/software_float_widen.c) now clears the infinity result in C, removing two inline bytes. The shared return transfer remains inline.

[The float widening helper](src/runtime/software_float_widen.c) now doubles the low word in C. The carry-dependent high-word rotation remains inline.

[The float widening helper](src/runtime/software_float_widen.c) now clears its subnormal counter in C, removing two inline bytes. The complete public still matches.

[The software float truncation helper](src/runtime/software_float_truncate.c) now uses C subtraction for its two-byte register clear. The marker comparison verifies the complete helper.

[Stream allocation](src/runtime/allocate_stream.c) now computes the recycled-stream flag in C. The complete 168-byte public and its fixups remain unchanged.

[ASCII case comparison](src/runtime/compare_ascii_case.c) now uses C byte assignments for eight previously inline instruction bytes. Both public bodies and their fixups remain unchanged.

The [coordinate readers](src/runtime/graphics_coordinate_reads.c) and existing clipping context supply eight additional compiler-generated bytes.

The [extended-field stores](src/runtime/extended_field_stores.c) and existing writers supply 41 compiler-generated bytes at 12 sites. Their [768 comparisons](tools/check_extended_stores.py) verify memory, registers and flags.

The [extended-field readers](src/runtime/extended_more_fields.c) and existing readers supply 278 additional compiler-generated bytes at 86 sites. Their [5,504 comparisons](tools/check_more_extended_fields.py) check register and flag preservation.

The [floating-point word operations](src/runtime/fp_immediate_ops.c) supply 177 compiler-generated bytes at 38 sites. The [register checks](tools/check_fp_immediate_ops.py) cover arithmetic, masks and shifts.

The [extended bit operations](src/runtime/extended_bit_ops.c) supply 129 compiler-generated bytes at 30 sites. Their [6,048 checks](tools/check_extended_bit_ops.py) verify results and register preservation.

The [extended sign operations](src/runtime/extended_sign.c) supply 24 compiler-generated bytes at six sites.

The [exponent biases](src/runtime/exponent_constants.c) supply ten compiler-generated bytes in the signed integer conversion.

The [unsigned word operations](src/runtime/integer_word_ops.c) supply 20 compiler-generated bytes at ten sites. The [8,000 checks](tools/check_integer_word_ops.py) verify register results.

The [extended-value writer](src/runtime/extend_single_store.c) supplies nine additional compiler-generated bytes in the binary64 conversion.

The [x87 slot addresses](src/runtime/fpu_slot_addresses.c) supply 158 compiler-generated bytes at 40 sites. The [5,600 checks](tools/check_x87_slot_addresses.py) verify address results and preserved registers.

The [x87 slot accessors](src/runtime/fpu_slot_fields.c) supply 148 compiler-generated bytes across eight handlers. Their [14,400 checks](tools/check_fpu_slot_fields.py) cover all eight slots and register preservation.

The [text-write buffer helpers](src/runtime/write_buffer_size.c) add 38
compiler-generated bytes, including the original branch. Its
[7,035 comparisons](tools/check_write_buffer_size.py) check the threshold and
register contract.

The [narrowing register helpers](src/runtime/narrow_fields.c) add 17
compiler-generated bytes for exponent rebasing and result packing.
Their [5,000 comparisons](tools/check_narrow_fields.py) check register contracts.

The [float widening routine](src/runtime/software_float_widen.c) now uses
compiler-generated C for magnitude extraction, infinity setup and three
subnormal operations and the low-word mask. Marker comparison measures 19 inline
bytes remaining in the 86-byte routine.

The [extended-number floor model](src/runtime/floor_extended.c) adds six
compiler-generated bytes for the register save, negation and return. Its
[20,264 comparisons](tools/check_floor_extended.py) check the result and
preserved registers. The rest of the original routine remains in assembly.

The [segment-limit update](src/runtime/update_segment_limit.c) matches 38 bytes,
adding 14 compiler-generated bytes to the prior attribution. The [132 descriptor
cases](tools/check_segment_limit.py) cover extender flags and segment limits.
Seven bytes use the LSL selector operation inline.

The heap growth dispatch and limit checks match 65 bytes. The [32 shared-frame
cases](tools/check_heap_dispatch.py) verify extender selection and failure paths.
Three bytes remain inline for the stack request load.

The [heap-list scan](src/runtime/find_growth_region.c) matches all 33 bytes,
including setup and branches. Six bytes are inline for the shared frame.
The [128 replay cases](tools/check_growth_scan.py) cover list boundaries.

The [far-memory move draft](src/runtime/far_move.c) passes 504 protected-mode
comparisons. Seven compiler-generated frame bytes match the original. The
remaining body still uses the verified assembly owner.

The [DOS break adjustment](src/runtime/adjust_break.c) supplies 129 additional
verified bytes, including 13 inline interrupt bytes. Its [484 modeled
comparisons](tools/check_adjust_break.py) cover extender types, allocation
failures, rounding and segment limits.

The [string concatenation intrinsic](src/runtime/string_format_helpers.c)
also supplies eleven verified compiler-generated bytes for register saves,
destination preservation and the return sequence. Segment handling and the
different branch encodings remain in assembly.

The [four-plane capture wrapper](src/runtime/graphics_capture_four.c) supplies 15 compiler-generated bytes and six inline bytes. The two-byte loop branch remains in assembly.

The [even-plane capture wrapper](src/runtime/graphics_capture_even.c) supplies 16 compiler-generated bytes and eight inline bytes, with all three calls bound to their original destinations.

The [planar replacement loop](src/runtime/graphics_bitcopy_loop.c) now supplies five compiler-generated bytes and 15 inline bytes. Six branch bytes remain in assembly.

The planar byte loops for [AND](src/runtime/graphics_bitand_loop.c), [OR](src/runtime/graphics_bitor_loop.c) and [XOR](src/runtime/graphics_bitxor_loop.c) now supply nine compiler-generated bytes and 33 inline bytes. Their six branch bytes remain in assembly.

[DOS shell strings](src/runtime/system_shell_strings.c) now supply 78 verified initialized DATA bytes. CODE attribution is unchanged.

The graphics device tables now use 1,360 C DATA bytes with 324 verified callback relocations.

The adapter classes, palette, fill patterns and coordinate defaults now come from 209 verified C DATA bytes.

The two packed blit wrappers now compile from C with verified calls and explicit segment handling.

The packed-pixel readers now use C for count normalization and masking, with ten inline bytes for segment loads and exact XOR encoding.

Three planar graphics paths reuse 18 verified compiler-generated bytes for the VGA controller port setup.

The graphics adapter probe, font entry and legacy mode checks reuse 38 additional verified bytes from existing C objects.

The legacy graphics mode path reuses 12 verified bytes of the VBE BIOS setup, including six inline interrupt bytes.

The [VGA register probe](src/runtime/graphics_vga_register_probe.c) supplies 129 verified bytes, including 27 inline port I/O bytes. Its [42 modeled comparisons](tools/check_graphics_vga_register_probe.py) cover register and bank responses.

The [text character renderer](src/runtime/draw_text_character.c) adds 186 compiler-generated bytes. Its [120 comparisons](tools/check_draw_text_character.py) cover text memory, glyph sizes, drawing modes and device callbacks.

The [bitmap selectors](src/runtime/bitmap_select.c) supply 84 compiler-generated bytes. Eight original SS prefixes remain in assembly. The [selector check](tools/check_bitmap_select.py) verifies writes with distinct DS and SS bases.

The [graphics row mover](src/runtime/graphics_move_rows.c) supplies 175 verified bytes, including two inline bytes. Its [117 comparisons](tools/check_graphics_move_rows.py) cover modeled callbacks and stack limits.

The rebuilt executable matches **all 741,347 bytes** of the original demo,
including all 23,359 LE relocations. The C restoration is still in progress.

Both builds produce the same 414,639-byte CODE segment. The optional
[Watcom 10.0a build](docs/EXACT-BUILD.md#optional-watcom-100a-modules)
compiles seven [actor patrol functions](src/fate/actor_patrol.c), the
[sector panning loop and table](src/fate/sector_panning.c) and the entire
[input routine](src/fate/collect_input.c) from ordinary C.
The bundled build keeps the earlier C and NASM implementations for users
without that kit.

The [planar capture routine](src/runtime/graphics_capture_plane.c) supplies six compiler-generated shift bytes and 32 inline bytes. Eight branch and test bytes remain in standalone assembly.

The [interleaved capture path](src/runtime/graphics_capture_interleaved.c) supplies 18 compiler-generated bytes and 36 inline bytes. Six branch and frame bytes remain in assembly.

The [planar span finish](src/runtime/graphics_planar_finish.c) supplies eight compiler-generated bytes and 15 inline bytes, including the partial-byte mask.

The [whole-byte planar setup](src/runtime/graphics_planar_whole.c) supplies six compiler-generated shift bytes and ten inline bytes.

The [CGA row steps](src/runtime/graphics_cga_up.c) supply six compiler-generated bytes and 52 inline bytes. The original carry branches remain in assembly. The [2,072 modeled comparisons](tools/check_graphics_cga_up.py) check register and flag behavior.

The [patterned planar tail](src/runtime/graphics_pattern_tail.c) supplies five compiler-generated bytes and 37 inline bytes. The original branches remain in assembly and the transparency reference is verified.

The [patterned whole-byte loop](src/runtime/graphics_pattern_whole.c) supplies ten compiler-generated bytes and 37 inline bytes. Its [260 modeled comparisons](tools/check_graphics_pattern_whole.py) cover VGA writes and register behavior.

The [CRTC bank selector](src/runtime/graphics_crtc_bank.c) supplies three compiler-generated bytes and 17 inline port I/O bytes. Its [3,072 comparisons](tools/check_graphics_crtc_bank.py) check bank state and port transactions.

The [dword fill draft](src/runtime/fill_dwords.c) supplies 50 compiler-generated alignment, store and return bytes. Its [3,104 comparisons](tools/check_fill_dwords.py) check memory and preserved registers across alignments and counts.

The [byte fill draft](src/runtime/fill_bytes.c) supplies 19 compiler-generated alignment, call and tail bytes. Its [2,064 comparisons](tools/check_fill_bytes.py) check memory and preserved registers.

The [CRT argument initializer](src/runtime/initialize_arguments.c) supplies new compiler-generated setup and publication spans. Its [618 comparisons](tools/check_initialize_arguments.py) cover parsing, allocation failure and preserved registers.

The [double-precision rounding model](src/runtime/round_double_model.c) adds 13 compiler-generated bytes. Its 20,216 comparisons check the stored significand and rounding mask.

The [extended-number clearing helper](src/runtime/clear_extended_number.c) adds 19 compiler-generated bytes. Its 1,000 comparisons check the zero stores and adjacent memory.

The [extended indefinite-value helper](src/runtime/set_extended_indefinite.c) adds 23 compiler-generated bytes. Its 1,000 comparisons check the result and adjacent memory.

The [extended-field readers](src/runtime/extended_fields.c) add 9 compiler-generated bytes in the square-root entry. Their 13,000 comparisons check the register results.

The [additional field readers](src/runtime/extended_fields.c) supply 127 more compiler-generated bytes across floating-point runtime paths.

<!-- code-attribution:start -->
| CODE attribution (bundled Watcom 10.5) | Bytes | Percent |
| --- | ---: | ---: |
| Compiler-generated instructions | 336,246 | 81.094% |
| Compiler tables and alignment | 2,607 | 0.629% |
| Inline assembly in C objects | 18,752 | 4.522% |
| Standalone assembly, tables and alignment | 53,395 | 12.877% |
| Unattributed code | 3,639 | 0.878% |
| **Known assembly including inline assembly** | 72,147 | 17.400% |

Unresolved marker measurements may include assembly. The known assembly total
excludes those bytes. The audit is recorded in `tools/data/watcom-attribution-audit.json`.
<!-- code-attribution:end -->

The bundled build uses the recovered Watcom 10.5 compiler. Its hash and version banner are verified. The original game compiler version remains unconfirmed. The optional Watcom 10.0a build requires a separate local installation. See [compiler recovery](docs/WATCOM-105-RECOVERY.md).

The [heap growth checks](src/runtime/heap_growth_checks.c) use the original shared frame to reproduce 133 bytes, including the short failure branches. The remaining 15 inline bytes handle the stack and data selector.

The [video setup slices](src/engine/initialize_video_scanline.c) supply 205 exact compiler-generated bytes and twenty-two verified LE references, covering scanline initialization, page count setup and clamping, picking center initialization, video mode number storage, and view and brightness setup.

Text scroll cell scaling, bounds and row dispatch supply 385 exact bytes, including 54 inline bytes for signed division and word loads.

The [text-row mover C draft](src/runtime/move_text_rows.c) passes 36 segmented-memory comparisons. BIOS access and the loop guard add 17 compiler-generated bytes. Other matching spans retain their existing C owners. The [alternate frame draft](src/runtime/move_text_rows_frame.c) passes the same 36 cases and supplies the 12-byte entry frame.

General [graphics line clipping](src/runtime/graphics_clip_helpers.c) now credits 294 compiler-generated bytes of 349. Its 1,206 bounded comparisons execute the original clipping helpers.

The [patterned line clipping wrapper](src/runtime/graphics_clip_wrapper.c) contributes 120 compiler-generated bytes. Its 696 bounded comparisons cover clipping, phase rotation and callback changes.

The [graphics span draft](src/runtime/graphics_span.c) passes 240 bounded device-callback cases and contributes 112 exact bytes, including six inline bytes for the screen pointer.

The [CGA two-bit address draft](src/runtime/graphics_cga_two_bit.c) passes 264 bounded cases and contributes 74 exact bytes, including seven inline rotation bytes.

The [near-heap allocation draft](src/runtime/near_malloc.c) passes 150 bounded runtime comparisons and supplies five exact register-save bytes. Its remaining body still uses the existing verified placements.

Translated newline, cursor wrapping and single-character drawing add 182 compiler-generated bytes. BIOS cursor setup adds another 27, and the double-width text bound adds 17. Heap growth reuses 17 compiler bytes and seven inline bytes.

The heap free-list insertion decision now matches 38 bytes, including 24 bytes of inline register guards.

The DOS append seek now reuses 22 bytes from the stream-write C object, including eight inline interrupt and carry conversion bytes.

Three DOS write flush slices reuse another 28 bytes, including 18 inline interrupt and carry conversion bytes.

The DOS open path reuses a 12-byte default mode check with its data relocation verified.

The DOS read mode error now uses 15 compiler-generated bytes from the existing descriptor error path, including its verified call.

The allocator now reuses 59 compiler-generated bytes for the minimum size, region selection and largest free block update, with all data references verified.

The allocator now also matches the 27-byte region allocation call sequence, including two inline selector bytes and three verified relocations.

The allocator result path adds ten compiler-generated bytes for clearing the heap flag and returning the result.

The allocator request alignment and retry-state setup add seven compiler-generated bytes.

The allocator request guard adds eleven compiler-generated bytes, including the zero and overflow checks.

New heap region initialization reuses 17 bytes, including six inline stack access bytes and a verified call.

The contiguous heap check contributes eleven compiler-generated bytes.

The DOS text reader adds nineteen compiler-generated bytes for byte classification and copying.

The DOS text EOF rewind adds sixteen compiler-generated bytes, including the verified seek call.

The DOS filename space-skipping loop now matches eight compiler-generated bytes in full.

The DOS open mode mask and sharing combination add seven compiler-generated bytes.

The DOS open service and handle check contribute nineteen bytes, including six inline interrupt conversion bytes.

The DOS existing-handle access checks add fifteen compiler-generated bytes, including the verified terminal query.

The incompatible DOS open path matches 25 bytes, including six inline close service bytes and the verified error call.

DOS truncation and creation add 28 bytes, including twelve inline interrupt conversion bytes.

The DOS read error translation adds ten compiler-generated bytes, including the verified error call.

The DOS creation attribute setup adds 26 compiler-generated bytes with its mask relocation verified.

The DOS close and reopen paths reuse 30 verified bytes, including 18 inline interrupt and carry conversion bytes and 12 compiler bytes.

The DOS handle flag setup adds 18 compiler-generated bytes, including the terminal check.

DOS access mode selection adds 13 compiler-generated bytes across five verified slices.

DOS translation selection adds 14 compiler-generated bytes around the existing default-mode check.

The DOS binary and text reads reuse 20 bytes, including 12 inline interrupt and carry conversion bytes.

The DOS text read error path adds five compiler-generated bytes.

The text row selector adds 46 compiler bytes across three spans, including two verified data references.

Graphics text row selection adds 82 verified bytes, including 28 inline BIOS bytes.

The graphics mode guard adds 13 compiler bytes with its video mode reference.

The text cursor update adds 13 bytes, including six inline BIOS bytes.

The glyph position setup now matches 29 compiler-generated bytes, and centering adds 14 more. The branch and signed extension remain in the original assembly.

Graphics text rows now credit five register-save bytes and ten font selector load bytes. The C source also corrects the BIOS font argument order.

Text-mode row selection now credits 22 additional compiler-generated bytes for default rows, font services and the return and comparison sequence.

The text-row audit also credits 18 compiler bytes for register saves, row checks and returns. The graphics font register transfer adds two bytes.

The [banked graphics mode C draft](src/runtime/set_standard_text_rows.c) passes 164 bounded adapter and mode comparisons. Six matching instruction spans and a six-entry jump table supply 507 compiler bytes. The full compiled body still differs.

The [legacy font C draft](src/runtime/set_standard_text_rows.c) passes eight bounded BIOS, port and memory comparisons. Fifty matching compiler bytes are credited.

The [counted-text C draft](src/runtime/txtout.c) passes 56 bounded behavior comparisons. Nine matching instruction bytes are credited; the compiled body still differs from the target.

The [scroll-window C draft](src/runtime/txtscrl.c) passes 54 bounded comparisons of row-mover arguments and preserved registers. Only the nine matching register-save and restore bytes are credited. The full compiled body still differs from the target.

The text renderer now credits 34 compiler-generated bytes for bitmap font selection and 18 for text height calculation. The font and dimension references resolve to the original LE targets. The signed division setup retains its original CDQ instruction.

The current bundled inventory has 13,912 C placements covering 356,843 bytes (86.061%).
The latest marker retry audit measured 13,579 routines and left 291 routine
bytes across 13 routines unresolved, plus 1,097 non-routine bytes unattributed.
It does not separately classify compiler-generated tables. This recovered
marker attribution without changing the standalone assembly inventory.
Treating all unattributed bytes as assembly gives a conservative remainder of
78,176 bytes (18.854%) for the bundled build. With local Watcom 10.0a modules,
the carried-forward estimate is 78,493 known assembly bytes (18.930%) and a
conservative 79,769 bytes (19.238%), before the new video setup slices. It applies the three verified red/blue
instruction slices in `nextpage_`, both existing `nextpage_` tails, the
line-renderer C slices, three profile-one C slices,
the inventory-panel epilogue, the reused 52-byte BIOS setup slice, the
25-byte far-copy kernel, the 29-byte DPMI allocation slice, the 20-byte IPX
discovery guard, the profile-one short-walk range check, the two mouse-input
delta clamps, the CGA pixel-address prefix and 160 bytes of encounter tables.
The input routine now also credits the two-byte `xor esi,esi` that prepares the zero value stored in `smoothed_mouse_dx`. The exact C-generated instruction comes from the existing Watcom input context; `ESI` remains unchanged by the following delta subtraction.

The bundled build also reuses a 17-byte keyboard-turn clamp slice, three
18-byte graphics-line copy slices, and seven additional IPX slices from the existing
`serialin.obj` C context: 11-byte driver-probe argument setup, a 10-byte
driver result check, a 9-byte socket-open setup, a 17-byte peer-ID decode, a
17-byte interrupt argument setup, a 15-byte socket failure path, and a
58-byte interrupt-result and packet-copy prefix with seven data fixups. Four
bytes across the socket-open and socket-failure slices are inline `int 0x7a`
instructions; the other 133 bytes are compiler-generated. The
optional 10.0a estimate retains its last audited split for these newer slices.
The existing `collect_input_actions_context_` object also supplies an
18-byte forward upper clamp and a 27-byte strafe-left key guard. Their four
data relocations resolve to the pinned addresses; these slices are not yet
credited to the optional 10.0a estimate.
The same object now supplies a 12-byte key-action load and input-action store
with both LE relocations verified against the pinned image. The cursor context
also supplies a 10-byte signed `input_turn` load and delta scale with its LE
fixup verified. The optional 10.0a build already owns the full input routine in
C, so its estimate does not change.
The cursor object also supplies three 9-byte keyboard-choice spans for forward, strafe and turn. Their OMF relocations match the pinned LE targets; the input-selection fixture covers all three spans and the exact full-image build. This removes another 27 bytes of standalone assembly.
The same object also supplies 20 bytes of mouse-delta, button and vertical-motion loads, with all three LE relocations validated.
It also supplies a 15-byte signed forward-input delta sequence with its LE data reference validated.
A further 12 bytes store the clamped strafe input and load the next key byte, with both LE references validated.
The cursor object also contributes a 10-byte delta adjustment and two 9-byte map-coordinate operations, with both map references relocation-checked.
The existing `get_vesa_mode_info_` object also supplies a 32-byte compiler
generated copy and DPMI-call sequence inside the video DOS allocation routine;
its data relocation and both calls match the pinned image. The optional 10.0a
estimate does not credit this slice.
See the [restoration report](docs/C-RESTORATION-PROGRESS.md) for the
measurement details and unresolved ranges.

## Precompiled inputs

**No precompiled object or library supplies any of the 414,639 bytes in
the protected-mode CODE segment.** The exact build compiles C and assembles
NASM for this region. It uses no objects extracted from the game. The
following [pinned files](tools/inputs.sha256) supply **20,238 bytes
(2.730% of FATE.EXE)** outside CODE. None counts as reconstructed source.

| Input in `tools/inputs/` | What goes into FATE.EXE | Bytes | Share of file |
| --- | --- | ---: | ---: |
| `demo/dos-stub.bin` | DOS/4G launcher from `EDITART.EXE`, before the LE header | 10,832 | 1.461% |
| `watcom/lib386/dos/GRAPH.LIB` | Watcom 10.5 [font data](tools/data/matching-graphics-font-dependency.json) from `std` (2,598), `font8x8` (3,224) and `hercfont` (3,584) | 9,406 | 1.269% |

The launcher contains real-mode code. `DOS4GW.EXE` runs separately.
The [build tools](docs/EXACT-BUILD.md) and external runner contribute zero
file bytes. The rest of the file also includes generated headers, relocation
tables, padding and game data. File share and source coverage use different
denominators.

### Historical objects tested separately

The [WLINK experiments](docs/BINARY-DEPENDENCIES.md#direct-use-of-build-objects)
link four unmodified Build objects directly. Their matching ranges total
**132,731 bytes (32.011% of CODE)**. The exact build still rebuilds
these ranges from source.

| Build object | Matching CODE bytes | Share of CODE |
| --- | ---: | ---: |
| `ENGINE.OBJ` | 116,475 | 28.091% |
| `MULTI.OBJ` | 8,928 | 2.153% |
| `A.OBJ` | 5,055 | 1.219% |
| `CACHE1D.OBJ` | 2,273 | 0.548% |

The [library survey](docs/BINARY-DEPENDENCIES.md#reproducing-the-library-survey)
also found 37,565 matching CODE bytes in Watcom 10.0a `CLIB3R.LIB`,
`GRAPH.LIB` and `MATH387R.LIB`, plus 19,294 in HMI `SOSW1CR.LIB`.
Including the four objects, these alternatives cover 189,590 unique CODE
bytes (45.724%). They overlap the source totals above and earn no extra
credit.

## Historical build

The exact build currently uses a custom packer and relocation inventory.
[Independent WLINK reproduction](docs/HISTORICAL-LINKING.md) is experimental.
A Watcom 10.0a control links restored C and symbolic Build assembly with
unmodified libraries. It reproduces the DOS prefix and the relocation order
for one engine function. The [sprite blast test](docs/BINARY-DEPENDENCIES.md#sprite-blast-and-x87-control)
links four Build objects alongside restored game code. Twenty-three complete
game objects match 29,142 CODE bytes and five more match 5,620 DATA bytes.
These bytes are already included in the restoration totals. The full
historical link remains open.

The [dependency policy](docs/BINARY-DEPENDENCIES.md) permits verified
historical libraries as permanent inputs. Extracted game objects are
temporary. The [actor patrol control](docs/BINARY-DEPENDENCIES.md#actor-patrol-and-movement-control)
matches ten complete game objects (13,594 CODE bytes) and 2,431 actor
DATA bytes alongside the four external Build objects. The
[frame and table control](docs/BINARY-DEPENDENCIES.md#frame-and-table-control)
links 18 game CODE objects and one DATA object. Thirteen complete CODE
segments (6,887 bytes) and all 1,076 table bytes match the original.
[Component accounting](docs/BINARY-DEPENDENCIES.md#component-inventory)
tracks every file byte and separates candidate matches from actual inputs.

## Documentation

- [Exact build and verification](docs/EXACT-BUILD.md)
- [Unresolved compiler attempts](docs/C-RESTORATION-ATTEMPTS.md)
- [Matching assembly to C and validating the result](docs/RESTORATION-WORKFLOW.md#choosing-a-matching-c-implementation)
- [Executable layout and dependency evidence](docs/RECONSTRUCTION.md)
- [START.MAP movement and object behavior](docs/GAMEPLAY.md)
- [START dispatcher and hook](docs/START-HOOK.md)
- [wcdatool and wdump verification](docs/WCDATOOL-FULL.md)
- [Watcom 10.5 compiler recovery](docs/WATCOM-105-RECOVERY.md)

## Licenses and assets

License references include [BUILDLIC.TXT](BUILDLIC.TXT) and
[GPL-2.0.TXT](GPL-2.0.TXT). For the bundled tools, see the
[NASM license](tools/inputs/nasm/LICENSE),
[DOSBox license](tools/inputs/dosbox/COPYING.txt),
[SDL 1.2 license](https://github.com/libsdl-org/SDL-1.2/blob/release-1.2.13/COPYING),
[SDL_net 1.2 license](https://github.com/libsdl-org/SDL_net/blob/release-1.2.7/COPYING),
[Capstone 5.0.9 license](https://github.com/capstone-engine/capstone/blob/5.0.9/LICENSE.TXT),
and [Unicorn 2.1.4 license notices](https://github.com/unicorn-engine/unicorn/tree/2.1.4#license).

Running the game requires the original demo assets.
