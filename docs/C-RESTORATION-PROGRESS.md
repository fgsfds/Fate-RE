# Current C restoration status

The [heap field helpers](../src/runtime/heap_region_fields.c) also supply the allocation-count load in the free-list scan.

The [read argument](../src/runtime/read_chunk_arguments.c) and [result](../src/runtime/read_chunk_result.c) helpers also supply five bytes in the binary path.

[DOS read arguments](../src/runtime/read_chunk_arguments.c) and [result slots](../src/runtime/read_chunk_result.c) supply 19 standalone bytes.

[DOS read chunk preparation](../src/runtime/read_chunk_prepare.c) supplies 17 standalone bytes for cursor setup and the destination limit.

[DOS read chunk frame updates](../src/runtime/read_chunk_slots.c) supply 18 standalone bytes. The EBP increment remains in assembly because Watcom rejects modifying its frame register in the pragma.

Existing [write argument](../src/runtime/write_chunk_prepare.c) and [chunk reset](../src/runtime/write_chunk_reset.c) helpers also supply nine bytes of repeated frame loads.

[Text-write frame slots](../src/runtime/write_buffer_slots.c) supply 12 standalone bytes across the buffer initialization.

[Carriage-return buffer loading](../src/runtime/write_carriage_return.c) supplies three more standalone bytes. The store and increment already have C owners.

[Text-write copy cursors](../src/runtime/write_copy_prepare.c) supply 12 standalone assembly bytes.

[Text-write tail arguments](../src/runtime/write_tail_prepare.c) supply eight additional standalone assembly bytes.

[Text-write argument preparation](../src/runtime/write_chunk_prepare.c) supplies 14 standalone assembly bytes across both flush paths.

[Text-write source cursor](../src/runtime/write_cursor_updates.c) now uses a C frame-relative store for three additional bytes. The count store remains inline.

[Text-write chunk resets](../src/runtime/write_chunk_reset.c) supply 16 assembly bytes across two flush paths.

[Video adapter result codes](../src/runtime/graphics_adapter_results.c) supply 20 assembly bytes across four detection paths.

[Video ROM scan updates](../src/runtime/graphics_rom_scan_step.c) supply 34 assembly bytes across two search paths.

[Presentation plane masks and capture byte widening](../src/engine/presentation_plane_mask.c) supply 26 assembly bytes.

[Text scroll count](../src/runtime/graphics_text_scroll_count.c) supplies 15 assembly bytes, including both window bounds.

[Packed-pixel alignment](../src/runtime/graphics_pixel_alignment.c) supplies four assembly bytes.

[Presentation row limits](../src/engine/presentation_row_limit.c) supply nine assembly bytes across three paths.

[Presentation timer ticks](../src/engine/presentation_timer_tick.c) supply 20 assembly bytes across five row paths.

[Presentation byte widening](../src/engine/presentation_byte_value.c) supplies 30 assembly bytes across five paths.

[Presentation queue flag loads and masks](../src/engine/presentation_queue_flag.c) now supply 45 standalone assembly bytes across five paths.

[Presentation queue offsets](../src/engine/presentation_queue_offset.c) now supply 37 standalone assembly bytes across four paths.

[Presentation copy counts](../src/engine/presentation_copy_parts.c) now supply 48 standalone assembly bytes across eight paths.

[Presentation row copies](../src/engine/presentation_row_offsets.c) now supply 94 standalone assembly bytes through indexed loads and pointer arithmetic.

[Interleaved planar loads and stores](../src/engine/nextpage_planar_pairs.c) now use verified C instructions. Another 116 standalone assembly bytes transferred.

[Planar pixel packing](../src/engine/nextpage_planar_pack.c) and [register updates](../src/engine/nextpage_planar_step.c) now supply 132 standalone assembly bytes across four presentation paths.

[Planar page width calculation](../src/engine/nextpage_planar_pair_count.c) now supplies four width loads and shifts. Forty-four standalone assembly bytes transferred.

[Planar capture reads](../src/engine/capture_read_pixel.c) now share a C-generated pixel call at two sites. Eighteen standalone assembly bytes transferred.

[Full capture buffer writes](../src/engine/capture_write_full_buffer.c) now use one C call sequence at five sites. Ninety-five standalone assembly bytes transferred.

[Capture flush completion](../src/engine/capture_flush_complete.c) now supplies the cursor reset and write-result comparison in five paths. Thirty-five standalone assembly bytes transferred.

[VGA palette iteration](../src/engine/capture_vga_palette_next.c) now uses a C-generated index increment and comparison. Seven standalone assembly bytes transferred.

[VGA capture palette setup and reads](../src/engine/capture_vga_palette_byte.c) now use C for loop state and byte expansion. Twenty-four compiler bytes and two hardware input/output bytes moved from standalone assembly.

[Graphics cursor steps](../src/runtime/graphics_byte_steps.c) now supply six additional 320-byte cursor adjustments in the column renderers. Thirty-six assembly bytes transferred.

[Legacy capture scaling](../src/engine/capture_scale_coordinate.c) now uses the compiler-generated multiplication prefix. Three standalone assembly bytes transferred.

[Display dimensions](../src/engine/capture_display_dimensions.c) now load the width and height in C. Eleven standalone assembly bytes transferred, with both address fixups checked.

[Legacy screen capture geometry](../src/engine/capture_legacy_geometry.c) now supplies the coordinate move and width constant from C. Seven standalone assembly bytes transferred.

[Graphics DOS buffer release](../src/runtime/graphics_dos_buffer.c) now passes the selector through compiler-generated register moves. Two inline bytes moved to C, confirmed by marker comparison.

[Graphics DOS buffer allocation](../src/runtime/graphics_dos_buffer.c) now passes the paragraph count through compiler-generated register moves. Four inline bytes moved to C, as confirmed by marker comparison.

[Stream formatting](../src/runtime/format_stream.c) now loads the buffer pointer in C, and [heap release](../src/runtime/near_heap_release.c) calculates the backing address in C. Six inline bytes moved to compiler-generated C. The ordinary objects and marker comparisons confirm both transfers.

The [planar capture](../src/runtime/graphics_capture_plane.c) now uses C for source reads, pointer increments and count adjustment. Nine inline bytes moved to compiler-generated C. The [patterned tail](../src/runtime/graphics_pattern_tail.c) adds two more native bytes. Marker comparisons confirm both transfers.

The [text font setup](../src/runtime/set_standard_text_rows.c) now supplies two matching register constants in graphics mode setup and adapter probing. Ten bytes moved from standalone assembly to C.

The [span drawing code](../src/runtime/graphics_span.c) now supplies three signed local loads in the adapter probe and character renderer. Twelve bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies the frame setup and destination move in the text scroll path. Six bytes moved from standalone assembly to C.

The [scroll implementation](../src/runtime/txtscrl.c) now supplies the count tests in the text and graphics paths. Six bytes moved from standalone assembly to C.

The [row mover](../src/runtime/graphics_move_rows.c) now supplies the destination device and width loads. Six bytes moved from standalone assembly to C.

The [row mover](../src/runtime/graphics_move_rows.c) now supplies the device load and saved width around the capture callback. Nine bytes moved from standalone assembly to C.

The [clipped line wrapper](../src/runtime/graphics_clip_wrapper.c) now supplies the four coordinate addresses passed to the clipping routine. Twelve bytes moved from standalone assembly to C.

The [span drawing code](../src/runtime/graphics_span.c) now supplies the signed width load in the solid-span path. Four bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies three device step callback loads. Nine bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies the signed argument load before the line kernel call. Four bytes moved from standalone assembly to C.

The [stream writer](../src/runtime/dos_stream_write.c), [memory mover](../src/runtime/move_memory.c) and [format converter](../src/runtime/format_value.c) now supply a DOS write-service load, a word-count shift and a saved stack argument. Eight bytes moved from standalone assembly to C.

The [text-mode helpers](../src/runtime/set_standard_text_rows.c) now supply two register-save sequences and a far-word load. Twelve bytes moved from standalone assembly to C.

