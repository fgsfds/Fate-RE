"""Exercise the six Build video backends, sprite queue and shared frame return."""
import argparse
from dataclasses import replace
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_WRITE
from unicorn import x86_const as reg

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

VGA, BUFFER, STACK = 0xa0000, 0x360000, 0x3f0000
SAVED = (reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX, reg.UC_X86_REG_EDX,
         reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)
PIXELS = bytes(range(256)) * 512
TAIL = 510
PAGES = (1, 0, 2, 3, 128, 129, 130, 255)
FIELDS = '<iiihhbBBBiiii'


def address(field):
    return DS + DATA_OFFSETS['_' + field]


def cases():
    for width in (8, 16, 24, 32):
        yield dict(backend=0, width=width)
    for count in (2, 3):
        for page in (VGA, 0xac000):
            yield dict(backend=0, chain=count, chainplace=page)
    for saved in (0, 1):
        for area in (79, 80, 81):
            for page in (0, 2):
                yield dict(backend=1, original=saved, area=area, page=page)
    yield dict(backend=2)
    for backend in (3, 4, 5, 6, 255):
        for page in (0, 1, 2, 3):
            yield dict(backend=backend, page=page)
    for option in (2, 6):
        for eye in (0, 1):
            yield dict(stereo=option, eye=eye)
    for mode in (0, 199, 201, 349, 350, 351, 480, 481):
        for clock in (99, 107, 108):
            yield dict(mode=mode, clock=clock)
    yield dict(backend=6, empty=True)
    yield dict(backend=6, clock=0, last=0x7ffffffe)


