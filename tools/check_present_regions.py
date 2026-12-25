"""Replay clipped, whole-page and banked presentation through both VBE interfaces."""
import argparse
import json
from dataclasses import replace
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_INS_IN, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from restoration_coverage import text_sha_matches
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
    parsed_leaf_object, verify_leaf_relocations,
)

NAME = 'present_regions_'
ENTRY, SIZE, MOVED = 0x44220, 1356, 0x380000
TIMER, INTERRUPT, RESTORE = 0x31ec4, 0x4380a, 0x4abbe
SET_BANK, DISPLAY = 0x370000, 0x370004
STACK, STOP = 0x3f0000, 0x3ff000
SCREEN, LINEAR, WINDOW = 0x400000, 0x440000, 0xa0000
PITCH, HEIGHT = 2047, 67
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


def addr(name):
    return DS + DATA_OFFSETS['_' + name]


def scenarios():
    # At Y=32 the bank ends after 32 pixels. Exercise an exact boundary,
    # an overrun, a preselected bank and both odd and even copy lengths.
    for width in (1, 2, 3, 4, 7, 27, 28, 39):
        yield 'bank', width, 5, 31, 34, 0 if width & 1 else -1, []
    yield 'bank', 81, 2, 63, 66, 1, []
    for width in (3, 15, 64):
        yield 'full', width, 1, 31, 33, -1, []
        yield 'bank-full', width, 2, 32, 33, -1, []
    yield 'off', 7, 3, 31, 33, -1, []
    for columns in (
            [(2, 3)], [(0, 1), (1, 1)], [(4, 4), (4, 4)],
            [(0, 4), (0, 4), (2, 5), (3, 4), (0, 6), (0, 0), (5, 8)],
            [(31, 35), (32, 35), (35, 38), (31, 35), (34, 34), (30, 33), (32, 32)],
            [(30, 33)] * 9 + [(35, 39), (33, 35), (32, 40), (32, 36)]):
        yield 'clip', len(columns), 3, 0, HEIGHT - 1, -1, columns


# Five expanded COPY_SPAN calls, one full-width copy and two banked copies.
# An unsplit banked row jumps to the same copy as the tail after a window switch.
COPY_SITES = (0x114, 0x160, 0x1bc, 0x219, 0x28b, 0x2d3, 0x3e3, 0x478)