The [text-row selection](../src/runtime/set_standard_text_rows.c) now supplies 22 additional comparisons and font parameter loads from compiled C. This moves 104 bytes out of standalone assembly.

The [text-font setup](../src/runtime/set_standard_text_rows.c) now supplies the cursor shape mask from compiled C. Six bytes moved from standalone assembly to C.

The graphics line buffer and text-row selection now reuse compiled byte loads, a signed argument load and a register comparison. The clipping path also shares the second outcode load. Thirty bytes moved from standalone assembly to C.

The [glyph renderer](../src/runtime/draw_text_character.c) now supplies the font-height comparison and a repeated horizontal-position load from compiled C. Eight bytes moved from standalone assembly to C.

The [text scrolling path](../src/runtime/txtscrl.c) now shares the compiled direction comparison with the graphics path. Four bytes moved from standalone assembly to C.

The [text carriage-return helper](../src/runtime/txtout.c) supplies the initial output-enabled register load. Five bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The graphics routines now reuse nine verified C-generated stack loads and epilogues. Thirty-six bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [line opcode emitter](../src/runtime/graphics_line_emit.c) now supplies the subtraction and addition prefixes. Sixteen bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [line argument setup](../src/runtime/graphics_clip_wrapper.c) supplies two additional push and signed-load sequences. Ten bytes moved from standalone assembly to C. The exact executable and all 505 fixtures pass.

The [line opcode emitter](../src/runtime/graphics_line_emit.c) now supplies three byte stores and pointer increments. Twelve bytes moved from standalone assembly to C. The exact executable and all 505 fixtures pass.

The [graphics row mover](../src/runtime/graphics_move_rows.c) supplies the identical frame allocation instruction in the line renderer. Four additional bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [text-row frame](../src/runtime/move_text_rows_frame.c) now supplies the BIOS page address adjustment and signed load. Seven bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [text-row frame](../src/runtime/move_text_rows_frame.c) now supplies the saved step and count as well as the entry frame. The complete executable remains byte-identical.

The [graphics row mover](../src/runtime/graphics_move_rows.c) now uses the full EAX result of the row measurement call. This restores five additional compiler-generated bytes.

The graphics row mover now uses three additional compiler-generated register loads, replacing ten assembly bytes. The full executable remains byte-identical.

The interleaved capture now selects its initial plane through a C argument. The complete compiled routine remains byte-identical.

The [even-plane capture](../src/runtime/graphics_capture_even.c) uses a C byte assignment for two previously inline bytes. The complete compiled routine remains byte-identical.

The [CGA upward bank steps](../src/runtime/graphics_cga_up.c) now use C word subtraction and addition for 20 previously inline bytes. Both complete compiled routines remain byte-identical.

Existing compiled operations now cover 135 additional bytes across 42 graphics and runtime sites. Split entry addresses and historical CRT ownership were reconciled. The optional CRT selection now supplies 3,604 bytes.

The [graphics register operations](../src/runtime/graphics_register_ops.c) supply 133 compiler-generated bytes across 56 sign extensions, clears and arithmetic operations. All 505 fixtures pass.

The [graphics byte operations](../src/runtime/graphics_byte_operations.c) now supply 92 compiler-generated bytes across 46 mask, counter and byte-complement operations. All 505 fixtures pass.

The [graphics offset helpers](../src/runtime/graphics_span_offsets.c) supply 42 compiler-generated bytes across 14 arithmetic and scaling operations. Rendering source evidence now uses GitÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢s LF line endings.

The [banked cursor steps](../src/runtime/graphics_bank_cursor.c) now use 35 compiler-generated bytes for seven 16-bit offset adjustments. The remaining steps retain their original encodings. All 505 fixtures and the exact executable pass.

The [bank-state accessor](../src/runtime/graphics_bank_shift_state.c) now supplies 80 compiler-generated bytes across 16 banked graphics paths. The SS prefixes remain in assembly. The linked executable and all 505 fixtures pass.

The [graphics action helpers](../src/runtime/graphics_action_state.c) now supply 105 compiler-generated bytes across 15 reads and comparisons. Segment and operand prefixes remain in assembly. The linked executable and all 505 fixtures pass.

Bank-shift reads and comparisons in four selectors now use compiled C helpers.
These placements remove another 26 standalone assembly bytes.

Ten additional graphics bank selectors share the compiled bank-state
comparison and store. Together with the controller selector, these placements
remove 141 standalone assembly bytes.

The graphics controller bank selector now shares the CRTC selector's compiled
bank-state comparison and store. Eleven bytes moved out of standalone assembly.

The graphics line buffer now reuses the compiler-generated row alignment from
[graphics row movement](../src/runtime/graphics_move_rows.c). The adapter probe
also reuses two register clears, removing nine standalone bytes in total.

The video adapter probe now reuses verified C-generated register clearing and
save/restore sequences, removing 16 standalone assembly bytes.

Ten graphics setup paths now reuse verified compiler-generated immediate loads
from the existing BIOS and graphics C functions. This removes 50 standalone
assembly bytes without introducing new inline instructions.

Three packed-pattern paths now reuse the compiler-generated byte count from
[fill pattern retrieval](../src/runtime/graphics_fill_pattern.c), removing
15 standalone assembly bytes.

Seven additional VGA port loads in planar writes and extended mode setup now
use compiler-generated C. The [controller data port](../src/runtime/graphics_controller_port.c)
helper supplies four loads and planar write setup supplies the other three.
This removes 35 standalone assembly bytes.

Six additional graphics paths reuse the compiler-generated VGA controller
port load from [capture setup](../src/runtime/graphics_capture_prepare.c).
This removes 30 standalone assembly bytes.

The left and right planar scans reuse the compiler-generated VGA controller
port load from [capture setup](../src/runtime/graphics_capture_prepare.c).
This removes ten standalone assembly bytes.

The [planar tail](../src/runtime/graphics_planar_tail.c) now owns the final
masked pixel write. Three of its 19 bytes are compiler-generated and 16 remain
inline for register and VGA operations.

The [planar write setup](../src/runtime/graphics_planar_write_prepare.c) now
has a C owner. Seventeen of its 33 bytes are compiler-generated, with the
remaining register transfers and VGA I/O retained inline.

The [VGA palette upload](../src/fate/write_vga_palette.c) is now owned by a
Watcom C function. Of its 27 bytes, 13 are compiler-generated and 14 retain
the port I/O and string loop. The standalone assembly source was removed.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
performs the signed division and denominator doubling in C, removing five
inline bytes with the original instructions preserved.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
compiles the endpoint register transfer and signed position load in C,
removing seven more inline bytes.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
also subtracts the signed endpoint positions in C, removing two inline bytes.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
uses the compiler's signed absolute-value intrinsic and register assignments,
removing nine inline bytes with the original instruction sequence preserved.

The [monochrome adapter probe](../src/runtime/graphics_mono_detection.c) now
masks the Hercules status in C, removing two inline bytes. The original
instruction sequence and executable remain exact.

The [graphics interrupt bridge](../src/runtime/upload_bios_palette.c) now
initializes ECX in C, removing two inline bytes while preserving instruction order.

The text display reset now combines the palette index and attribute in C,
removing two further inline bytes. The generated instructions match exactly.

The [text display reset](../src/runtime/set_video_mode.c) now compiles the
per-iteration BIOS register setup in C, removing 11 inline bytes. The full
executable matches and all 505 fixtures pass.

The [FPU type selection](../src/runtime/fpu_probe_detect.c) matches 13 bytes,
including the conditional callback and its relative reference.

The [FPU probe type test](../src/runtime/fpu_probe_initial.c) supplies the
two-byte register test. The following branch remains in assembly.

The [FPU probe type load](../src/runtime/fpu_probe_initial.c) matches six
additional bytes and the original data reference.

The [FPU probe update](../src/runtime/fpu_probe_update.c) now compiles the
nine-byte update guard together with both stores. The original branch and all
three data references match.