def run(code, start, seen, *, mode=200, backend=0, width=16, chain=0, chainplace=VGA,
        original=0, area=80, page=1, stereo=0, eye=0, clock=107, last=100, empty=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(start, code)
    cpu.mem_write(BUFFER, PIXELS)
    cpu.mem_write(VGA, b'\x5a' * 65536)

    def put(name, value):
        cpu.mem_write(address(name), pack('<I', value))

    def get(name):
        return unpack('<I', cpu.mem_read(address(name), 4))[0]

    queue = [] if empty else list(PAGES)
    fields = dict(qsetmode=mode, stereofps=bool(stereo), ooption0=stereo, stereopage=eye,
                  stereopixelwidth=1, screen=BUFFER, permtail=TAIL,
                  permhead=(TAIL + len(queue)) & 511, numpages=3, page=page,
                  chainplace=chainplace, chainsiz=0x4000, chainnumpages=chain,
                  frameplace=BUFFER, xdim=width, ydim=4, origbuffermode=original,
                  buffermode=7, transarea=area, totalarea=640, totalclock=clock, lastageclock=last,
                  numframes=0xffffffff, beforedrawrooms=0, pageoffset=0x8000)
    for name, value in fields.items():
        put(name, value)
    cpu.mem_write(address('video_backend'), bytes([backend]))
    cpu.mem_write(address('chainstat'), bytes([bool(chain)]))
    sprites = []
    for i, pages in enumerate(queue):
        row = (100 + i, -22, 300, -12, -75, -37, 201, 133, pages, -1, -2, 317, 199)
        cpu.mem_write(address('permfifo') + 36 * ((TAIL + i) & 511), pack(FIELDS, *row))
        sprites.append(tuple(x & 0xffffffff for x in row[:8] + row[9:]))

    stack_values = [0xa0030000 + i for i in range(len(SAVED))]
    for r, value in zip(SAVED, stack_values):
        cpu.reg_write(r, value)
    cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
    calls, ports, reads = [], [], []
    planes = {mask: bytearray() for mask in (1, 2, 4, 8)}

    def output(uc, port, size, value, _):
        ports.append((port, size, value))

    def retrace(uc, port, size, _):
        assert (port, size) == (0x3da, 1)
        reads.append(port)
        return (8, 0, 0, 8)[(len(reads) - 1) % 4]

    def plane(uc, access, location, size, value, _):
        assert ports[-1][:2] == (0x3c5, 1), ports
        row = planes[ports[-1][2]]
        assert location == VGA + len(row) and size == 4
        row.extend(pack('<I', value))

    def invoke(uc, pc, size, name):
        sp = uc.reg_read(reg.UC_X86_REG_ESP)
        args = tuple(uc.reg_read(r) for r in ARGS)
        if name == 'draw_rotated_sprite':
            args += unpack('<8I', uc.mem_read(sp + 4, 32))
        else:
            args = args[:{'stereoblit': 2, 'present_regions': 1, 'select_vesa_draw_page': 1}.get(name, 0)]
        calls.append((name, *args))
        # Watcom preserves non-argument registers. The planar loop keeps DX live.
        for r in ARGS[:len(args)]:
            uc.reg_write(r, 0xdeadbeef)

    for name in ('stereoblit', 'draw_rotated_sprite', 'faketimerhandler',
                 'present_regions', 'select_vesa_draw_page', 'agecache'):
        dest = FUNCTION_ADDRESSES[name + '_']
        # Mock returns respect the Watcom callee-pop convention.
        cpu.mem_write(dest, b'\xc2\x20\x00' if name == 'draw_rotated_sprite' else b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, invoke, name, dest, dest)
    cpu.hook_add(UC_HOOK_INSN, output, None, 1, 0, reg.UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_INSN, retrace, None, 1, 0, reg.UC_X86_INS_IN)
    if mode == 200 and not stereo and not backend and not chain:
        cpu.hook_add(UC_HOOK_MEM_WRITE, plane, None, VGA, VGA + 65535)
    cpu.hook_add(UC_HOOK_CODE, lambda uc, pc, size, _: seen.add(pc), None, start + 24, start + len(code) - 1)
    end = FUNCTION_ADDRESSES['finish_page_']
    cpu.emu_start(start + 24, end, count=160000)
    assert cpu.reg_read(reg.UC_X86_REG_EIP) == end
    assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK - 24
    assert unpack('<6I', cpu.mem_read(STACK - 24, 24)) == tuple(reversed(stack_values))

    expected, writes = [], []
    waits = 0
    if mode == 200 and stereo:
        if stereo == 6:
            expected.append(('stereoblit', eye, BUFFER))
        elif not eye:
            for pos in range(0, 64000, 4):
                left = int.from_bytes(PIXELS[pos+1:pos+5], 'little')
                right = int.from_bytes(PIXELS[65536+pos:65540+pos], 'little')
                assert cpu.mem_read(VGA + pos, 4) == pack('<I', (left + (right << 4)) & 0xffffffff)
        fields['stereopage'] ^= 1
    elif mode == 200:
        for sprite, n in zip(sprites, queue):
            if not n & 128 and n not in (0, 3):
                expected.append(('draw_rotated_sprite', *sprite))
        if backend == 0 and chain:
            writes.append((0x3d4, 2, 12 + (chainplace & 0xff00)))
            fields['chainplace'] = VGA if chainplace + 0x8000 >= 0xb0000 else chainplace + 0x4000
            if chain == 2:
                waits += 1
                expected.append(('faketimerhandler',))
        elif backend == 0:
            writes.append((0x3c4, 1, 2))
            for _ in range(2):
                writes.extend((0x3c5, 1, mask) for mask in planes)
                expected.append(('faketimerhandler',))
            for i, row in enumerate(planes.values()):
                assert row == PIXELS[i:width * 4:4]
        elif backend == 1:
            if not original:
                fields.update(buffermode=int(8 * area > 640), totalarea=0, transarea=0)
            fields['page'] = (page + 1) % 3
            expected += [('present_regions', page), ('select_vesa_draw_page', fields['page'])]
        elif backend == 2:
            assert cpu.mem_read(VGA, 64000) == PIXELS[:64000]
        elif backend in (3, 4, 5):
            fields['page'] = new = (page + 1) & 3
            writes.append((0x3d4, 2, 12 + (page << 14)))
            writes.append({3: (0x3cd, 1, new * 17), 4: (0x3ce, 2, 9 + (new << 12)),
                           5: (0x3d4, 2, 0x35 + (new << 8))}[backend])
        for i, n in enumerate(queue):
            if n >= 130:
                expected.append(('draw_rotated_sprite', *sprites[i]))
            if n & 127:
                queue[i] -= 1
            if not queue[i] & 127 and fields['permtail'] == (TAIL + i) & 511:
                fields['permtail'] = (fields['permtail'] + 1) & 511
    elif mode in (350, 480):
        writes.append((0x3d4, 2, 12 + ((fields['pageoffset'] >> 11) << 8)))
        waits += 1
        fields['pageoffset'] = (225280 if mode == 350 else 399360) - fields['pageoffset']
    expected.append(('faketimerhandler',))
    if clock >= last + 8 or clock < last:
        fields['lastageclock'] = clock
        expected.append(('agecache',))
    fields.update(numframes=0, beforedrawrooms=1)
    assert ports == writes and len(reads) == waits * 4, (ports, reads)
    assert calls == expected, (calls, expected)
    for name, value in fields.items():
        assert get(name) == value, (name, get(name), value)
    actual = [cpu.mem_read(address('permfifo') + ((TAIL + i) & 511) * 36 + 19, 1)[0]
              for i in range(len(queue))]
    assert actual == queue
    if not (mode == 200 and ((stereo == 2 and eye == 0) or
                            (not stereo and (backend == 2 or (backend == 0 and not chain))))):
        assert cpu.mem_read(VGA, 65536) == b'\x5a' * 65536


def exercise(start, code):
    seen = set()
    for index, scenario in enumerate(cases(), 1):
        run(code, start, seen, **scenario)
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code[24:], start + 24))
    missing = [hex(pc - start) for pc, _, _, _ in instructions if pc not in seen]
    assert not missing, missing
    print(f'PASS: nextpage at {start + 24:#x}, {index} cases, {len(instructions)} instructions')


