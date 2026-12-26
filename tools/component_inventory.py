"""Audit physical ownership independently of historical provenance and virtual layout."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import build_inline_evidence as helpers
import heap_growth_unit as grownear
from code_attribution import DEFAULT_PRECOMPILED_CODE, selected_libraries
from compare_exe import TARGET_SHA256
from restoration_build import ROOT, assert_fresh, load_units

CODE, DATA, END = 0x35600, 0x9b600, 741347
CODE_END = CODE + 414639
STUB = 0x2a50
VIRTUAL_END = DATA + 0x28a300
HISTORY = ROOT / 'tools/data/historical-members.json'
# The source defines the header, handler ending in IRET or RETF, and zero tail.
CALLBACKS = {'realcom.bin': (14, 199, 0xcf), 'ipx_receive_callback.bin': (0, 78, 0xcb)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return int(value, 0) if isinstance(value, str) else value


def read(path):
    return json.loads(path.read_bytes())


def digest(blob):
    return sha256(blob).hexdigest()


def check_cover(spans, start, end):
    cursor = start
    for row in spans:
        off = number(row['raw_offset'])
        require(off == cursor and type(row['bytes']) is int and row['bytes'] > 0,
                f'Gap, overlap or invalid length at {cursor:#x}')
        cursor += row['bytes']
    require(cursor == end, f'Coverage ends at {cursor:#x}, expected {end:#x}')


def marker_index(path, inventory):
    if path is None:
        return None
    report = read(path)
    require(report['target_sha256'] == TARGET_SHA256 and report['inventory_sha256'] == digest(inventory),
            'Markers must pin this image and the exact compiler inventory')
    index = {number(row['raw_offset']): row for row in report['routines']}
    require(len(index) == len(report['routines']), 'Duplicate marker placements')
    return index


def instructions(row, markers):
    size, offset = row['bytes'], number(row['raw_offset'])
    if markers is None:
        # These are aliases into audited public functions. Preserve their
        # known inline boundaries even when a marker report is not requested.
        inline_by_symbol = {
            'screencapture_': ((0x1ff, 0x202), (0x21b, 0x21c), (0x21e, 0x21f), (0x24f, 0x251),
                               (0x2d1, 0x2d3), (0x375, 0x376), (0x37b, 0x37c), (0x449, 0x44a),
                               (0x453, 0x454), (0x51f, 0x522)),
            'transmaskvline_': ((157, 163),),
            'transmaskvline2_': ((0x121, 0x127), (0x166, 0x16c)),
            'float_to_double_': ((8, 12), (28, 32), (42, 45), (65, 73)),
            'publish_resize_limit_': ((0, 3),),
            'prepare_resize_pages_': ((0, 3), (0x2b, 0x2f)),
            'prepare_planar_capture_': ((0, 8), (15, 16)),
            'planar_finish_part_1_': ((2, 10), (12, 19)),
            'planar_whole_part_0_': ((0, 4),),
            'planar_whole_part_1_': ((0, 6),),
            'cga_step_up_0_': ((1, 19),),
            'cga_step_up_1_': ((0, 8),),
            'cga_step_alt_0_': ((1, 19),),
            'cga_step_alt_1_': ((0, 8),),
            'crtc_bank_part_1_': ((0, 17),),
            'pattern_whole_part_0_': ((0, 4),),
            'pattern_whole_part_1_': ((0, 9),),
            'pattern_whole_part_2_': ((0, 3), (5, 14)),
            'pattern_whole_part_4_': ((0, 12),),
            'pattern_tail_part_0_': ((0, 3),),
            'pattern_tail_part_1_': ((0, 4), (10, 26)),
            'pattern_tail_part_2_': ((2, 4),),
            'pattern_tail_part_3_': ((0, 7),),
            'pattern_tail_part_4_': ((0, 1),),
            'capture_interleaved_part_0_': ((0, 2), (7, 9)),
            'capture_interleaved_part_1_': ((0, 11), (14, 23), (26, 28), (30, 35), (36, 39)),
            'capture_interleaved_part_3_': ((0, 2),),
            'capture_plane_part_0_': ((0, 3),),
            'capture_plane_part_1_': ((0, 2), (11, 13)),
            'capture_plane_part_2_': ((6, 19),),
            'capture_plane_part_3_': ((0, 3),),
            'capture_four_planes_part_0_': ((0, 2), (9, 11)),
            'capture_four_planes_part_3_': ((0, 2),),
            'capture_even_planes_': ((0, 2), (7, 9), (14, 16), (21, 23)),
            'replace_byte_run_copy_c_1_': ((0, 6),),
            'replace_byte_run_copy_c_2_': ((0, 8),),
            'replace_byte_run_copy_c_3_': ((0, 1),),
            'and_byte_run_loop_c_0': ((0, 11),),
            'or_byte_run_loop_c_0': ((0, 11),),
            'xor_byte_run_loop_c_0': ((0, 11),),
            'read_mono_pixel_tail_': ((4, 6),),
            'read_two_bit_pixel_tail_': ((4, 6),),
            'blit_two_bit_': ((0, 7), (12, 13)),
            'blit_two_bit_with_action_': ((0, 7), (22, 23)),
            'read_mono_pixel_load_': ((0, 3),),
            'read_two_bit_pixel_load_': ((0, 3),),
            'graphics_legacy_bios_setup_': ((6, 12),),
            'graphics_probe_bios_interrupt_': ((2, 8),),
            'other_font_entry_frame_': (),
            'graphics_vbe_status_setup_': ((4, 10),),
            'graphics_legacy_mode_compare_': (),
            'sbrk_entry_frame_': (),
            'heap_segment_limit_reuse_': ((0, 7),),
            'dos_resize_result_0_': ((0, 6),),
            'dos_resize_result_1_': ((0, 6),),
            'resize_entry_frame_': (),
            'other_font_video_segment_': (),
            'vga_register_span_0_': (),
            'vga_register_span_1_': ((0, 1),),
            'vga_register_span_2_': (),
            'vga_register_span_3_': ((0, 1),),
            'vga_register_span_4_': (),
            'vga_register_span_5_': ((0, 1), (6, 9)),
            'vga_register_span_6_': (),
            'vga_register_span_7_': ((5, 8), (14, 18), (25, 29)),
            'vga_register_span_8_': ((0, 1),),
            'vga_register_span_9_': (),
            'vga_register_span_10_': ((0, 1), (6, 9)),
            'vga_register_span_11_': ((2, 6),),
            'vga_register_span_12_': ((0, 1),),
            'vga_register_span_13_': (),
            'vga_register_span_14_': (),
            'legacy_bios_span_0_': (),
            'legacy_bios_span_1_': (),
            'legacy_bios_span_2_': (),
            'legacy_bios_span_3_': (),
            'legacy_bios_span_4_': (),
            'legacy_bios_span_5_': (),
            'adapter_override_test_': (),
            'adapter_override_load_': (),
            'graphics_move_load_0_': (),
            'graphics_move_load_1_': (),
            'graphics_move_load_2_': (),
            'graphics_move_load_3_': (),
            'scroll_window_direction_': (),
            'scroll_window_graphics_test_': (),
            'graphics_bios_setup_0_': ((6, 12),),
            'graphics_bios_setup_1_': ((6, 12),),
            'graphics_bios_setup_2_': ((6, 12),),
            'graphics_bios_setup_3_': ((6, 12),),
            'mode_check_mask_0_': (),
            'mode_check_clear_0_': (),
            'mode_check_mask_1_': (),
            'mode_check_clear_1_': (),
            'mode_check_mask_2_': (),
            'mode_check_clear_2_': (),
            'mode_check_mask_3_': (),
            'mode_check_clear_3_': (),
            'mode_check_mask_4_': (),
            'mode_check_clear_4_': (),
            'mode_check_mask_5_': (),
            'mode_check_clear_5_': (),
            'mode_check_compare_0_': (),
            'mode_check_compare_1_': (),
            'mode_check_compare_5_': (),
            'mode_check_span_0_': ((6, 12), (23, 29)),
            'mode_check_span_1_': ((6, 12), (23, 29)),
            'mode_check_span_2_': ((8, 14), (25, 31)),
            'mode_check_span_3_': ((6, 12), (23, 29)),
            'mode_check_span_4_': ((6, 12), (23, 29)),
            'mode_check_span_5_': ((8, 14), (25, 31)),
            'vbe_retry_span_0_': ((11, 17),),
            'vbe_retry_span_26_': ((0, 6),),
            'scroll_clear_text_top_': ((0, 6),),
            'scroll_clear_text_bottom_': ((7, 13),),
            'text_wrap_cursor_': (),
            'text_draw_single_': (),
            'text_carriage_return_': (),
            'text_update_bios_cursor_': (),
            'text_pair_fits_': (),
            'newline_column_': (),
            'text_newline_': (),
            'scroll_text_move_bounds_': ((23, 24), (33, 34), (62, 63), (73, 74)),
            'scroll_move_bounds_': ((14, 15), (21, 22), (44, 45), (52, 53)),
            'scroll_clear_bounds_': (),
            'scroll_graphics_y_bounds_': ((0, 7), (13, 20)),
            'scroll_graphics_x_bounds_': ((0, 7), (13, 20)),
            'scroll_height_size_': ((14, 17),),
            'scroll_width_size_': ((14, 17),),
            'scroll_scale_count_': (),
            'configure_other_text_font_bios_setup_': ((13, 19), (30, 40), (46, 52)),
            'sbrk_dpmi_allocation_slice_': ((2, 13),),
            'allocate_video_dos_copy_far_call_': (),
            'input_selection_forward_upper_clamp_': (),
            'input_selection_strafe_left_guard_': (),
            'cga_two_bit_mask_rotate_': ((0, 7),),
            'graphics_reuse_94073_': (),
            'graphics_reuse_94e81_': (),
            'graphics_reuse_950cd_': (),
            'graphics_reuse_95119_': (),
            'graphics_reuse_95dad_': (),
            'graphics_reuse_960ff_': (),
            'graphics_reuse_985f8_': (),
            'graphics_reuse_98680_': (),
            'graphics_reuse_99141_': (),
            'text_enabled_entry_': (),
            'line_signed_argument_load_973ab_': (),
            'line_step_left_9734f_': (),
            'line_step_up_97364_': (),
            'line_step_down_97369_': (),
            'solid_span_width_98c05_': (),
            'clip_second_x_address_': (),
            'clip_second_y_address_': (),
            'clip_first_x_address_': (),
            'clip_first_y_address_': (),
            'row_device_load_94e36_': (),
            'row_width_save_94e59_': (),
            'row_width_load_94e5e_': (),
            'row_destination_device_94e73_': (),
            'row_destination_width_94e7b_': (),
            'graphics_local_load_9859e_': (),
            'graphics_local_load_95144_': (),
            'graphics_local_load_95186_': (),
            'graphics_constant_987f2_': (),
            'graphics_constant_95d95_': (),
            'scroll_frame_setup_': (),
            'scroll_text_count_test_': (),
            'scroll_graphics_count_test_': (),
              'text_glyph_saved_registers_': (),
              'extended_mode_saved_registers_': (),
              'probe_far_word_load_': (),
              'text_row_native_965bb_': (),
              'text_row_native_965c0_': (),
              'text_row_native_965c7_': (),
              'text_row_native_965cc_': (),
              'text_row_native_965d1_': (),
              'text_row_native_965de_': (),
              'text_row_native_96601_': (),
              'text_row_native_96606_': (),
              'text_row_native_9661f_': (),
              'text_row_native_96636_': (),
              'text_row_native_9663b_': (),
              'text_row_native_96649_': (),
              'text_row_native_9664e_': (),
              'text_row_native_966a9_': (),
              'text_row_native_966ae_': (),
              'text_row_native_966ea_': (),
              'text_row_native_965a0_': (),
              'text_row_native_965a8_': (),
              'text_row_native_96626_': (),
              'text_row_native_9667f_': (),
              'text_row_native_9668a_': (),
              'text_row_native_96692_': (),
              'other_font_cursor_mask_': (),
              'line_byte_load_a_': (),
              'line_byte_load_b_': (),
              'line_byte_load_c_': (),
              'line_byte_load_d_': (),
              'clip_second_outcode_load_': (),
              'text_adapter_compare_': (),
              'line_signed_argument_load_': (),
              'glyph_height_comparison_': (),
              'glyph_position_load_': (),
              'scroll_text_direction_': (),
            'line_sub_prefix_': (),
            'line_add_prefix_': (),
            **{f'line_append_byte_{i}_': () for i in range(3)},
            'emit_line_opcodes_slice_': (),
            'graphics_span_load_screen_': ((0, 6),),
            **{f'text_character_span_{n:x}_': () for n in (4, 10, 132, 184, 271, 281, 297, 308, 348, 385, 399, 415, 441, 461, 481, 501, 516, 554)},
            **{f'bitmap_select_{op}_{part}_': () for op in ('replace', 'and', 'or', 'xor') for part in ('mask', 'run', 'return')},
            **{f'graphics_move_rows_span_{n:x}_': () for n in (0, 0x16, 0x4a, 0x54, 0x5e, 0x6e, 0x98, 0xab, 0xb2, 0xd3, 0xef, 0x108, 0x121)},
            'graphics_move_rows_span_20_': ((4, 6),),
        }
        spans = inline_by_symbol.get(row['symbol'])
        if row.get('object') == 'grownear.obj':
            base = offset - grownear.RAW
            require(0 <= base < base + size <= grownear.SIZE, 'Misplaced near-heap code')
            spans = [(a - base, b - base) for a, b in grownear.SERVICES
                     if a < base + size and b > base]
        if spans is None:
            yield 0, size, 'C object unmeasured'
            return
        pos = 0
        for lo, hi in spans:
            require(pos <= lo < hi <= size, 'Bad pinned inline boundaries')
            if pos < lo:
                yield pos, lo, 'compiler instructions'
            yield lo, hi, 'inline assembly'
            pos = hi
        if pos < size:
            yield pos, size, 'compiler instructions'
        return
    marker = markers.pop(offset, None)
    require(marker and all(marker[k] == row[k] for k in ('bytes', 'symbol', 'object')),
            f'Wrong marker placement at {offset:#x}')
    if marker['status'] == 'unknown':
        yield 0, size, 'unmeasured instructions'
        return
    require(marker['status'] == 'measured', 'Bad marker status')
    pos = inline = 0
    for lo, hi in marker['inline_offsets']:
        require(type(lo) is int and type(hi) is int and pos <= lo < hi <= size, 'Bad inline boundaries')
        if lo > pos:
            yield pos, lo, 'compiler instructions'
        yield lo, hi, 'inline assembly'
        inline += hi - lo
        pos = hi
    require(inline == marker['inline_bytes'] and size - inline == marker['native_generated_bytes'],
            'Marker attribution does not balance')
    if pos < size:
        yield pos, size, 'compiler instructions'


def implementation(row, group, area, image, markers):
    size = row['bytes']
    if group == 'c' and area == 'spans':
        yield from instructions(row, markers)
        return
    if group == 'data' and row.get('binary') in CALLBACKS:
        start, end, last = CALLBACKS[row['binary']]
        raw = number(row['raw_offset'])
        require(size == 384 and image[raw + end - 1] == last and not any(image[raw + end:raw + size]),
                'Unexpected real-mode callback layout')
        if start:
            yield 0, start, 'assembly data'
        yield start, end, 'assembly in DATA'
        yield end, size, 'assembly data'
        return
    if group == 'a':
        code = area == 'spans' or row.get('content') == 'instructions'
        kind = 'standalone assembly' if code else 'assembly table or alignment'
    elif group == 'c':
        kind = 'compiler table or alignment'
    elif group == 'fonts':
        kind = 'historical library data'
    elif row.get('binary') == 'remaining_initialized_data.bin':
        kind = 'unidentified data'
    else:
        kind = 'C data' if 'object' in row else 'assembly data'
    yield 0, size, kind


def candidate_ranges(evidence):
    """An alternative input never displaces a production owner in this report."""
    require(evidence['target_sha256'] == TARGET_SHA256, 'Wrong historical comparison image')
    spans = defaultdict(list)
    virtual = []
    rejected = []
    for row in evidence['members']:
        name = row['package']
        package = evidence['packages'][name]
        key = name + '/' + str(row['ordinal'] or row['member'])
        require(len(row['member_sha256']) == 64 and len(package['sha256']) == 64, 'Missing OMF hash')
        if row['status'] != 'candidate':
            require(row['status'] in ('companion-conflict', 'symbol-conflict'), 'Unrecognized decision')
            rejected.append(key)
            continue
        start = CODE + number(row['address']) - 0x10000
        end = start + row['size']
        require(CODE <= start < end <= CODE_END, 'Invalid historical CODE span')
        spans[start, end].append((key, package['role'], row['member']))
        for sibling in row.get('companions', []):
            if sibling['status'] not in ('bytes_equal', 'virtual_reservation'):
                continue
            if sibling['object'] == 1 and sibling['status'] == 'bytes_equal':
                lo = CODE + number(sibling['offset'])
                hi = lo + sibling['size']
                require(CODE <= lo < hi <= CODE_END, 'Invalid companion CODE span')
                spans[lo, hi].append((key, package['role'], row['member']))
                continue
            require(sibling['object'] == 2, 'Unexpected companion object')
            lo = DATA + number(sibling['offset'])
            hi = lo + sibling['size']
            if sibling['status'] == 'virtual_reservation':
                require(END <= lo < hi <= VIRTUAL_END, 'Invalid BSS reservation')
                virtual.append(dict(candidate=key, ds_offset=sibling['offset'], bytes=sibling['size']))
            else:
                require(DATA <= lo < hi <= END, 'Invalid historical DATA span')
                spans[lo, hi].append((key, package['role'], row['member']))
    bounds = sorted(spans)
    require(all(a[1] <= b[0] for a, b in zip(bounds, bounds[1:])), 'Partial historical overlap')
    return spans, virtual, rejected


def infer_role(path, kind):
    """Fallback roles indicate present source organization, never a proven SDK."""
    stem = Path(path).stem
    if kind == 'unidentified data' or stem in ('remaining_code_padding', 'code_entry_helpers'):
        return 'unidentified'
    if path.startswith('src/fate/'):
        return 'Fate'
    if path.startswith('src/engine/'):
        return 'Build engine'
    if path.startswith('src/network/'):
        return 'network'
    if path.startswith('src/cache/'):
        return 'Build cache'
    if stem.startswith(('graphics_', 'bitmap_', 'viewport_')):
        return 'graphics'
    if stem.startswith(('hmi_', 'audio_', 'pcm_', 'timer_', 'irq_')):
        return 'audio and timer'
    if stem.startswith(('fpu_', 'float_', 'software_float', 'crt_', 'dos_', 'runtime_', 'stdio_')):
        return 'runtime'
    return 'unidentified'


def split_regions(parts, claims):
    by_start = {lo: (hi, owners) for (lo, hi), owners in claims.items()}
    boundaries = sorted({value for pair in claims for value in pair})
    for part in parts:
        lo = part['raw_offset']
        end = lo + part['bytes']
        index = bisect_right(boundaries, lo)
        while lo < end:
            hi = min(end, boundaries[index]) if index < len(boundaries) else end
            row = dict(part, raw_offset=hex(lo), bytes=hi - lo)
            found = by_start.get(boundaries[index - 1]) if index else None
            if found and found[0] >= hi:
                _, owners = found
                labels = {item[1] for item in owners}
                role = next(iter(labels)) if len(labels) == 1 else 'shared Watcom helpers'
                row.update(component=role, evidence='OMF comparison', alternatives=[r[0] for r in owners])
                if part['region'] == 'CODE' and all(r[2].lower().endswith(('.asm', 'a.obj')) for r in owners):
                    row['historical_assembly'] = True
                # The CRT forward copy has two inline parts around a C shift.
                if (row['region'] == 'CODE' and row['implementation'] == 'inline assembly'
                        and row.get('object') == 'rtfmove.obj' and row['alternatives'] == ['crt/246']
                        and owners[0][2] == 'fmemmove' and found[0] - boundaries[index - 1] == 98):
                    offset = lo - boundaries[index - 1]
                    if (offset, row['bytes']) in ((66, 4), (72, 8)):
                        row.update(historical_assembly=True, historical_helper='copy_forward')
                if (row['region'] == 'CODE' and row['implementation'] == 'inline assembly'
                        and row.get('object') == 'grownear.obj' and row['alternatives'] == ['crt/3']
                        and owners[0][2] == 'grownear' and boundaries[index - 1] == grownear.RAW
                        and found[0] == grownear.RAW + grownear.SIZE):
                    service = grownear.SERVICES.get((lo - grownear.RAW, hi - grownear.RAW))
                    if service:
                        row.update(historical_assembly=True, historical_helper=service)
            yield row
            lo = hi
            index += 1


def source_inputs(build):
    """Reject unregistered object or binary substitutions instead of assuming origin by suffix."""
    assert_fresh(build)
    compiled = {unit.name.lower() + '.obj': unit for unit in load_units()}
    assembled = {}
    for row in read(build / 'asm/assembly-build.json')['units']:
        path = ROOT / row['source']
        require(path.suffix == '.asm' and digest(path.read_bytes()) == row['source_sha256'],
                f'Stale assembly source {path.name}')
        require(row['binary'] not in assembled and
                digest((build / 'asm' / row['binary']).read_bytes()) == row['binary_sha256'],
                'Stale or duplicated assembly output')
        for name, expected in row['dependencies'].items():
            require(digest((ROOT / name).read_bytes()) == expected, 'Stale assembly dependency ' + name)
        assembled[row['binary']] = row['source']
    return compiled, assembled


def library_owners(rows, starts, start, end, member):
    """Each range must cover an unbroken sequence of whole CODE owners."""
    index = bisect_right(starts, start) - 1
    cursor = start
    while cursor < end:
        require(0 <= index < len(rows) and starts[index] == cursor,
                'Historical library crosses an owner boundary: ' + member)
        row = rows[index]
        cursor += row['bytes']
        require(row['bytes'] > 0 and cursor <= end and row['region'] == 'CODE',
                'Invalid historical library owner: ' + member)
        yield row
        index += 1


def mark_library_code(rows, image, selections, *, active=DEFAULT_PRECOMPILED_CODE):
    """Validate the optional comparison even when source supplies the entire image."""
    starts = [number(row['raw_offset']) for row in rows]
    totals = Counter()
    for start, data, kind, member in selections:
        end = start + len(data)
        require(data and CODE <= start < end <= CODE_END and image[start:end] == data,
                'Historical library payload differs: ' + member)
        for row in library_owners(rows, starts, start, end, member):
            require(row['implementation'] in ('standalone assembly', 'assembly table or alignment')
                    and 'library_provider' not in row, 'Stale or overlapping historical library owner')
            row.update(library_provider=kind, library_member=member,
                       library_role='default' if active else 'alternative')
            totals[kind] += row['bytes']
    return totals


def match_library_members(rows, image, pointers, members):
    """Corroborate provenance without transferring ownership to the library."""
    from historical_crt import RAW_BIAS
    from verify_c_leaf import verify_leaf_relocations
    from watcom_assembly import assembly_source

    starts = [number(row['raw_offset']) for row in rows]
    totals = {}
    counted = set()
    for kind, member, code in members:
        name, address = member['name'], member['address']
        start = address + RAW_BIAS
        end = start + len(code)
        require(code and len(code) == member['size'] and CODE <= start < end <= CODE_END
                and image[start:end] == code, 'Full library CODE differs: ' + name)
        fields, targets = {}, {}
        last = 0
        for fix in sorted(member['fixups'], key=lambda item: item['site']):
            site = fix['site']
            require(last <= site and site + 4 <= len(code), 'Overlapping or out-of-range field: ' + name)
            last = site + 4
            if not fix['relative']:
                fields[site] = fix['offset']
                if fix['object'] == 1:
                    targets[site] = fix['offset']
        require(not any(address - i in pointers for i in range(1, 4)), 'Split LE pointer: ' + name)
        verify_leaf_relocations(code, fields, pointers, address, code_bindings=targets)

        counts = totals.setdefault(kind, dict(members=0, code_bytes=0, fields=0, le_sites=0,
                                             implementations=Counter()))
        # One startup member supplies both BEGTEXT and _TEXT.
        identity = kind, name, member.get('member_offset')
        if identity not in counted:
            counts['members'] += 1
            counted.add(identity)
        counts['code_bytes'] += len(code)
        counts['fields'] += len(member['fixups'])
        counts['le_sites'] += len(fields)
        source = assembly_source(kind, member)
        for row in library_owners(rows, starts, start, end, name):
            require('library_match' not in row, 'Overlapping library match: ' + name)
            if 'library_provider' in row:
                require((row['library_provider'], row['library_member']) == (kind, name),
                        'Library match disagrees with selected member: ' + name)
            row['library_match'] = dict(package=kind, member=name)
            if (source and row.get('library_role') != 'default' and row['implementation'] in
                    ('standalone assembly', 'inline assembly', 'assembly table or alignment')):
                row.update(historical_assembly=True, watcom_assembly_source=source)
            counts['implementations'][row['implementation']] += row['bytes']
    return totals


def next_step(row):
    """Prioritize original format evidence independently of current source ownership."""
    component, kind = row['component'], row['implementation']
    if row.get('library_role') == 'default':
        return 'retain verified dependency'
    if row.get('historical_assembly'):
        return 'preserve original assembly'
    if row.get('library_role') == 'alternative' or (
            'library_match' in row and kind in ('inline assembly', 'standalone assembly')):
        return 'qualify historical library'
    if kind in ('historical library data', 'prepared vendor stub'):
        return 'retain verified dependency'
    if component == 'container':
        return 'generate with linker'
    if component == 'unidentified' or kind == 'unidentified data':
        return 'investigate origin'
    if component.startswith('Watcom') or component in ('shared Watcom helpers', 'HMI audio'):
        return 'qualify historical library'
    if component in ('runtime', 'graphics', 'network', 'audio and timer'):
        return 'identify provider'
    if kind in ('unmeasured instructions', 'C object unmeasured'):
        return 'measure implementation'
    if kind in ('inline assembly', 'standalone assembly'):
        return 'review for C restoration'
    if kind == 'assembly in DATA':
        return 'preserve real-mode callback'
    return 'verify source and conventional link'


def historical_ranges(module):
    """Partition a verified 10.0a module using offsets relative to its public."""
    if module.prefix:
        yield module.raw, module.prefix, 'compiler table or alignment'
    start = module.raw + module.prefix
    cursor = 0
    require(bool(module.marker) == bool(module.inline_ranges), 'Missing or unexpected inline measurement')
    for lo, hi in module.inline_ranges:
        require(cursor <= lo < hi <= module.instructions, 'Invalid historical inline range')
        if lo > cursor:
            yield start + cursor, lo - cursor, 'compiler instructions'
        yield start + lo, hi - lo, 'inline assembly'
        cursor = hi
    if cursor < module.instructions:
        yield start + cursor, module.instructions - cursor, 'compiler instructions'


def replace_owners(rows, modules):
    """Swap each complete owner set once, before computing provenance or totals."""
    for m in modules:
        removed = [r for r in rows if r['region'] == 'CODE'
                   and m.raw <= r['raw_offset'] < m.end]
        require({r.get('object', r.get('binary')) for r in removed} == set(m.replaces),
                'Missing or reused 10.0a replacement owner')
        check_cover(removed, m.raw, m.end)
        rows = [r for r in rows if not m.raw <= r['raw_offset'] < m.end]
        source = 'src/' + m.unit.source + '.c'
        for offset, size, kind in historical_ranges(m):
            if size:
                rows.append(dict(raw_offset=offset, bytes=size, region='CODE', implementation=kind,
                                 object=m.name, flags=m.unit.flags, source=source, component=infer_role(source, kind),
                                 evidence='source role only', compiler='Watcom 10.0a'))
        rows.sort(key=lambda r: r['raw_offset'])
    return rows


def inventory(build, marker_path=None, *, watcom100a=False):
    image = (build / 'FATE.EXE').read_bytes()
    require(len(image) == END and digest(image) == TARGET_SHA256, 'Expected exact demo build')
    code_blob = (build / 'c.json').read_bytes()
    markers = marker_index(marker_path, code_blob)
    compiled, assembled = source_inputs(build)
    evidence = read(HISTORY)
    claims, virtual, rejected = candidate_ranges(evidence)
    rows = []
    for start, stop, kind, owner, source in (
            (0, STUB, 'prepared vendor stub', 'DOS extender', 'tools/inputs/demo/dos-stub.bin'),
            (STUB, CODE, 'LE header, tables and alignment', 'container', 'tools/build_fate_exe.py'),
            (CODE_END, DATA, 'page padding', 'container', 'tools/build_fate_exe.py')):
        rows.append(dict(raw_offset=start, bytes=stop-start, region='container', implementation=kind,
                         component=owner, evidence='production input', source=source))
    for group, dataset in (('c', json.loads(code_blob)), ('a', read(build / 'assembly.json')),
                           ('data', read(build / 'initialized.json')), ('fonts', read(build / 'fonts.json'))):
        require(dataset['target_sha256'] == TARGET_SHA256, 'Inventory target differs')
        for area in ('spans', 'non_routine_code_spans'):
            for entry in dataset.get(area, []):
                start, n = number(entry['raw_offset']), entry['bytes']
                is_code = group in ('c', 'a')
                lower, upper = (CODE, CODE_END) if is_code else (DATA, END)
                require(lower <= start < start + n <= upper, 'Span outside its declared image region')
                payload = image[start:start + n]
                if is_code or 'payload_sha256' in entry:
                    loaded = entry.get('loaded_bytes', n)
                    require(loaded >= n and digest(payload + bytes(loaded - n)) ==
                            entry['sha256' if is_code else 'payload_sha256'], f'Bad span at {start:#x}')
                origin = {}
                if group == 'fonts':
                    source = dataset['library']
                    origin['member'] = entry['member']
                elif 'object' in entry:
                    unit = compiled.get(entry['object'].lower())
                    require(unit is not None, f"No source for {entry['object']}")
                    source = 'src/' + unit.source + '.c'
                    origin.update(object=entry['object'], flags=unit.flags)
                else:
                    if watcom100a and is_code:
                        origin['binary'] = entry['binary']
                    source = assembled[entry['binary']]
                    require(entry.get('source', source) == source, 'Assembly owner differs')
                require((ROOT / source).is_file(), 'Source path missing ' + source)
                for a, b, kind in implementation(entry, group, area, image, markers):
                    if group == 'fonts':
                        role, basis = 'Watcom graphics', 'pinned dependency'
                    else:
                        role, basis = infer_role(source, kind), 'source role only'
                    rows.append(dict(raw_offset=start+a, bytes=b-a, region='CODE' if is_code else 'DATA',
                                     source=source, component=role, evidence=basis, implementation=kind, **origin))
    require(not markers, 'Extra marker placements')
    rows.sort(key=lambda r: r['raw_offset'])
    check_cover(rows, 0, END)
    # Verify comparison ranges before optional C modules replace any of them.
    from historical_vendor import bundled_members, comparison_code
    members = tuple(bundled_members())
    candidates = mark_library_code(rows, image, comparison_code(members),
                                   active=DEFAULT_PRECOMPILED_CODE and not watcom100a)
    if watcom100a:
        from build_watcom100a import inventory_modules
        rows = replace_owners(rows, inventory_modules(build))
        check_cover(rows, 0, END)
    helper_data = helpers.LEDGER.read_bytes()
    helper_ledger = json.loads(helper_data)
    sites = helpers.ranges(image, evidence, helper_ledger)
    final = list(helpers.partition(split_regions(rows, claims), sites))
    helpers.overlay_evidence(final, image, helper_ledger)
    helpers.motion_evidence(final, image, helper_ledger)
    helpers.game_evidence(final, image, helper_ledger)
    check_cover(final, 0, END)
    from le_fixups import read_le_fixups
    from watcom_assembly import crt_evidence, math_evidence
    pointers = read_le_fixups(image)['pointers']
    matches = match_library_members(final, image, pointers, members)
    math = match_library_members(final, image, pointers, math_evidence(image))
    crt = match_library_members(final, image, pointers, crt_evidence(image))
    totals = defaultdict(Counter)
    roles = defaultdict(Counter)
    methods = defaultdict(Counter)
    hand, work, original_helpers = Counter(), Counter(), Counter()
    for row in final:
        part, n = row['region'], row['bytes']
        totals[part][row['implementation']] += n
        roles[part][row['component']] += n
        methods[part][row['evidence']] += n
        row['next_step'] = next_step(row)
        if row['implementation'] in ('standalone assembly', 'inline assembly') and row.get('library_role') != 'default':
            work[row['next_step']] += n
        if row.get('historical_assembly'):
            hand[row['implementation']] += n
        if 'historical_helper' in row:
            original_helpers[row['historical_helper']] += n
    return dict(target_sha256=TARGET_SHA256, image_bytes=END, implementation=totals,
                roles=roles, provenance=methods, comparison_library_code=candidates,
                default_library_code=candidates if DEFAULT_PRECOMPILED_CODE else {},
                selected_library_code=selected_libraries(final), library_matches=matches,
                original_assembly_evidence=hand, math_assembly_evidence=math, crt_assembly_evidence=crt,
                historical_helper_assembly=original_helpers, helper_ledger_sha256=digest(helper_data),
                marker_report_sha256=digest(marker_path.read_bytes()) if marker_path else None,
                historical_ledger_sha256=digest(HISTORY.read_bytes()), assembly_work=work,
                temporary_object_bytes=sum(r['bytes'] for r in final if r['implementation'] == 'temporary object'),
                unbacked_data_bytes=VIRTUAL_END - END, bss_candidates=virtual,
                rejected_candidates=rejected, spans=final)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--markers', type=Path, help='Optional complete paired marker report')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--watcom100a', action='store_true', help='Credit the validated second image')
    args = parser.parse_args()
    result = inventory(args.build, args.markers, watcom100a=args.watcom100a)
    args.output.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('spans', 'bss_candidates')}, indent=2))