The [FPU probe presence store](../src/runtime/fpu_probe_initial.c) matches six
additional bytes and their data relocation using a high-byte register binding.

The [FPU probe update](../src/runtime/fpu_probe_update.c) supplies the two
status-byte stores in 12 compiler-generated bytes. Both data references match
the original executable.

The [heap resize path](../src/runtime/near_heap_resize.c) now computes the backing address and page rounding in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [heap rounding helper](../src/runtime/heap_request_rounding.c) now masks and clears the size bytes in C, removing 11 inline bytes. The full build and 499 fixtures pass.

The [format converter](../src/runtime/format_value.c) now initializes and advances length scans in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [stream formatter](../src/runtime/format_stream.c) also binds the flush argument in C, removing two inline bytes. The full build and 499 fixtures pass.

The [stream formatter](../src/runtime/format_stream.c) now expresses mode handling and status restoration in C, removing 47 inline bytes. The full build and 499 fixtures pass.

The [hex formatter](../src/runtime/format_numeric.c) and [stream formatter](../src/runtime/format_stream.c) now use C register bindings for four more bytes. The full build and 499 fixtures pass.

The [segmented scans](../src/runtime/bounded_far_strlen.c) and [fixed-point formatter](../src/runtime/format_numeric.c) now bind their entry registers in C, removing 12 inline bytes. The full build and 499 fixtures pass.

The [radix formatter](../src/runtime/format_radix.c) now binds its output and radix in C after frame setup, removing four inline bytes. The full build and 499 fixtures pass.


[The fixed-point formatter](../src/runtime/format_numeric.c) now sets up the radix and integer registers in C, removing nine inline bytes. The stack load remains inline.

[The substring search](../src/runtime/strstr.c) now uses the Watcom strlen intrinsic to measure the needle, removing ten inline bytes. The complete public still matches.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now uses the Watcom strlen intrinsic for its scan. Both public bodies still match.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now initializes the scan value and adjusts the count in C. The scan instruction remains inline.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now initializes its scan count in C, removing three inline bytes. Both formatter publics retain their original code.

[The DOS search status helper](../src/runtime/dos_search_status.c) now clears the result in C. Both carry paths retain the original branch layout.

[The float widening helper](../src/runtime/software_float_widen.c) now clears the infinity result in C, removing two inline bytes. The shared return transfer remains inline.

[The float widening helper](../src/runtime/software_float_widen.c) now doubles the low word in C. The carry-dependent high-word rotation remains inline.

[The float widening helper](../src/runtime/software_float_widen.c) now clears its subnormal counter in C, removing two inline bytes. The complete public still matches.

[The software float truncation helper](../src/runtime/software_float_truncate.c) now uses C subtraction for its two-byte register clear. The marker comparison verifies the complete helper.

[Stream allocation](../src/runtime/allocate_stream.c) now computes the recycled-stream flag in C. The complete 168-byte public and its fixups remain unchanged.

[ASCII case comparison](../src/runtime/compare_ascii_case.c) now uses C byte assignments for eight previously inline instruction bytes. Both public bodies and their fixups remain unchanged.

The [coordinate readers](../src/runtime/graphics_coordinate_reads.c) and existing clipping context supply eight additional compiler-generated bytes.

The [extended-field stores](../src/runtime/extended_field_stores.c) and existing writers supply 41 compiler-generated bytes at 12 sites. Their [768 comparisons](../tools/check_extended_stores.py) verify memory, registers and flags.

The [extended-field readers](../src/runtime/extended_more_fields.c) and existing readers supply 278 additional compiler-generated bytes at 86 sites. Their [5,504 comparisons](../tools/check_more_extended_fields.py) check register and flag preservation.

The [floating-point word operations](../src/runtime/fp_immediate_ops.c) supply 177 compiler-generated bytes at 38 sites. The [register checks](../tools/check_fp_immediate_ops.py) cover arithmetic, masks and shifts.

The [extended bit operations](../src/runtime/extended_bit_ops.c) supply 129 compiler-generated bytes at 30 sites. Their [6,048 checks](../tools/check_extended_bit_ops.py) verify results and register preservation.

The [extended sign operations](../src/runtime/extended_sign.c) supply 24 compiler-generated bytes at six sites.

The [exponent biases](../src/runtime/exponent_constants.c) supply ten compiler-generated bytes in the signed integer conversion.

The [unsigned word operations](../src/runtime/integer_word_ops.c) supply 20 compiler-generated bytes at ten sites. The [8,000 checks](../tools/check_integer_word_ops.py) verify register results.

The [extended-value writer](../src/runtime/extend_single_store.c) supplies nine additional compiler-generated bytes in the binary64 conversion.

The [x87 slot addresses](../src/runtime/fpu_slot_addresses.c) supply 158 compiler-generated bytes at 40 sites. The [5,600 checks](../tools/check_x87_slot_addresses.py) verify address results and preserved registers.

The [x87 slot accessors](../src/runtime/fpu_slot_fields.c) supply 148 compiler-generated bytes across eight handlers. The [14,400 checks](../tools/check_fpu_slot_fields.py) cover all eight slots and register preservation.

The [text-write buffer helpers](../src/runtime/write_buffer_size.c) supply
38 compiler-generated bytes, including selection, alignment, clearing and CRLF translation. The
[replay](../tools/check_write_buffer_size.py) checks 7,035 cases.

The [narrowing register helpers](../src/runtime/narrow_fields.c) supply
17 compiler-generated bytes for exponent rebasing and result packing.
The [replay](../tools/check_narrow_fields.py) checks 5,000 register contracts.

The [float widening routine](../src/runtime/software_float_widen.c) now uses
compiler-generated C for magnitude extraction, infinity setup and three
subnormal operations, the signed shift and the low-word mask. The ordinary
object retains the original 86 bytes. The marker comparison measures 19 inline
bytes, three fewer than the preceding source shape.

The [full marker audit](../tools/data/watcom-attribution-audit.json) supersedes
the earlier carried attribution totals. It leaves 4,408 bytes in unresolved
measurements unattributed. These bytes may include assembly. Compiler tables
and alignment are listed separately.

The [extended-number floor model](../src/runtime/floor_extended.c) supplies
six compiler-generated bytes for the register save, negation and return.
The [replay](../tools/check_floor_extended.py) checks 20,264 boundary and
randomized cases. The remaining instructions retain their assembly ownership.

The [x87 dispatch tables](../src/runtime/fpu_dispatch_tables.c) supply 704
CODE bytes through 176 Watcom function-pointer relocations. The
[binder](../tools/bind_x87_dispatch.py) resolves the named handlers using the
existing placement registry and checks every target against the original LE
relocation inventory.

The [binary64 narrowing draft](../src/runtime/double_to_float.c) supplies
23 compiler-generated bytes for the exponent test, rounding addition and
range comparisons. The remaining instructions retain their assembly placement.
The [replay](../tools/check_double_to_float.py) compares the complete compiled
draft with the original across 5,050 inputs and checks preserved registers.

The [segment-limit update](../src/runtime/update_segment_limit.c) matches
38 bytes, adding 14 compiler-generated bytes to the previous attribution.
The [descriptor replay](../tools/check_segment_limit.py) checks 132 cases.
Seven bytes use the selector-limit operation inline.

The [heap dispatch](../src/runtime/dispatch_heap_growth.c) and
[limit check](../src/runtime/check_heap_growth_limit.c) match 65 bytes, with
three inline bytes for the stack request load. The [shared-frame replay](../tools/check_heap_dispatch.py)
checks 32 extender, hook and limit combinations.

The [heap-list scan](../src/runtime/find_growth_region.c) matches all 33
bytes, including the head load, saved span and loop branches. Six bytes are
inline for the shared frame. The [replay](../tools/check_growth_scan.py) covers
128 list and boundary cases.

The [far-memory move draft](../src/runtime/far_move.c) passes
[504 protected-mode comparisons](../tools/check_far_move.py), including
overlap and distinct selectors. Seven compiler-generated frame bytes match.
The remaining body retains its assembly placement.