def check_generated(module, blob, *, base=None):
    for start in (module.raw - 0x25600 if base is None else base, 0x330000):
        body, data, pointers, calls = module.bind(blob, base=start, loaded=True)
        assert (len(data), len(pointers), len(calls)) == (99, 7, 10)
        assert calls[max(calls)] == FUNCTION_ADDRESSES['finish_page_']
        exercise(start, body)


def boundaries(code):
    decoded = Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0)
    ends = {pc + size for pc, size, _, _ in decoded}
    assert len(code) in ends
    return ends | {0}


def check(executable, build):
    import page_presentation as pages
    from build_watcom100a import page_presentation
    from verify_c_leaf import bind_leaf_details, read_le_fixups, verify_leaf_relocations
    module = page_presentation()
    assert module.raw == pages.BASE + 0x25600 and module.prefix == pages.SIZE
    start = pages.BASE
    exercise(start, image(executable)[start:start + module.prefix + module.instructions])
    raw = executable[module.raw:module.end]
    pointers = read_le_fixups(executable)['pointers']
    target = raw[pages.SIZE:]
    cuts = boundaries(target)
    occupied = set()
    fields = 0
    for unit, (public, size, _) in pages.PUBLICS.items():
        blob = (build / (unit + '.obj')).read_bytes()
        if unit == 'pgreturn':
            # Compare the complete relocated caller with the separate
            # control, including the table dispatch and final jump.
            source, refs = bind_leaf_details(blob, public, DATA_OFFSETS, address=pages.ENTRY,
                                             functions=FUNCTION_ADDRESSES, code_bindings={})
            split = (build / (pages.OWNER + '.obj')).read_bytes()
            control, fields_split = bind_leaf_details(
                split, pages.PUBLICS[pages.OWNER][0], DATA_OFFSETS, address=pages.ENTRY,
                functions=FUNCTION_ADDRESSES, code_bindings={})
            assert (source, refs) == (control, fields_split)
            from check_runtime_copy_interiors import mutate_code
            from verify_c_leaf import parsed_leaf_object
            unbound = parsed_leaf_object(blob)[0][1]['data']
            for site in (406, 1778, 1780, len(unbound)-4):
                try:
                    pages.alignment(mutate_code(blob, site, unbound[site] ^ 1))
                except ValueError:
                    continue
                raise AssertionError('Accepted a changed page return, padding or switch')
            pad = pages.alignment(blob)[0]
            assert pad == executable[module.raw-2:module.raw] == bytes.fromhex('8bc0')
        else:
            context = replace(module, symbol=public, instructions=size)
            check_generated(context, blob, base=start)
            body, _, _, _ = context.bind(blob, base=start)
            source = body[pages.SIZE:]
        edges = boundaries(source)
        if unit == pages.OWNER:
            table, _, slots, _ = pages.bind(blob)
            assert table == raw[:pages.SIZE] and len(slots) == 6
            verify_leaf_relocations(table, slots, pointers, start, code_bindings=slots)
        for symbol, owner, lo, offset, n in pages.placements():
            if owner != unit:
                continue
            address = pages.ENTRY + lo
            codes = {}
            part, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address,
                                           functions=FUNCTION_ADDRESSES, code_bindings=codes)
            assert {lo, lo + n} <= cuts and {offset, offset + n} <= edges, symbol
            assert part == target[lo:lo+n] == source[offset:offset+n], symbol
            verify_leaf_relocations(part, refs, pointers, address, code_bindings=codes)
            fields += len(refs)
            assert occupied.isdisjoint(range(lo, lo+n))
            occupied.update(range(lo, lo+n))
    assert (len(occupied), fields) == (1132, 81)
    print(f'PASS: {len(occupied)} new instruction bytes, {fields} LE fields and 6 table slots')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
