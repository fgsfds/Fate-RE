"""Check exact brightness bytes/LE and modeled VGA DAC output and EGA shades."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_INSN
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
    UC_X86_REG_ESP, UC_X86_REG_EIP,
)
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

SYMBOL = 'setbrightness_'
ENTRY, STACK, STOP = 0x59bee, 0x3ff000, 0x3fff00
TAIL = FUNCTION_ADDRESSES['finish_rgb_brightness_']
RGB, SHADES = 0x3a0010, 0x3b0010
DATA = {name: DS + DATA_OFFSETS['_' + name] for name in
        ('current_brightness', 'brightness_video_mode', 'brightness_table', 'palookup')}
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
TABLE = bytes((row * 7 + column * 3 + 19) & 255 for row in range(16) for column in range(64))
COLORS = bytes((i * 17 + i // 3 * 4) & 63 for i in range(768))


def exercise(code, epilogue, level, mode):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(ENTRY, code)
    cpu.mem_write(TAIL, epilogue)
    cpu.mem_write(DATA['brightness_table'] - 4, b'left' + TABLE + b'edge')
    cpu.mem_write(RGB - 4, b'left' + COLORS + b'edge')
    cpu.mem_write(SHADES - 4, b'left' + b'\xa5' * 8192 + b'edge')
    cpu.mem_write(DATA['palookup'], pack('<I', SHADES))
    cpu.mem_write(DATA['current_brightness'], pack('<I', 0xdeadbeef))
    cpu.mem_write(DATA['brightness_video_mode'], pack('<I', mode))
    events = []

    def out(_cpu, port, size, value, _data):
        events.append((port, size, value))

    cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, UC_X86_INS_OUT)
    for index, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0xaabb0000 + index)
    cpu.reg_write(UC_X86_REG_EAX, level & 0xffffffff)
    cpu.reg_write(UC_X86_REG_EDX, RGB)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK - 128, b'\x93' * 128)
    cpu.mem_write(STACK, pack('<I', STOP) + b'edge')
    cpu.emu_start(ENTRY, STOP, count=1000000)
    brightness = min(level & 255, 15)
    expected = [(0x3c8, 1, 0)]
    shades = bytearray(b'\xa5' * 8192)
    if mode == 7:
        for row in range(16):
            for column in range(16):
                expected.extend(((0x3c9, 1, TABLE[brightness * 64 + column * 4]),
                                 (0x3c9, 1, 0),
                                 (0x3c9, 1, TABLE[brightness * 64 + row * 4])))
        for color in range(256):
            intensity = sum(COLORS[color * 3:color * 3 + 3]) >> 1
            for shade in range(32):
                shades[shade * 256 + color] = min(((31 - shade) * intensity) >> 7, 15)
    else:
        expected.extend((0x3c9, 1, TABLE[brightness * 64 + channel]) for channel in COLORS)
    assert events == expected, (level, mode, events[:4], expected[:4])
    assert cpu.mem_read(DATA['current_brightness'], 4) == pack('<I', brightness)
    assert cpu.mem_read(DATA['brightness_video_mode'], 4) == pack('<I', mode)
    assert cpu.mem_read(DATA['palookup'], 4) == pack('<I', SHADES)
    assert cpu.mem_read(DATA['brightness_table'] - 4, 1032) == b'left' + TABLE + b'edge'
    assert cpu.mem_read(RGB - 4, 776) == b'left' + COLORS + b'edge'
    assert cpu.mem_read(SHADES - 4, 8200) == b'left' + shades + b'edge'
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(cpu.reg_read(reg) == 0xaabb0000 + index for index, reg in enumerate(SAVED))
    assert cpu.mem_read(STACK + 4, 4) == b'edge'
    assert cpu.mem_read(STACK - 128, 96) == b'\x93' * 96


def check(executable, obj):
    assert all(set(COLORS[channel::3]) == set(range(64)) for channel in range(3))
    raw, size = LEAVES[SYMBOL]
    assert raw - 0x25600 == ENTRY
    code, refs = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    loaded, _ = bind_leaf_details(obj, SYMBOL,
        {name: DS + offset for name, offset in DATA_OFFSETS.items()},
        address=ENTRY, functions=FUNCTION_ADDRESSES)
    mapped = image(executable)
    epilogue = bytes(mapped[TAIL:TAIL + 9])
    assert epilogue == bytes.fromhex('83c4045d5f5e595bc3')
    levels = tuple(range(16)) + (16, 255, 256, 257, -1, -256, 0x80000000, 0x7fffffff)
    cases = [(level, mode) for mode in (0, 7, 13) for level in levels]
    for case in cases:
        for body in (bytes(mapped[ENTRY:ENTRY + size]), loaded):
            exercise(body, epilogue, *case)
    return size, len(refs), len(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    size, refs, cases = check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {size} exact bytes, {refs} typed LE relocations, {cases} original and {cases} restored brightness/DAC cases')