The [DOS break adjustment](../src/runtime/adjust_break.c) supplies 129 additional
verified bytes, including 13 inline interrupt bytes. The [modeled
comparisons](../tools/check_adjust_break.py) cover 484 combinations of extender
type, allocation outcome and requested size.

The [string concatenation intrinsic](../src/runtime/string_format_helpers.c)
also supplies eleven verified compiler-generated bytes for register saves,
destination preservation and the return sequence. Segment handling and the
different branch encodings remain in assembly.

The [four-plane capture wrapper](../src/runtime/graphics_capture_four.c) supplies 15 compiler-generated bytes and six inline bytes. The two-byte loop branch remains in assembly.

The [even-plane capture wrapper](../src/runtime/graphics_capture_even.c) supplies 16 compiler-generated bytes and eight inline bytes, with all three calls bound to their original destinations.

The [planar replacement loop](../src/runtime/graphics_bitcopy_loop.c) now supplies five compiler-generated bytes and 15 inline bytes. Six branch bytes remain in assembly.

The planar byte loops for [AND](../src/runtime/graphics_bitand_loop.c), [OR](../src/runtime/graphics_bitor_loop.c) and [XOR](../src/runtime/graphics_bitxor_loop.c) now supply nine compiler-generated bytes and 33 inline bytes. Their six branch bytes remain in assembly.

[DOS shell strings](../src/runtime/system_shell_strings.c) supply 78 verified initialized DATA bytes. CODE attribution is unchanged.

The graphics adapter probe, font entry and legacy mode checks reuse 38 additional verified bytes from existing C objects.

The legacy graphics mode path reuses 12 verified bytes of the VBE BIOS setup, including six inline interrupt bytes.

The [VGA register probe](../src/runtime/graphics_vga_register_probe.c) supplies 129 verified bytes, including 27 inline port I/O bytes. Its [42 modeled comparisons](../tools/check_graphics_vga_register_probe.py) cover register and bank responses.

The [text character renderer](../src/runtime/draw_text_character.c) adds 186 compiler-generated bytes. Its [120 comparisons](../tools/check_draw_text_character.py) cover text memory, glyph sizes, drawing modes and device callbacks.

The [bitmap selectors](../src/runtime/bitmap_select.c) supply 84 compiler-generated bytes. Eight original SS prefixes remain in assembly. The [selector check](../tools/check_bitmap_select.py) verifies writes with distinct DS and SS bases.

The [graphics row mover](../src/runtime/graphics_move_rows.c) supplies 175 verified bytes, including two inline bytes. Its [117 comparisons](../tools/check_graphics_move_rows.py) cover modeled callbacks and stack limits.

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

The [planar capture routine](../src/runtime/graphics_capture_plane.c) supplies six compiler-generated shift bytes and 32 inline bytes. Eight branch and test bytes remain in standalone assembly.

The [interleaved capture path](../src/runtime/graphics_capture_interleaved.c) supplies 18 compiler-generated bytes and 36 inline bytes. Six branch and frame bytes remain in assembly.

The [planar span finish](../src/runtime/graphics_planar_finish.c) supplies eight compiler-generated bytes and 15 inline bytes, including the partial-byte mask.

The [whole-byte planar setup](../src/runtime/graphics_planar_whole.c) supplies six compiler-generated shift bytes and ten inline bytes.

The [CGA row steps](../src/runtime/graphics_cga_up.c) supply six compiler-generated bytes and 52 inline bytes. The original carry branches remain in assembly. The [2,072 modeled comparisons](../tools/check_graphics_cga_up.py) check register and flag behavior.

The [patterned planar tail](../src/runtime/graphics_pattern_tail.c) supplies five compiler-generated bytes and 37 inline bytes. The original branches remain in assembly and the transparency reference is verified.

The [patterned whole-byte loop](../src/runtime/graphics_pattern_whole.c) supplies ten compiler-generated bytes and 37 inline bytes. Its [260 modeled comparisons](../tools/check_graphics_pattern_whole.py) cover VGA writes and register behavior.

The [CRTC bank selector](../src/runtime/graphics_crtc_bank.c) supplies three compiler-generated bytes and 17 inline port I/O bytes. Its [3,072 comparisons](../tools/check_graphics_crtc_bank.py) check bank state and port transactions.

The [dword fill draft](../src/runtime/fill_dwords.c) supplies 50 compiler-generated alignment, store and return bytes. Its [3,104 comparisons](../tools/check_fill_dwords.py) check memory and preserved registers across alignments and counts.

The [byte fill draft](../src/runtime/fill_bytes.c) supplies 19 compiler-generated alignment, call and tail bytes. Its [2,064 comparisons](../tools/check_fill_bytes.py) check memory and preserved registers.

The [CRT argument initializer](../src/runtime/initialize_arguments.c) supplies new compiler-generated setup and publication spans. Its [618 comparisons](../tools/check_initialize_arguments.py) cover parsing, allocation failure and preserved registers.

The [double-precision rounding model](../src/runtime/round_double_model.c) adds 13 compiler-generated bytes. Its 20,216 comparisons check the stored significand and rounding mask.

The [extended-number clearing helper](../src/runtime/clear_extended_number.c) adds 19 compiler-generated bytes. Its 1,000 comparisons check the zero stores and adjacent memory.

The [extended indefinite-value helper](../src/runtime/set_extended_indefinite.c) adds 23 compiler-generated bytes. Its 1,000 comparisons check the result and adjacent memory.

The [extended-field readers](../src/runtime/extended_fields.c) add 9 compiler-generated bytes in the square-root entry. Their 13,000 comparisons check the register results.

The [additional field readers](../src/runtime/extended_fields.c) supply 127 more compiler-generated bytes across floating-point runtime paths.

The [path builder](../src/runtime/spawn_path.c) clears its saved separator
in C, replacing two inline bytes verified with the original compiler flags.

The [heap release](../src/runtime/dos_free.c) generates the high-byte clear
in C, replacing two inline bytes verified by the marker comparison.

The [format conversion](../src/runtime/format_value.c) generates the decrement
in C. The [reviewed transfer](../tools/data/watcom-format-transfer.json) checks
ordinary object identity because marker insertion changes scheduling here.

The heap growth store now compiles from C with two fewer inline bytes.
Corrected diagnostic branch targets also measure additional heap routines.
The attribution table includes those newly measured bytes.

The x87 slot address helpers supply 64 additional compiler-generated bytes at 16 sites. The dispatch table still binds to all 176 original targets.

The [extended comparison model](src/runtime/compare_extended_model.c) supplies five native bytes for the unordered result. Its [15,184 comparisons](tools/check_compare_extended.py) cover boundary values and seeded random inputs.

The [extended comparison field helpers](src/runtime/extended_compare_fields.c) supply 27 native bytes for sign reads, magnitude aggregation and field comparisons. Their [10,000 checks](tools/check_extended_compare_fields.py) verify register results and preservation.

The [binary64 packer](src/runtime/pack_double_model.c) also supplies the explicit high significand bit at six extended-runtime sites, adding 30 native bytes.

The [binary64 expansion model](../src/runtime/extend_double_model.c) passes 3,760 comparisons, including signed zero and NaN notification. Its exponent-limit comparison reuses five verified native compiler bytes.

The DOS open path now reuses 11 native compiler bytes for the register-save frame and variadic mode cursor.

The DOS open and read return paths now reuse 11 native compiler bytes for register restoration.

The [signed integer expansion model](../src/runtime/extend_integer_model.c) passes 20,100 comparisons. Its native save and return sequences replace seven standalone bytes.

The [binary32 expansion model](../src/runtime/extend_single_model.c) passes 22,560 comparisons, including return registers and preserved frame. Five native save and restore bytes replace standalone assembly.

The [floor sign-byte reader](../src/runtime/floor_exponent_ops.c) supplies three native compiler bytes in the signed conversion. The integer packing entries also use four compiler-generated bytes for their width limits and three for sign extraction. The complete executable remains byte-identical.

