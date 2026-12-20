"""Exercise the viewport calculations while modeling angle and aspect calls."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE, STACK, STOP = 0x56f0a, 384, 0x3ff000, 0x3fff00
ANGLE, ASPECT = 0x56e8f, 0x5708a
BOUNDS = (0x286b9c, 0x286b94, 0x286b98, 0x286b90)
SCALED = (0x286b10, 0x286b1c, 0x286b0c, 0x286b18)
UPPER, LOWER = 0x1f13a0, 0x1f8020
ARGS = (x86.UC_X86_REG_EAX, x86.UC_X86_REG_EDX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX)
SAVED = (x86.UC_X86_REG_ESI, x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)
CASES = (
    (320, 200, 320, (0, 0, 319, 199)),
    (640, 480, 320, (13, 7, 615, 419)),
    (640, 480, 603, (17, 0, 619, 479)),
    (320, 240, 317, (317, 239, 319, 239)),
    (320, 200, 3, (317, 199, 319, 199)),
    (400, 240, 320, (19, 1, 338, 219)),
    (320, 200, 8, (0, 27, 7, 110)),
)


def exercise(body, screen_x, screen_y, old_width, bounds, planar):
    left, top, right, bottom = bounds
    width = right - left + 1
    pitch = screen_x // 4 + 8 if planar else screen_x + 8
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ENTRY, body)
    for address in (ANGLE, ASPECT):
        cpu.mem_write(address, b'\xc3')
    for where, value in ((0x287e90, screen_x), (0x287e8c, screen_y),
                         (0x140b5, old_width), (0x286b64, pitch)):
        cpu.mem_write(DS + where, pack('<i', value))
    cpu.mem_write(DS + 0x14003, bytes([planar]))
    for where in (UPPER, LOWER):
        cpu.mem_write(DS + where - 2, b'\xa5' * (screen_x * 2 + 4))
    for reg, value in zip(ARGS, bounds):
        cpu.reg_write(reg, value)
    for reg in SAVED:
        cpu.reg_write(reg, 0xdead0000 + reg)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP))
    calls = []

    def record(machine, addr, _size, _data):
        if addr in (ANGLE, ASPECT):
            calls.append((addr, machine.reg_read(x86.UC_X86_REG_EAX)))
            machine.reg_write(x86.UC_X86_REG_EAX, 0xaaaa5555)

    cpu.hook_add(UC_HOOK_CODE, record)
    cpu.emu_start(ENTRY, STOP, count=20000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0xdead0000 + reg for reg in SAVED)
    expected_calls = [(ANGLE, width)] if width != old_width else []
    expected_calls.append((ASPECT, (screen_y * 320 << 16) // (screen_x * 200)))
    assert calls == expected_calls
    expected = dict(zip(BOUNDS, bounds))
    expected.update(zip(SCALED, (left << 12, top << 12, (right + 1) << 12, (bottom + 1) << 12)))
    expected.update({0x140b5: width, 0x286b08: width // 2, 0x286af4: bottom - top + 1,
                     0x286b04: (1 << 32) // width, 0x286ae8: left + top * pitch * (4 if planar else 1)})
    for where, value in expected.items():
        assert cpu.mem_read(DS + where, 4) == pack('<i', value), hex(where)
    for where, inside, outside in ((UPPER, top, 1), (LOWER, bottom + 1, 0)):
        columns = [inside if left <= i <= right else outside for i in range(screen_x)]
        guarded = b'\xa5\xa5' + pack(f'<{screen_x}h', *columns) + b'\xa5\xa5'
        assert cpu.mem_read(DS + where - 2, len(guarded)) == guarded


def aspect_case(body, epilogue, width, height, value, unchanged):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ASPECT, body)
    cpu.mem_write(0x4abbf, epilogue)
    reciprocal = (1 << 32) // value
    center = 3 * height // 2
    slopes, factors = 0x380000, 0x390000
    for where, number in ((0x140b5, width), (0x287e8c, height), (0x286ae0, center),
                          (0x286ac4, slopes), (0x286aec, factors),
                          (0x286bac, reciprocal if unchanged else 0)):
        cpu.mem_write(DS + where, pack('<i', number))
    count = height * 3
    for start in (slopes, factors):
        cpu.mem_write(start - 4, b'\x55' * (count * 4 + 8))
    saved = SAVED + ARGS[1:]
    for reg in saved:
        cpu.reg_write(reg, 0x43210000 + reg)
    cpu.reg_write(x86.UC_X86_REG_EAX, value)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.emu_start(ASPECT, STOP, count=60000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0x43210000 + reg for reg in saved)
    for where, number in ((0x287e7c, value), (0x286bac, reciprocal),
                          (0x286b00, width * value // 320), (0x286b14, 320 * reciprocal // width)):
        assert cpu.mem_read(DS + where, 4) == pack('<i', number)
    expected = {addr: [0x55555555] * (count + 2) for addr in (slopes, factors)}
    if not unchanged:
        for row in range(count):
            delta = row - (center - 1)
            if delta:
                # IDIV truncates toward zero for rows above the horizon.
                magnitude = (1 << 28) // abs(delta)
                expected[slopes][row+1] = magnitude if delta > 0 else -magnitude
            else:
                magnitude = 1 << 29
            expected[factors][row+1] = (magnitude << 16) // (320 * reciprocal)
    for addr, words in expected.items():
        assert cpu.mem_read(addr - 4, len(words) * 4) == pack(f'<{len(words)}i', *words)


def check_aspect(exe, obj):
    def bind(values):
        return bind_leaf_details(obj, 'setaspect_', values, address=ASPECT, functions=FUNCTION_ADDRESSES)

    raw, bindings = bind(DATA_OFFSETS)
    assert len(raw) == 247 and raw == exe[ASPECT+0x25600:ASPECT+0x25600+247]
    verify_leaf_relocations(raw, bindings, read_le_fixups(exe)['pointers'], ASPECT)
    loaded, _ = bind({key: value + DS for key, value in DATA_OFFSETS.items()})
    original = image(exe)
    for code in (original[ASPECT:ASPECT+247], loaded):
        for width, height, value in ((320, 200, 65536), (603, 480, 78643), (317, 201, 52428)):
            for unchanged in (True, False):
                aspect_case(code, original[0x4abbf:0x4abbf+6], width, height, value, unchanged)
    print(f'PASS: 247 bytes, {len(bindings)} LE sites, 6 original and restored aspect cases')


def check(exe, obj):
    def bind(values):
        return bind_leaf_details(obj, 'setview_', values, address=ENTRY, functions=FUNCTION_ADDRESSES)

    raw, bindings = bind(DATA_OFFSETS)
    assert len(raw) == SIZE and raw == exe[ENTRY+0x25600:ENTRY+0x25600+SIZE]
    verify_leaf_relocations(raw, bindings, read_le_fixups(exe)['pointers'], ENTRY)
    loaded, _ = bind({key: value + DS for key, value in DATA_OFFSETS.items()})
    for code in (image(exe)[ENTRY:ENTRY+SIZE], loaded):
        for case in CASES:
            for planar in (0, 1):
                exercise(code, *case, planar)
    print(f'PASS: {SIZE} bytes, {len(bindings)} LE sites, {2*len(CASES)} original and restored viewports')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('obj', type=Path)
    args = parser.parse_args()
    exe, obj = args.exe.read_bytes(), args.obj.read_bytes()
    check(exe, obj)
    check_aspect(exe, obj)
