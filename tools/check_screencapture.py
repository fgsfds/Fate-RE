"""Replay the complete PCX encoder with VGA planes, port I/O and DOS file calls."""
import argparse
from dataclasses import replace
from itertools import groupby
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_READ
from unicorn.x86_const import (
    UC_X86_INS_IN, UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX,
    UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI,
    UC_X86_REG_ESP,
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

NAME = 'screencapture_'
ENTRY, SIZE, MOVED = 0x4c368, 1319, 0x380000
RESTORE, PIXEL, PIXEL_RESTORE = 0x50347, 0x4c293, 0x4abbf
OPEN, WRITE, CLOSE = 0x61368, 0x62a97, 0x6219a
PATH, STACK, STOP = 0x390000, 0x3f0000, 0x3ff000
LINEAR, CHAINED, VGA = 0x400000, 0x460000, 0xa0000
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
DAC = bytes((i * 19 + 5) & 63 for i in range(768))
EGA = bytes((i * 13 + 3) & 63 for i in range(48))
HEADER = bytes((i * 11 + 7) & 255 for i in range(128))
FULL_WRITES = {0x3b0, 0x3f6, 0x428, 0x474, 0x4ce}


def addr(name):
    return DS + DATA_OFFSETS['_' + name]


def scenarios():
    # Distinct pixels give an exact encoded length until the first value >= 192.
    def distinct(n):
        return bytes(i % 191 for i in range(n))

    for mode in ('linear', 'chained'):
        for n in (1, 2, 62, 63, 64, 127):
            yield mode, n, bytes([192, 192, 192]) * n, 0, 9999, ''
        yield mode, 8, bytes([0, 1, 1, 191, 192, 255, 0, 0]) * 4, 1, 32767, ''
        yield mode, 3, distinct(12), 0, 9, 'open'
        yield mode, 5, distinct(10), 0, 0, 'header'
        yield mode, 5, distinct(10), 0, 1, 'final'
    for body in (distinct(4095) + b'\xff', distinct(4096), distinct(4095),
                 distinct(3327), distinct(3328), distinct(8201)):
        for failure in ('', 'block'):
            yield 'linear', len(body), body, 0, 12345, failure
    # Small synthetic heights exercise full planar reads without a whole game.
    pattern = bytes([0, 7, 8, 15, 1, 14, 2, 4])
    for inverse in (0, 1, 2, 255):
        yield 'planar', 640, pattern * 80, inverse, 42, ''
    for failure in ('', 'block'):
        yield 'planar', 640, pattern * 480, 1, 17, failure


def expected(pixels, width, planar, inverse):
    if planar and inverse == 1:
        pixels = pixels.translate(bytes.maketrans(bytes([0, 7, 8, 15]), bytes([15, 8, 7, 0])))
    result = bytearray()
    runs = 0
    for start in range(0, len(pixels), width):
        for color, group in groupby(pixels[start:start + width]):
            length = sum(1 for _ in group)
            while length:
                n = min(63, length)
                if n > 1 or color >= 192:
                    result.append(192 + n)
                result.append(color)
                length -= n
                runs += 1
    result.append(12)
    result.extend(v * 4 for v in (EGA.ljust(768, b'\0') if planar else DAC))
    return bytes(result), runs


def run(code, pc, helpers, case):
    mode, width, pixels, inverse, sequence, failure = case
    height = len(pixels) // width
    chained, planar = mode == 'chained', mode == 'planar'
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x480000)
    cpu.mem_write(pc, code)
    for entry, body in helpers.items():
        cpu.mem_write(entry, body)
    cpu.mem_write(PATH, b'shotXXXX.pcx\0')
    cpu.mem_write(addr('capture_sequence'), pack('<h', sequence))
    cpu.mem_write(addr('pcx_header'), HEADER)
    cpu.mem_write(addr('capture_palette16'), EGA)
    cpu.mem_write(addr('chainstat'), bytes([int(chained)]))
    for name, value in (('frameplace', LINEAR), ('chainplace', CHAINED),
                        ('qsetmode', height if planar else 200),
                        ('presentation_width', width), ('presentation_height', height)):
        cpu.mem_write(addr(name), pack('<I', value))
    cpu.mem_write(addr('pow2long'), pack('<8I', *(1 << i for i in range(8))))
    cpu.mem_write(STACK, pack('<I', STOP))
    seed = {reg: 0x76540000 + i for i, reg in enumerate(SAVED)}
    for reg, value in seed.items():
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EAX, PATH)
    cpu.reg_write(UC_X86_REG_EDX, 0xaabbcc00 | inverse)
    cpu.reg_write(UC_X86_REG_ESP, STACK)

    # One sentinel pixel makes the last speculative read observable.
    framed = pixels + b'\x05'
    if planar:
        planes = [bytearray((len(framed) + 7) // 8) for _ in range(4)]
        for i, color in enumerate(framed):
            for k, plane in enumerate(planes):
                if color & (1 << k):
                    plane[i // 8] |= 128 >> (i & 7)
        planes = list(map(bytes, planes))
    elif chained:
        planes = [framed[i::4] for i in range(4)]
    else:
        cpu.mem_write(LINEAR, framed)
    writes, events, calls, reads = [], [], [], []
    speaker, dac = 0xb4, None
    selected = 0

    def port_out(u, port, size, value, _):
        nonlocal speaker, selected, dac
        events.append((port, size, value))
        if port == 0x61:
            assert size == 1 and value in (0xb4, 0xb7)
            speaker = value
        elif port == 0x3c7:
            assert size == 1 and value == 0 and not planar
            dac = 0
        elif port == 0x3ce and chained:
            assert size == 2 and value & 255 == 4
            selected = value >> 8
            u.mem_write(CHAINED, planes[selected])
        elif port == 0x3ce and planar:
            assert size == 1 and value == 4
        else:
            assert planar and port == 0x3cf and size == 1 and 0 <= value < 4
            selected = value
            u.mem_write(VGA, planes[selected])

    def port_in(u, port, size, _):
        nonlocal dac
        assert size == 1
        if port == 0x61:
            return speaker
        assert port == 0x3c9 and dac is not None and dac < len(DAC)
        dac += 1
        return DAC[dac - 1]

    def sample(u, access, at, size, value, _):
        assert size == 1
        if planar:
            reads.append((at - VGA, selected))
        else:
            reads.append((at - CHAINED) * 4 + selected if chained else at - LINEAR)

    aperture = VGA if planar else CHAINED if chained else LINEAR
    cpu.hook_add(UC_HOOK_MEM_READ, sample, begin=aperture, end=aperture + 0xffff)
    cpu.hook_add(UC_HOOK_INSN, port_out, None, 1, 0, UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_INSN, port_in, None, 1, 0, UC_X86_INS_IN)

    def file_call(u, at, size, _):
        sp = u.reg_read(UC_X86_REG_ESP)
        ret, = unpack('<I', u.mem_read(sp, 4))
        site = ret - pc - 5
        calls.append(site)
        if at == OPEN:
            assert site == 0x92 and unpack('<3I', u.mem_read(sp + 4, 12)) == (PATH, 0x261, 0x80)
            result = -1 if failure == 'open' else 13
        else:
            assert u.reg_read(UC_X86_REG_EAX) == 13
            if at == CLOSE:
                assert site in (0x3c2, 0x509)
                result = 0
            else:
                assert at == WRITE and site in FULL_WRITES | {0x1b5, 0x4f8}
                n = u.reg_read(UC_X86_REG_EBX)
                ptr = u.reg_read(UC_X86_REG_EDX)
                part = 'header' if site == 0x1b5 else 'final' if site == 0x4f8 else 'block'
                assert ptr == addr('pcx_header' if part == 'header' else 'capture_buffer')
                if part == 'final':
                    assert 0 < n < 4096
                else:
                    assert n == (128 if part == 'header' else 4096)
                writes.append(bytes(u.mem_read(ptr, n)))
                result = n - 1 if part == failure else n
        u.reg_write(UC_X86_REG_EAX, result & 0xffffffff)

    for at in (OPEN, WRITE, CLOSE):
        cpu.mem_write(at, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, file_call, begin=at, end=at)
    cpu.emu_start(pc, STOP, count=2000000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == value for reg, value in seed.items())
    assert cpu.mem_read(PATH, 13) == b'shot%04d.pcx\0' % (sequence % 10000)
    failed = failure in ('open', 'block', 'final')
    assert cpu.reg_read(UC_X86_REG_EAX) == (0xffffffff if failed else 0)
    assert cpu.mem_read(addr('capture_sequence'), 2) == pack('<H', sequence + int(not failed))
    if failure == 'open':
        assert calls == [0x92] and not (writes or events or reads)
        assert cpu.mem_read(addr('pcx_header'), 128) == HEADER
    else:
        header = bytearray(HEADER)
        pack_into('<4H', header, 8, width - 1, height - 1, width, height)
        pack_into('<H', header, 66, width)
        assert writes[0] == header
        body, runs = expected(pixels, width, planar, inverse)
        length = 4096 if failure == 'block' else len(body)
        assert writes[1:] == [body[i:min(i + 4096, length)] for i in range(0, length, 4096)]
        assert calls[:2] == [0x92, 0x1b5] and calls[-1] == (0x3c2 if failed else 0x509)
        assert speaker == 0xb4
        if failure != 'block':
            assert dac == (None if planar else 768)
            assert [v for p, _, v in events if p == 0x61] == [0xb7, 0xb4] * runs
            if planar:
                assert len(reads) == 4 * (runs + len(pixels))
                assert reads[-4:] == [(len(pixels) // 8, k) for k in range(4)]
            else:
                assert len(reads) == len(pixels) + runs and reads[-1] == len(pixels)
    return writes, calls, events, reads


# object, public, public size, and (offset in screencapture, start in public, length)
# The former fragments stay compiled for regression checks only.
CONTROLS = (
    ('capopen', 'capture_open_', 149, ((0xe, 5, 140),)),
    ('pcxhdr', 'capture_header_', 259, (
        (0xa7, 1, 154), (0x143, 157, 100),)),
    ('capset', 'capture_pixel_setup_', 19, ((0x1a7, 0, 19),)),
    ('capset', 'capture_pixel_mode_load_', 6, ((0x1ba, 0, 6),)),
    ('capdim', 'capture_display_dimensions_', 11, ((0x1e5, 0, 11),)),
    ('capgeom', 'capture_legacy_geometry_', 7, ((0x1f8, 0, 7),)),
    ('capscale', 'capture_scale_coordinate_', 4, ((0x1ff, 0, 3),)),
    ('capset', 'capture_pixel_loop_init_', 4, ((0x20a, 0, 4),)),
    ('capread', 'capture_read_pixel_', 15, (
        (0x276, 0, 9), (0x2db, 0, 9),)),
    ('plnmask', 'capture_byte_value_', 7, ((0x361, 0, 6),)),
    ('capfull', 'capture_write_full_buffer_', 19, (
        (0x3a2, 0, 19), (0x3e8, 0, 19), (0x41a, 0, 19), (0x466, 0, 19), (0x4c0, 0, 19),)),
    ('capdone', 'capture_flush_complete_', 16, (
        (0x3b5, 0, 7), (0x3fb, 0, 7), (0x42d, 0, 7), (0x479, 0, 7), (0x4d3, 0, 7),)),
    ('capflush', 'capture_flush_', 47, (
        (0x3c2, 27, 10), (0x4e9, 5, 2), (0x4ed, 9, 5), (0x4f6, 14, 9),)),
    ('capvgas', 'capture_vga_palette_start_', 10, ((0x442, 0, 10),)),
    ('capvga', 'capture_vga_palette_byte_', 16, ((0x44e, 0, 16),)),
    ('capvgan', 'capture_vga_palette_next_', 16, ((0x486, 0, 7),)),
    ('pcxstep', 'capture_planar_palette_', 39, (
        (0x495, 2, 6), (0x49d, 10, 15), (0x4ae, 28, 8),)),
    ('capclose', 'capture_close_', 25, ((0x509, 1, 22),)),
)


def check_controls(build, raw, refs):
    occupied = set()
    count = 0
    for obj, public, size, pieces in CONTROLS:
        blob = (build / (obj + '.obj')).read_bytes()
        for start, lo, n in pieces:
            code, fields = bind_leaf_details(blob, public, DATA_OFFSETS, address=ENTRY + start - lo,
                                             functions=FUNCTION_ADDRESSES)
            assert len(code) == size and 0 <= lo < lo + n <= size
            assert 0 <= start < start + n <= SIZE and code[lo:lo + n] == raw[start:start + n]
            assert {k - lo: v for k, v in fields.items() if lo <= k < lo + n} == {
                k - start: v for k, v in refs.items() if start <= k < start + n}
            occupied.update(range(start, start + n))
            count += 1
    assert count == 33 and len(occupied) == 708
    data = Path(__file__).resolve().parent / 'data'
    evidence = json.loads((data / 'watcom-screencapture-transfer.json').read_bytes())
    for item in evidence['earlier_controls']:
        record = (data.parent.parent / item['evidence']).read_bytes()
        assert text_sha_matches(record, item['sha256'])
        previous = json.loads(record)
        assert text_sha_matches((data.parent.parent / item['source']).read_bytes(), previous['source_sha256'])


def check_plane_boundary(entry, code, restore):
    """Check page-relative and split-screen addressing at every bit position."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x480000)
    cpu.mem_write(entry, code)
    cpu.mem_write(PIXEL_RESTORE, restore)
    cpu.mem_write(addr('pow2long'), pack('<8I', *(1 << i for i in range(8))))
    page = 640 * 7
    cpu.mem_write(addr('pageoffset'), pack('<I', page))
    cpu.mem_write(STACK, pack('<I', STOP))
    saved = {reg: 0xcafe0100 + i for i, reg in enumerate(SAVED + (UC_X86_REG_EDX,))}
    ports, reads = [], []

    def select(u, port, size, value, _):
        ports.append((port, size, value))
        if port == 0x3cf:
            # Set every neighboring bit to the complement of the sampled one.
            u.mem_write(aperture, bytes([bit if color & (1 << value) else 255 ^ bit]))

    def sample(u, access, at, size, value, _):
        reads.append((at, size, len(ports)))

    cpu.hook_add(UC_HOOK_INSN, select, None, 1, 0, UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_MEM_READ, sample, begin=VGA, end=VGA + 0xffff)
    split = 640 * 336
    for mode, height, restart in ((480, 336, True), (480, 335, True),
                                    (480, 337, False), (479, 336, False)):
        cpu.mem_write(addr('qsetmode'), pack('<I', mode))
        cpu.mem_write(addr('ydim16'), pack('<I', height))
        for p in range(split - 8, split + 8):
            aperture = VGA + ((p - split if restart and p >= split else p + page) // 8)
            bit = 0x80 >> (p % 8)
            for color in range(16):
                ports.clear()
                reads.clear()
                for reg, value in saved.items():
                    cpu.reg_write(reg, value)
                cpu.reg_write(UC_X86_REG_EAX, p)
                cpu.reg_write(UC_X86_REG_ESP, STACK)
                cpu.emu_start(entry, STOP, count=128)
                assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
                assert all(cpu.reg_read(reg) == value for reg, value in saved.items())
                assert cpu.reg_read(UC_X86_REG_EAX) == color
                assert ports == [(0x3ce, 1, 4)] + [(0x3cf, 1, i) for i in range(4)]
                assert reads == [(aperture, 1, i + 2) for i in range(4)]


def check(exe, build):
    original = image(exe)
    blob = (build / 'scrncap.obj').read_bytes()
    segments, publics, _, _, fields = parsed_leaf_object(blob)
    prefix = ENTRY - PIXEL
    assert publics == ((1, 0, 'readpixel16_'), (1, prefix, NAME))
    assert len(segments[1]['data']) == prefix + SIZE
    assert len(fields) == 87 and sum(f.relative for f in fields) == 14
    assert sum(f.offset < prefix for f in fields) == 5
    assert [f.offset for f in fields if f.relative and f.offset < prefix] == [0xd1]
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}

    def bind(obj, address=ENTRY, data=DATA_OFFSETS):
        functions = FUNCTION_ADDRESSES | {'readpixel16_': address - prefix}
        return bind_leaf_details(obj, NAME, data, address=address, functions=functions)

    raw, refs = bind(blob)
    assert raw == exe[0x71968:0x71968 + SIZE] and len(refs) == 69
    pointers = read_le_fixups(exe)['pointers']
    verify_leaf_relocations(raw, refs, pointers, ENTRY)
    reader, sites = bind_leaf_details(blob, 'readpixel16_', DATA_OFFSETS, address=PIXEL,
                                      functions=FUNCTION_ADDRESSES)
    assert reader == exe[0x71893:0x71968] and len(sites) == 4
    verify_leaf_relocations(reader, sites, pointers, PIXEL)
    check_controls(build, raw, refs)
    helpers = {}
    for obj, name, entry, size in (
            ('transcol', 'transmaskvline_', PIXEL_RESTORE, 6),
            ('ceilspr', 'ceilspritescan_', RESTORE, 6)):
        start = LEAVES[name][0] - 0x25600
        code, _ = bind_leaf_details((build / (obj + '.obj')).read_bytes(), name, loaded,
                                    address=start, functions=FUNCTION_ADDRESSES)
        part = code[entry - start:]
        assert len(part) == size and part == original[entry:entry + size]
        helpers[entry] = part

    for damaged, found in (
            (mutate_public_byte(blob, NAME, 0x21c), True),
            rewrite_fixup(blob, lambda f: f.offset == prefix + 0x523, lambda f: replace(f, relative=False)),
            rewrite_fixup(blob, lambda f: f.offset == prefix + 0x11, lambda f: replace(f, displacement=4))):
        assert found
        try:
            changed, _ = bind(damaged)
        except ValueError as exc:
            assert 'context fixup records' in str(exc)
        else:
            assert changed != raw

    runs = [(ENTRY, bytes(original[ENTRY:ENTRY + SIZE]), bytes(original[PIXEL:ENTRY]))]
    for pc in (ENTRY, MOVED):
        pixel, _ = bind_leaf_details(blob, 'readpixel16_', loaded, address=pc - prefix,
                                     functions=FUNCTION_ADDRESSES)
        runs.append((pc, bind(blob, pc, loaded)[0], pixel))
        check_plane_boundary(pc - prefix, pixel, helpers[PIXEL_RESTORE])
    full, short = set(), set()
    for count, case in enumerate(scenarios(), 1):
        first = None
        for pc, code, pixel in runs:
            trace = run(code, pc, helpers | {pc - prefix: pixel}, case)
            if first is None:
                first = trace
            assert trace == first, (count, hex(pc))
        (short if case[-1] == 'block' else full).update(set(first[1]) & FULL_WRITES)
    assert full == short == FULL_WRITES
    print(f'PASS: {count} cases on original and two Watcom placements, 73 LE fields, '
          '33 former controls, PCX runs, 2,048 VGA boundary reads, short writes and shared returns')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.build)