The [flat allocator model](../src/runtime/heap_allocator_model.c) passes 8,268 differential comparisons. Its native request addition and alignment supply five previously unattributed bytes.

The [heap field accessors](../src/runtime/heap_region_fields.c) establish native compiler provenance for 53 previously unattributed bytes in the allocation search and split paths.

<!-- code-attribution:start -->
| CODE attribution (bundled Watcom 10.5) | Bytes | Percent |
| --- | ---: | ---: |
| Compiler-generated instructions | 338,939 | 81.743% |
| Compiler tables and alignment | 2,607 | 0.629% |
| Inline assembly in C objects | 18,694 | 4.509% |
| Standalone assembly, tables and alignment | 50,819 | 12.256% |
| Unattributed code | 3,580 | 0.863% |
| **Known assembly including inline assembly** | 69,513 | 16.765% |

Unresolved marker measurements may include assembly. The known assembly total
excludes those bytes. The audit is recorded in `tools/data/watcom-attribution-audit.json`.
<!-- code-attribution:end -->

The bundled build uses the recovered Watcom 10.5 compiler. Its hash and version banner are verified. The original game compiler version remains unconfirmed. The optional Watcom 10.0a build requires a separate local installation. See [compiler recovery](WATCOM-105-RECOVERY.md).

General [graphics line clipping](../src/runtime/graphics_clip_helpers.c) now credits 294 compiler-generated bytes of 349. Its 1,206 bounded comparisons execute the original clipping helpers.

The [patterned line clipping wrapper](../src/runtime/graphics_clip_wrapper.c) contributes 120 compiler-generated bytes. Its 696 bounded comparisons cover clipping, phase rotation and callback changes.

The [graphics span draft](../src/runtime/graphics_span.c) passes 240 bounded device-callback cases and contributes 112 exact bytes, including six inline bytes for the screen pointer.

The [CGA two-bit address draft](../src/runtime/graphics_cga_two_bit.c) passes 264 bounded cases and contributes 74 exact bytes, including seven inline rotation bytes.

The [near-heap allocation draft](../src/runtime/near_malloc.c) passes 150 bounded comparisons with mocked runtime calls. It supplies five register-save bytes and 12 additional compiler-generated bytes for the loop guard, call setup and result tests. Other allocator spans retain their existing verified placements.

The alternate [text-row mover frame](../src/runtime/move_text_rows_frame.c) passes 36 segmented-memory cases and contributes the exact 12-byte entry frame. The complete linked executable remains byte-identical.

The heap free-list insertion decision matches 38 bytes, including 24 inline bytes. The full executable and relocation inventory remain exact.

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

The bundled audit accounts for the full 414,639-byte CODE segment. The latest bundled marker retry audit measured 13,579 routines; 291 routine bytes across 13 routines remain unresolved, and 1,097 non-routine bytes remain unattributed. It recovered the formerly unresolved `setview_` marker attribution; the audit does not separately classify compiler-generated tables. The CGA, planar, banked and Hercules device tables now use 1,360 C DATA bytes with 324 verified callback relocations.

The adapter classes, palette, fill patterns and coordinate defaults now use 209 verified C DATA bytes.

The packed blit wrappers replace 38 standalone bytes with 22 compiler bytes and 16 inline bytes, including three verified call destinations. The two packed-pixel readers replace 30 standalone bytes with 20 compiler bytes and ten inline bytes. Their three spans preserve the original register and flag behavior. Three planar controller port setups add 18 compiler-generated bytes. The preceding runtime reuse adds 44 bytes of DOS memory and graphics setup, including 19 inline bytes. The current bundled C inventory has 13,949 placements covering 357,152 bytes (86.136%). Three additional `nextpage_` slices now come from a Watcom C object: `shl eax,4` (3 bytes), the framebuffer store (6 bytes), and the loop increment (3 bytes). Each span matches the pinned executable with no relocations. The optional 10.0a figures carry forward their last audited split and subtract these slices, both existing `nextpage_` tails, the two line-renderer slices, three profile-one slices, the inventory-panel epilogue, the reused BIOS setup slice, the far-copy kernel, the DPMI allocation slice, the profile-one short-walk range check, the two mouse-input delta clamps, the CGA pixel-address prefix and the encounter tables from assembly. The 58-byte relocated IPX slice, the 32-byte video DOS slice and the 190-byte input-selection spans are not credited to the optional split. Four bytes across the socket-open and socket-failure slices are inline `int 0x7a` instructions; the other 133 IPX bytes are compiler-generated. Known assembly including inline assembly is 76,788 bytes (18.519%). Counting all unattributed bytes as assembly gives a conservative bundled remainder of 78,176 bytes (18.854%) and the carried-forward optional estimate of 79,769 bytes (19.238%), before the new video setup slices.

The [video setup slices](../src/engine/initialize_video_scanline.c) supply 205 compiler-generated bytes in `initialize_video_mode_`: the scanline loop, zero offset, pitch and height loads, and page count setup, update and clamping, picking center initialization, video mode number storage, and view and brightness setup. The slices preserve the signed row bound, wrapping offset arithmetic and all twenty-two LE references. The complete executable remains exact.

The `drawmasks_` object now supplies 14 additional compiler-generated setup bytes from its existing C unit: the 5-byte copy count and the 9-byte source setup. Both spans match the target bytes with no relocations. The neighboring 15-byte copy helpers remain inline assembly and retain their original assembly ownership.

The held-sprite C object now supplies an additional 11-byte entry guard at `0x111e2`. It contains a direct conditional branch and the `0x200` input value, with no relocations. The branch rejoins exactly at the end of the already-matched spawn-motion C span; the branch and join targets are pinned in the context verifier.

The existing path-motion C object also supplies the eight-byte `sector_lotag` load at `0x19beb`. Its OMF data fixup resolves to the original LE target, so the assembly owner no longer claims those instruction bytes.

The existing profile-one movement C object supplies three more exact compiler spans: the 12-byte guarded attack-frame check, a six-byte `ticks_per_step` load and a 10-byte `target_distance` comparison. Their data fixups resolve to the same LE targets, and the adjacent short/near branches retain their original bytes.

The other-font configuration now reuses a 52-byte slice from the already reconstructed `configure_ega_text_font_` Watcom object. It contains 30 compiler-generated bytes and 22 inline-assembly bytes for the same input preservation and BIOS service sequences. It has no fixups and matches the target at `0x712bc`. The assembly verifier splits the original routine into its 9-byte prologue and 151-byte suffix so C and assembly coverage do not overlap.

The text-row mover now reuses 25 compiler-generated bytes from the existing `_fmemcpy_` implementation in [`far_memory_copy.c`](../src/runtime/far_memory_copy.c). The exact interior slice at `0x6f980` copies through DS:ESI to ES:EDI, restores ES and EDI, and has no relocations. Its verified assembly owner is split into a 185-byte prefix and 16-byte suffix. The staged exact build passes with gameplay smoke skipped.

The encounter spawn coordinates and repeat counts now use the 128-byte `SpawnPosition` and 32-byte `SpawnRepeats` C initializers already present in [`encounter_spawn.c`](../src/fate/encounter_spawn.c). Both object CODE slices match the linked table bytes and contain no relocations. The inventory builder now supports hash-pinned nonroutine CODE slices by object segment and offset; the full image remains exact.

The DPMI allocation path in `sbrk_` now reuses 29 bytes from `allocate_dpmi_heap_` in [`near_heap_allocate.c`](../src/runtime/near_heap_allocate.c). The slice contains 18 compiler-generated bytes and 11 inline-assembly bytes. Its short branch exits at the next retained instruction; all LE fixups remain in the 69-byte prefix or the 93-byte suffix. The C and assembly inventories are disjoint.

The IPX missing-driver guard reuses 20 compiler-generated bytes from the existing `ipx_compilation_context_` in [`ipxctx.c`](../src/network/ipxctx.c). It contains the register prologue, driver-vector test and failure value. The C span ends at the next instruction boundary before the existing near jump; the conditional branch remains byte-identical and both inventories remain disjoint.