def run(code, pc, restore, case, pm_bank, pm_display, skip, page):
    mode, width, x1, y1, y2, bank, columns = case
    full, banked = mode in ('full', 'bank-full'), mode.startswith('bank')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x480000)
    cpu.mem_write(pc, code)
    cpu.mem_write(RESTORE, restore)
    for at in (SET_BANK, DISPLAY, TIMER, INTERRUPT):
        cpu.mem_write(at, b'\xc3')
    for name, value in (
            ('windowx1', x1), ('windowx2', x1 + width - 1), ('windowy1', y1), ('windowy2', y2),
            ('xdim', width), ('ydim', HEIGHT), ('screen', SCREEN), ('current_vesa_bank', bank),
            ('use_software_framebuffer', int(mode != 'off')), ('linear_framebuffer_enabled', int(not banked)),
            ('skip_bank_switch', skip), ('display_page_bytes', 0x62784),
            ('vesa_pm_set_window', SET_BANK if pm_bank else 0),
            ('vesa_pm_set_display_start', DISPLAY if pm_display else 0)):
        cpu.mem_write(addr(name), pack('<i', value))
    cpu.mem_write(addr('bank_shift'), b'\x02')
    cpu.mem_write(addr('draw_single_page_sprite'), bytes([int(full or mode == 'off')]))
    cpu.mem_write(addr('page_offsets') + 4 * page, pack('<HH', page * 4, page * HEIGHT))
    cpu.mem_write(addr('linear_page_addresses') + 4 * page, pack('<I', LINEAR))
    for y in range(HEIGHT):
        cpu.mem_write(addr('ylookup') + y * 4, pack('<i', y * PITCH))
    for x, (top, bottom) in enumerate(columns, x1):
        cpu.mem_write(addr('startumost') + x * 2, pack('<h', top))
        cpu.mem_write(addr('startdmost') + x * 2, pack('<h', bottom))

    seed = {r: 0xac000000 + 0x13456 * i for i, r in enumerate(SAVED)}
    for reg, v in seed.items():
        cpu.reg_write(reg, v)
    cpu.reg_write(UC_X86_REG_EAX, page)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP))
    pixels = (bytes(range(1, 252)) * (PITCH * HEIGHT // 251 + 1))[:PITCH * HEIGHT]
    cpu.mem_write(SCREEN, pixels)
    events, writes, ports, exits = [], [], [], []
    actual = bytearray(len(pixels))

    def hook(u, at, size, _):
        sp = u.reg_read(UC_X86_REG_ESP)
        if at == RESTORE:
            exits.append(sp)
            return
        assert sp == STACK - 84
        a = u.reg_read(UC_X86_REG_EAX)
        b, c, d = (u.reg_read(reg) for reg in SAVED[:3])
        if at == TIMER:
            events.append(('timer',))
        elif at == INTERRUPT:
            assert a == 0x10 and d == b == STACK - 76
            ax, bx, cx, dx = unpack('<HHHH', u.mem_read(d, 8))
            assert ax in (0x4f05, 0x4f07) and bx == 0
            events.append(('window', dx) if ax == 0x4f05 else ('display', cx, dx))
        else:
            assert a == b == 0
            if at == SET_BANK:
                assert c == 0
                events.append(('window-pm', d))
            else:
                events.append(('display-pm', c, d))
        u.reg_write(UC_X86_REG_EAX, 0xface004f)

    copies = []

    def copy(u, at, size, _):
        source, dest, length = (u.reg_read(reg) for reg in (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ECX))
        copies.append((at - pc, source, dest, length))

    for site in COPY_SITES:
        cpu.hook_add(UC_HOOK_CODE, copy, begin=pc + site, end=pc + site)

    def port(u, number, size, _):
        assert (number, size) == (0x3da, 1)
        ports.append(number)
        return 1 if len(ports) <= 2 else 0

    def trace(u, access, at, size, value, _):
        if STACK - 84 <= at and at + size <= STACK:
            return
        if WINDOW <= at and at + size <= WINDOW + 65536:
            assert banked
            index = unpack('<i', u.mem_read(addr('current_vesa_bank'), 4))[0]
            dest = index * 65536 + at - WINDOW
            assert 0 <= dest <= len(actual) - size
            actual[dest:dest + size] = value.to_bytes(size, 'little')
        elif LINEAR <= at and at + size <= LINEAR + len(actual):
            assert not banked
        else:
            assert ((at, size) in ((addr('current_vesa_bank'), 4), (addr('draw_single_page_sprite'), 1))
                    or (size == 4 and 0 <= at - addr('source_rows') < 4 * HEIGHT))
        writes.append((at, size, value))

    for at in (SET_BANK, DISPLAY, TIMER, INTERRUPT, RESTORE):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=at, end=at)
    cpu.hook_add(UC_HOOK_MEM_WRITE, trace)
    cpu.hook_add(UC_HOOK_INSN, port, None, 1, 0, UC_X86_INS_IN)
    cpu.emu_start(pc, STOP, count=40000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(r) == v for r, v in seed.items()) and exits == [STACK - 24]
    assert len(ports) == (0 if skip else 3)
    assert cpu.mem_read(addr('draw_single_page_sprite'), 1)[0] == int(mode == 'off')

    # Compute the expected image directly from visible columns or the rectangle.
    # This does not use the original span traversal or the VBE copy split.
    expected = bytearray(len(pixels))
    wanted = []
    row_copies = []
    if mode == 'clip':
        for x, (top, bottom) in enumerate(columns, x1):
            for y in range(top, bottom):
                expected[y * PITCH + x] = pixels[y * PITCH + x]
        for y in range(0, HEIGHT, 32):
            visible = [lo <= y < hi for lo, hi in columns]
            wanted.extend(('timer',) for i, yes in enumerate(visible) if yes and (i == 0 or not visible[i - 1]))
    elif mode != 'off':
        if full:
            x1, y1, y2 = 0, 0, HEIGHT - 1
        for y in range(y1, y2 + 1):
            start = y * PITCH + x1
            expected[start:start + width] = pixels[start:start + width]
            if banked:
                pos = start & 65535
                first = min(width, 65536 - pos)
                row_copies.append((0x478 if first == width else 0x3e3, SCREEN + start, WINDOW + pos, first))
                if first < width:
                    row_copies.append((0x478, SCREEN + start + first, WINDOW, width - first))
                for index in range(start >> 16, ((start + width - 1) >> 16) + 1):
                    if index != bank:
                        bank = index
                        wanted.extend([('window-pm' if pm_bank else 'window', bank << 2), ('timer',)])
            elif y % 32 == 0:
                wanted.append(('timer',))
    if not skip:
        offset = page * 0x62784
        wanted.append(('display-pm', offset >> 2, offset >> 18) if pm_display
                      else ('display', page * 4, page * HEIGHT))
        wanted.append(('timer',))
    assert events == wanted, (case, events, wanted)
    assert unpack('<i', cpu.mem_read(addr('current_vesa_bank'), 4))[0] == bank
    if not banked:
        actual = cpu.mem_read(LINEAR, len(pixels))
    assert actual == expected, (case, next(i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1]))
    if banked:
        assert copies == row_copies, (case, copies, row_copies)
    return writes, copies