The same object now supplies a further 58-byte interrupt-result and packet-copy prefix in `initialize_ipx`. Its two external calls and seven data relocations resolve to the exact original addresses. A 13-byte register-order setup remains in assembly before the existing peer-ID C slice.

The existing [`get_vesa_mode_info_`](../src/fate/allocate_video_dos_memory.c) object now supplies 32 compiler-generated bytes of the video DOS copy and DPMI-call sequence. Its `_video_dos_segment` data relocation and both external calls resolve to the pinned addresses. The assembly owner remains split around this range, with the second data relocation preserved in the suffix.

The profile-one short-walk-cycle range check reuses 20 compiler-generated bytes from the existing `profile_one_mode_one_` object. Its two signed range branches are instruction-aligned, have no fixups and keep their original destinations. The C and assembly inventories remain disjoint.

The input-forward lower clamp reuses 18 compiler-generated bytes from the existing `collect_input_actions_context_` object. The matching span includes its local lower-bound branch and ends after the upper-bound compare; the next branch and all LE references stay in the retained assembly spans. A second 13-byte lower-clamp slice for mouse-turn input comes from the same verified object. Its signed branch reaches the matching compare, and the retained upper-bound branch and LE references remain in assembly.

The input-selection routine reuses three compiler-generated spans from `collect_input_actions_context_`: an 18-byte forward upper clamp, a 27-byte strafe-left key guard and a 12-byte key-action load/input-action store. The cursor context supplies a fourth span, a 10-byte signed `input_turn` load and delta scale. These ranges are instruction-aligned and byte-exact; all ten DATA relocations resolve to the pinned addresses. The retained assembly is split around them. The optional Watcom 10.0a estimate does not credit these slices because its build already compiles the full input routine from C.

The cursor context now supplies three more 9-byte keyboard-choice spans: the forward test and load, the strafe load and bound compare, and the turn load and bound compare. Each span matches compiler output and the pinned target bytes, with its LE data relocation verified. The C and assembly inventories split around these spans, reducing standalone assembly by 27 bytes; the optional 10.0a estimate is unchanged.

A further 20-byte cursor-context span loads the mouse delta, button word and vertical motion. All three instruction boundaries and LE data relocations match the pinned image. The input fixture installs and verifies it, moving another 20 bytes from standalone assembly; the optional 10.0a estimate remains unchanged.

The same cursor context supplies a 15-byte signed forward-input delta sequence, including its LE reference. The range is bounded by complete instructions in the object and target, and its C owner is checked by the input fixture.

A 12-byte strafe-commit slice from the cursor context stores the clamped value and loads the adjacent key byte. Both LE relocations match and the assembly span ends at the C boundary. The input fixture validates its placement.

Three further cursor-context spans recover a 10-byte delta adjustment and two 9-byte signed map-coordinate operations. The pair of map references is verified against the executable relocations; the 10-byte range needs no fixups. All three ranges use complete object and target instructions and pass the input placement fixture.


The keyboard-turn output clamp reuses 17 compiler-generated bytes from the existing `collect_input_mouse_` object. This instruction-aligned span covers the signed lower-bound branch through the upper-bound compare; the upper-bound branch and surrounding LE references stay in assembly.

The IPX peer-ID decode reuses 17 compiler-generated bytes from `ipx_compilation_context_` in [`ipxctx.c`](../src/network/ipxctx.c), compiled into the existing `serialin.obj`. It handles the high-byte XOR and combine with the lower address bytes; neighboring retained branches and all LE references remain in assembly. The optional Watcom 10.0a split has not been re-audited for this slice.

The IPX interrupt call setup reuses another 17 compiler-generated bytes from the same `serialin.obj` context. This instruction-aligned span loads the register and stack arguments for `simulate_network_interrupt`; the call and remaining argument setup stay in assembly. The optional Watcom 10.0a split has not been re-audited for this slice.

The IPX socket failure check reuses 15 bytes from the same object. It contains the `int 0x7a` result test, the conditional branch into the successful path and the `-2` return value setup. The branch displacement is exact, the slice has no OMF fixups and the final jump to the common return remains in assembly.

The driver probe reuses two further spans from the same object: 11 bytes of `int 0x2f` argument setup and a 10-byte result mask/compare. A 9-byte `int 0x7a` socket-open setup is also compiler-generated. All are instruction-aligned, fixup-free and byte-exact; interrupt calls and surrounding branches remain in assembly.

The bundled build also reuses 17 compiler-generated bytes for the keyboard-turn clamp from `collect_input_mouse_` and three 18-byte copy slices from the `_fmemcpy_` compiler intrinsic in [`far_memory_copy.c`](../src/runtime/far_memory_copy.c). Each copy span includes the segment-register loads, dword copy and byte tail, with no relocations. The local 10.0a split has not been audited for these newer slices, so the optional estimate keeps its previous values.

The CGA two-bit address routine reuses its first 22 compiler-generated bytes from the existing `address_cga_mono_pixel_` Watcom object. The prefix ends at an instruction boundary with no fixups; all six LE sites remain in the 87-byte assembly suffix.

The input routine now also credits the two-byte `xor esi,esi` that prepares the zero value stored in `smoothed_mouse_dx`. The exact C-generated instruction comes from the existing Watcom input context; `ESI` remains unchanged by the following delta subtraction.

The planar line renderer now supplies 74 bytes of `dispatch_device_line` from C, up from 62. The five-byte positive-X branch/load and seven-byte `movsx` load of `screen_pixel_shift` compile exactly at their linked addresses; the latter retains its LE relocation. The remaining assembly is split around these C spans, preserving exact bytes and relocations in both compiler builds and the full executable.

The profile-one movement routine now supplies C for the 17-byte close-attack range checks and branches, the seven-byte sprite-tile store and a 13-byte sidestep transform. The comparison and transform slices have no relocations; their relative branches keep the original destinations. The store's `_sprite` relocation resolves to the original address. The following two-byte `xor eax,eax` remains assembly.

The inventory-panel return now uses a ten-byte C-generated epilogue from the existing sector-activation object. Both routines save the same six registers and reserve 0x38 stack bytes; the epilogue contains no relocations.

The held-sprite routine now supplies one additional 30-byte C slice for the Z-range argument loads and call. It is compiled as an isolated helper so the previously accepted `heldspr.obj` sections and source remain unchanged. The target slice's four sprite relocations and relative call match exactly.

The `nextpage_` routine now supplies a 54-byte clock-aging slice and a 25-byte frame-state slice from C. All ten LE targets match; the clock slice also retains its two exact relative calls. Its remaining assembly spans total 1,576 bytes.

The [component inventory](BINARY-DEPENDENCIES.md#component-inventory) groups the assembly instructions by next step. Alternative vendor and engine inputs earn no credit here.

| Assembly work | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Review Fate code for C restoration | 9,896 | 6,820 |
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

The existing `update_mouse_held_sprite_` C object now supplies three additional compiler spans: a seven-byte `held_sprite_type` load, a seven-byte `holding_sprite` load and a seven-byte `holding_sprite` store. Their three OMF data fixups resolve to the pinned LE targets. The spans match the target instruction bytes, preserve the complete owner and callback checks, and bring this owner to 455 raw-matching C bytes across 40 data relocation sites. This moves 21 bytes from standalone assembly into compiler-generated instructions; the optional Watcom 10.0a split does not yet credit them.

The profile-one movement object now supplies four more compiler spans: a six-byte near conditional branch at `0x15ac8`, a four-byte stack store at `0x155a4`, a four-byte compare and short branch at `0x159bd`, and a four-byte stack-address load at `0x15b8b`. All four are bounded by complete matching instructions in the object and executable, carry no relocation fields, and replace their NASM slices. The profile-one C placement audit now covers 2,050 bytes across 133 LE sites. The optional Watcom 10.0a estimate does not yet credit these spans.

Text scroll cell scaling, bounds and row dispatch supply 385 exact bytes: 331 compiler bytes and 54 inline bytes for signed division and partial EDX loads. Twenty-two LE references and four clear and move call targets are verified. The bounds slices use the owning EBP frame.

[Translated newline handling](../src/runtime/txtout.c) supplies 53 compiler-generated bytes, six LE references and the scroll call.

The [text-row mover draft](../src/runtime/move_text_rows.c) adds 12 bytes of BIOS selector and offset access and five bytes of the loop guard. The [segmented fixture](../tools/check_text_rows.py) passes 36 cases covering both directions, overlap, zero counts and different row widths. It uses flat protected-mode descriptors and checks preserved segments and write bounds. Other matching spans retain their existing C owners.

The near-heap growth limit calculation now supplies 19 compiler-generated bytes from [C](../src/runtime/near_heap_growth.c), including the unsigned overflow check and saturated request. Its memory-limit relocation is bound to the original target.

The initial heap block release now matches 30 bytes from [C](../src/runtime/near_heap_growth.c): 27 compiler-generated bytes and a three-byte inline stack load. The free call retains its original target.

The contiguous heap extension now matches 27 bytes from [C](../src/runtime/near_heap_growth.c), including 16 compiler-generated bytes and 11 inline bytes for the shared stack frame and branch. The reserved EBP register remains part of the original frame.

The segment resize validation now matches 33 additional bytes from [C](../src/runtime/near_heap_growth.c). The compiler public layout is checked separately from the two overlapping credited bytes; 21 bytes of the new span remain inline guards and stack access.

Watcom's string concatenation intrinsic supplies 28 additional bytes in the scan and copy loop of `strcat_`, verified against the original. Segment setup and the two branch encodings remain in assembly.

The string-copy pair now matches 28 bytes from [C](../src/runtime/string_format_helpers.c), including 16 compiler-generated bytes and 12 inline bytes for register saving and the original branches.

The allocation size rounding and minimum clamp now match 21 bytes from [C](../src/runtime/near_heap_allocate.c). Five bytes remain inline for the overflow branch and carry mask.

Heap split preparation and allocation marking now match 24 bytes from [C](../src/runtime/near_heap_allocate.c), including eight inline bytes for the split guard and tag operation.

The free-list scan now matches 28 bytes from [C](../src/runtime/near_heap_allocate.c): 17 compiler-generated and 11 inline bytes for the guards and carry mask.

The free-block split and relink now match 30 bytes from [C](../src/runtime/near_heap_allocate.c), including a two-byte inline jump to the allocation marker.

Whole-block unlinking now matches 21 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no new inline instructions.

The allocator cursor selection now matches 20 bytes from [C](../src/runtime/near_heap_allocate.c), including 11 inline bytes for the original guards and register clear.

The free-list counter updates now match 24 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no inline assembly.

Free-list insertion now matches 17 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no new inline assembly.

Free-list insertion and preceding-block coalescing now match 48 bytes from [C](../src/runtime/near_heap_allocate.c), including 13 inline bytes for the exchange and branches.

The free-list scan cost estimate now contributes 14 verified bytes from [C](../src/runtime/near_heap_allocate.c). The compiler uses XOR to clear the division high word, so that instruction remains in assembly.

The free-list cursor selection and division estimate now contribute 24 verified bytes from [C](../src/runtime/near_heap_allocate.c). The compiler's XOR differs from the original SUB used to clear EDX, so the latter remains in assembly.

The free-list traversal now matches 23 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c). The three-step loop and its exit branches match without inline assembly.

Following-block coalescing now matches 31 bytes from [C](../src/runtime/near_heap_allocate.c), including four inline bytes for the saved register and return to the scan.

Released-block inspection now matches 25 bytes from [C](../src/runtime/near_heap_allocate.c), including 12 inline bytes for the tag guards.

The physical-block scan now matches 24 bytes from [C](../src/runtime/near_heap_allocate.c), including five inline bytes for the free-tag guard.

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

Text-cell buffer selection adds 36 compiler-generated bytes with five verified data references.

General graphics clipping now reuses 240 compiler-generated bytes across fourteen verified straight-line spans. Eight data references match the pinned image. The original branches and unmatched frame code remain in assembly.

Text-row buffer selection adds 36 compiler-generated bytes with five verified data references.

Text-row address calculation adds 51 compiler-generated bytes, including two verified data references.

Text-row copy setup and stride scaling add 38 compiler-generated bytes, including one verified data reference.

Text-row copy arguments and advancement add 26 compiler-generated bytes. The loop branch remains in assembly.

The text renderer now credits 34 compiler-generated bytes for bitmap font selection and 18 for text height calculation. The font and dimension references resolve to the original LE targets. The signed division setup retains its original CDQ instruction.

The glyph position setup now matches 29 compiler-generated bytes, and centering adds 14 more. The branch and signed extension remain in the original assembly.

Graphics text rows now credit five register-save bytes and ten font selector load bytes. The C source also corrects the BIOS font argument order.

Text-mode row selection now credits 22 additional compiler-generated bytes for default rows, font services and the return and comparison sequence.

The text-row audit also credits 18 compiler bytes for register saves, row checks and returns. The graphics font register transfer adds two bytes.

The [banked graphics mode C draft](../src/runtime/set_standard_text_rows.c) passes 164 bounded comparisons of adapter probing, mode setup calls, global state and preserved registers. Six instruction spans and the six-entry generated jump table supply 507 compiler bytes with verified call, CODE and DATA references. A parameter-order sweep and signed-word prefix variants identified the matching register setup. The full compiled body still differs. The [check](../tools/check_banked_mode.py) models the device calls and checks the low-word return contract.

The [legacy font C draft](../src/runtime/set_standard_text_rows.c) passes eight bounded comparisons of BIOS calls, port writes, video memory, cursor state and preserved registers. Fifty compiler bytes match the target. The full compiled body still differs. The [check](../tools/check_other_font.py) models the segmented memory and BIOS calls.

The [counted-text C draft](../src/runtime/txtout.c) passes 56 bounded comparisons of cursor state, draw and scroll calls, BIOS arguments and preserved registers. Nine matching register-save, pointer-load and return bytes are credited. The full compiled body still differs from the target. The [check](../tools/check_text_window.py) uses the pinned object code.

The [scroll-window C draft](../src/runtime/txtscrl.c) passes 54 bounded comparisons of row-mover arguments and preserved registers. Only the nine matching register-save and restore bytes are credited. The full compiled body still differs from the target.

Run `python tools/check_scroll_window.py <reference-exe> <compiled-txtscrl-obj>` with Unicorn installed to repeat the bounded comparison.
The [VBE bank-shift calculation](../src/runtime/graphics_bank_shift.c) supplies
28 compiler-generated bytes in three spans. The original loads the divisor
between the immediate and CDQ, and branches to a shared success block.
Both writes resolve to the original bank-shift byte. The
[CPU comparison](../tools/check_graphics_bank_shift.py) checks 261 nonzero
granularities against the original calculation.
The [VBE retry draft](../src/runtime/graphics_vbe_retry.c) contributes 45 exact
bytes across five spans, including 12 inline BIOS bytes. The shared failure
and success branches remain in assembly. The
[CPU comparison](../tools/check_graphics_vbe_retry.py) checks 18 combinations
of mode numbers and modeled BIOS responses.
The [graphics mode check](../src/runtime/graphics_mode_check.c) supplies
190 matching bytes across six placements, including 72 inline BIOS bytes.
The [CPU comparison](../tools/check_graphics_mode_check.py) checks 192
combinations of requested modes and reported BIOS values. The original
conditional exits remain in the owning assembly routine.
The [mode check](../src/runtime/graphics_mode_check.c) now also matches
36 bytes of masking, register clearing and signed comparisons across six
placements. Three paths share the eight-byte signed comparison sequence.
The existing [CPU comparison](../tools/check_graphics_mode_check.py) passes
all 192 cases with the revised source.
Four further graphics BIOS calls reuse the mode-check object's 12-byte
register setup and interrupt sequence. The placements cover adapter detection
and extended-mode setup. Each contains six inline BIOS bytes and six
compiler-generated register-clearing bytes.
The [scroll-window draft](../src/runtime/txtscrl.c) now supplies the
two-byte direction register transfer and seven-byte graphics-mode test.
The latter resolves the original graphics-active byte. The
[scroll comparison](../tools/check_scroll_window.py) passes 54 bounded cases.
Four additional [graphics row-mover](../src/runtime/graphics_move_rows.c)
placements reuse 25 compiler-generated bytes that load the pixel address
and bit offset. All four data references resolve to their original targets.
The [row-mover comparison](../tools/check_graphics_move_rows.py) passes
117 graphics cases.
The [adapter override](../src/runtime/graphics_adapter_override.c) contributes
14 compiler-generated bytes for the override test and load, with both data
references verified. The [CPU comparison](../tools/check_graphics_adapter_override.py)
checks six values through the return or BIOS fallback boundary.
The [legacy graphics BIOS checks](../src/runtime/graphics_legacy_bios.c)
add 31 compiler-generated bytes for the service numbers, comparisons and
return values. The [CPU comparison](../tools/check_graphics_legacy_bios.py)
passes 16 modeled BIOS response combinations.