def check_controls(build, raw, refs):
    # Keep all 34 former placements as independent compiler checks. Only
    # the complete public contributes bytes and fixups to the executable.
    data = Path(__file__).resolve().parent / 'data'
    evidence = json.loads((data / 'watcom-present-regions-transfer.json').read_bytes())
    extent, fields = bind_leaf_details((build / 'presext.obj').read_bytes(), 'presentation_extent_edx_', {})
    assert not fields and len(extent) == 4 and extent[:3] == raw[0x5e:0x61]
    covered = set(range(0x5e, 0x61))
    count = 1
    for item in evidence['earlier_controls']:
        blob = (build / item['object']).read_bytes()
        record = (data.parent.parent / item['evidence']).read_bytes()
        assert text_sha_matches(record, item['sha256'])
        old = json.loads(record)
        assert old['target_sha256'] == evidence['target_sha256']
        assert text_sha_matches((data.parent.parent / item['source']).read_bytes(), old['source_sha256'])
        for part in old['transfers']:
            start = part['raw_offset'] - 0x69820
            end = start + part['bytes']
            lo, hi = part['compiler_slice']
            code, fields = bind_leaf_details(blob, part['compiler_public'], DATA_OFFSETS,
                                             address=ENTRY + start - lo)
            assert len(code) == part['compiler_public_bytes'] and 0 <= lo < hi <= len(code)
            assert 0 <= start < end <= SIZE and code[lo:hi] == raw[start:end]
            assert {k - lo: v for k, v in fields.items() if lo <= k < hi} == {
                k - start: v for k, v in refs.items() if start <= k < end}
            covered.update(range(start, end))
            count += 1
    assert count == 34 and len(covered) == 174


def check(exe, build):
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    blob = (build / 'presregs.obj').read_bytes()
    fields = parsed_leaf_object(blob)[4]
    assert len(fields) == 69 and sum(f.relative for f in fields) == 13
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}

    def bind(obj, symbol=NAME, address=ENTRY, data=DATA_OFFSETS):
        return bind_leaf_details(obj, symbol, data, address=address, functions=FUNCTION_ADDRESSES)

    raw, refs = bind(blob)
    assert raw == exe[0x69820:0x69820 + SIZE] and len(refs) == 56
    verify_leaf_relocations(raw, refs, pointers, ENTRY)
    check_controls(build, raw, refs)
    # Check the actual C owner for the shared epilogue in both placements.
    start = LEAVES['transmaskvline_'][0] - 0x25600
    body, _ = bind((build / 'transcol.obj').read_bytes(), 'transmaskvline_', start, loaded)
    restore = body[RESTORE - start:]
    assert len(restore) == 7 and restore == original[RESTORE:RESTORE + 7]
    # The DAC flag is byte ten of the same controller block populated by
    # mode setup. Verify both publics and the page selector's five pops.
    pages = (build / 'vesapage.obj').read_bytes()
    for symbol, count in (('set_vesa_dac_width_', 1), ('select_vesa_draw_page_', 12)):
        offset, size = LEAVES[symbol]
        pc = FUNCTION_ADDRESSES[symbol]
        part, sites = bind(pages, symbol, pc)
        assert part == exe[offset:offset + size] and len(sites) == count
        verify_leaf_relocations(part, sites, pointers, pc)
        moved, _ = bind(pages, symbol, MOVED, loaded)
        if symbol == 'set_vesa_dac_width_':
            assert list(sites.values()) == [DATA_OFFSETS['_vesa_controller_info'] + 10]
        else:
            assert moved[-5] == 0xe9
            assert MOVED + size + unpack('<i', moved[-4:])[0] == RESTORE + 1
            assert restore[1:] == bytes.fromhex('5f5e5a595bc3')
    for damaged, found in (
            (mutate_public_byte(blob, NAME, 0x24a), True),
            rewrite_fixup(blob, lambda f: f.offset == 0x548, lambda f: replace(f, relative=False)),
            rewrite_fixup(blob, lambda f: f.offset == 0x19, lambda f: replace(f, displacement=4))):
        assert found
        try:
            changed, _ = bind(damaged)
        except ValueError as exc:
            assert 'context fixup records' in str(exc) or 'context digest' in str(exc)
        else:
            assert changed != raw

    runs = [(ENTRY, bytes(original[ENTRY:ENTRY + SIZE]))]
    for pc in (ENTRY, MOVED):
        code, _ = bind(blob, address=pc, data=loaded)
        runs.append((pc, code))
    count = 0
    covered = set()
    for case in scenarios():
        for options in ((0, 0, 0, 2), (1, 1, 0, 1), (0, 1, 0, 0), (1, 0, 1, 2)):
            stores = None
            for pc, code in runs:
                result = run(code, pc, restore, case, *options)
                if stores is None:
                    stores = result
                assert result == stores, (case, options, hex(pc))
                covered.update(site for site, *_ in result[1])
            count += 1
    assert covered == set(COPY_SITES), set(COPY_SITES) - covered
    print(f'PASS: {count} cases on original and two Watcom placements, 56 LE fields, '
          'all eight copy sites, pixel coverage, ordered stores, timers, VBE callbacks, BIOS requests and stack restore')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