The binary32 packer now reuses the eight verified compiler bytes for
loading the mask and significand from the [rounding model](../src/runtime/round_single_model.c).
The two instructions have identical register inputs and no fixups. The
remaining packing operations retain their previous owners.

The [integer-packing model](../src/runtime/pack_integer_model.c) covers both
signed and unsigned extended-precision conversions, including overflow.
Its [differential fixture](../tools/check_pack_integer_model.py) compares
20,168 cases and checks register preservation and input memory. Ten bytes
of the original shared implementation now come from the compiled model.
The remaining instructions still use the assembly owner.

The [binary32 packer model](../src/runtime/pack_single_model.c) now handles
round-to-even, significand carry, exponent rebiasing, underflow and special
values in C. The [fixture](../tools/check_pack_single_model.py) compares
30,360 cases with the original and checks register and input preservation.
The exact build uses ten compiler-generated bytes for the rounding increment
and carry result. The other instructions retain their assembly ownership.

The [binary64 model](../src/runtime/pack_double_model.c) covers rounding,
normal and subnormal packing, overflow and special values. The model returns
the overflow notification code for its caller to deliver. The
[fixture](../tools/check_pack_double_model.py) compares 30,360 cases with the
original, observing the notification and skipping the external exception
handler. The exact build uses 34 compiler-generated bytes from the model.
The original variable-shift behavior at the smallest retained exponent is
preserved.

The [integer-rounding model](../src/runtime/round_integer_model.c) covers all
four rounding controls and the original halfway-bit behavior. The
[fixture](../tools/check_round_integer_model.py) checks 39,072 cases, including
every fractional-bit boundary and both signs. Two compiled stores replace
13 assembly bytes. The remaining flag-dependent instructions retain their
assembly ownership.

The [rounding word operations](../src/runtime/round_integer_ops.c) now supply
15 additional bytes for loading, clearing and incrementing the significand
words. The rounding fixture also checks 1,800 word operations and their
register contracts.

The [substring search](../src/runtime/strstr.c) now uses the Watcom `memcmp`
intrinsic with ES restored on both outcomes. The 194-byte object is unchanged.
The marker comparison attributes 11 additional bytes to compiler instructions.

The [radix formatters](../src/runtime/format_radix.c) now express digit and
output pointer updates in C. Both functions retain their exact code and
fixups. The marker comparison credits ten more compiler-generated bytes.

The [DOS path builder](../src/runtime/spawn_path.c) now uses C pointer
updates and a C drive-byte read. The marker comparison credits nine more
compiler-generated bytes while preserving the complete object.

The [hex formatter](../src/runtime/format_numeric.c) now positions its cursors
with C arithmetic after restoring ES. The marker comparison credits eleven
more compiler-generated bytes with the complete object unchanged.

The [fixed-point formatter](../src/runtime/format_numeric.c) now loads its
integer word from the C union. The marker comparison credits five more
compiler-generated bytes with the complete object unchanged.

The [radix formatters](../src/runtime/format_radix.c) now use unsigned C
remainder expressions. Both complete functions retain their exact bytes and
fixups. The marker audit credits twelve more compiler-generated bytes.

The [memory fill wrapper](../src/runtime/fill_memory.c) now expresses the byte
replication with register bindings. The marker audit credits four more
compiler-generated bytes with the complete object unchanged.

The [memory mover](../src/runtime/move_memory.c) now computes the forward and
backward copy counts and pointer updates in C. The marker audit credits 14
more compiler-generated bytes with the complete object unchanged.

The [memory move fixture](../tools/check_move_memory.py) checks 2,788 overlapping
and disjoint cases, including zero lengths and all four starting alignments.
It compares registers and flags with the original and memory with a byte-array
oracle. The emulator uses flat 32-bit segment descriptors.

The [radix formatters](../src/runtime/format_radix.c) now initialize the low
byte and return the saved output pointer through C bindings. The marker audit
credits six more compiler-generated bytes with the complete object unchanged.

## Earlier restoration notes

The [environment copy](../src/runtime/environment_copy.c) now initializes its string counter in C, removing two inline bytes. CODE and fixups remain identical.

The [environment allocation](../src/runtime/environment_copy.c) now computes the allocation size in C, removing four inline bytes. CODE and fixups remain identical.

The [environment copy](../src/runtime/environment_copy.c) now clears the vector offset in C, removing two inline bytes. CODE and fixups remain identical.

The [DOS access translation](../src/runtime/dos_access.c) now copies the error word in C, removing three inline bytes. CODE and fixups remain identical.

The [DOS access helper](../src/runtime/dos_access.c) now initializes the service register in C, removing four inline bytes. CODE and fixups remain identical.

The [DOS access helper](../src/runtime/dos_access.c) now sets the error-code high byte in C, removing two inline bytes. CODE and fixups remain identical.

The [command-line parser](../src/runtime/parse_command_line.c) now initializes its counter and stores argument pointers in C, removing 10 inline bytes. The exact build and 499 fixtures pass.

The [DOS access error path](../src/runtime/dos_access.c) now copies its result registers in C, removing six inline bytes. The exact build and 499 fixtures pass.

The [format engine](../src/runtime/format_engine.c) now clears its flag byte in C, removing two inline bytes. The exact build and 499 fixtures pass.

Both builds produce the same 414,639-byte CODE segment. The optional
[Watcom 10.0a build](../docs/EXACT-BUILD.md#optional-watcom-100a-modules)
compiles seven [actor patrol functions](../src/fate/actor_patrol.c), the
[sector panning loop and table](../src/fate/sector_panning.c) and the entire
[input routine](../src/fate/collect_input.c) from ordinary C.
The bundled build keeps the earlier C and NASM implementations for users
without that kit.

## Presentation span lengths

The [inclusive span length functions](../src/engine/presentation_span_extent.c) supply three verified three-byte sequences in presentation and masked-column rendering. The exact build verifies both register variants.

## Rendering comparison and pixel counts

The [polygon span comparison](../src/engine/fillpolygon_spans.c) supplies eight bytes of signed comparison output in page presentation. The [planar span count](../src/runtime/graphics_planar_whole.c) supplies three six-byte pixel-to-byte shifts. Marker comparisons confirm all four slices are compiler-generated.

## Text palette register setup

The [text DAC setup](../src/runtime/set_video_mode.c) now uses compiler-generated register arguments for 14 bytes previously emitted by inline assembly. The BIOS interrupt remains inline. Ordinary objects and marker builds verify the transfer.

## Text palette loop

The [text attribute loop](../src/runtime/set_video_mode.c) now increments the palette index and packed attribute in C. Seven bytes moved out of inline assembly. The ordinary object and marker build confirm the original encoding and register order.
