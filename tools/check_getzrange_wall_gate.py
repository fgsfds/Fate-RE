"""Exercise getzrange wall-box clipping, facing and collision masks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

FRAME, START, REJECT, ACCEPT, EDIT = STACK - 0xd4, 0x5641e, 0x566ec, 0x56553, 0x565a0
WALL_BASE, SECTOR_BASE, EDIT_MODE = (DS + x for x in (0x2310a0, 0x27c3a0, 0x14185))
FIRST, SECOND, NEIGHBOR = 13, 29, 31


def check(memory, first, second, clip, flags, editor, accepted):
    frame = bytearray(b'\xa7' * 0xb0)
    for offset, value in ((4, 0), (8, 0), (0x4c, -100), (0x50, 100), (0x54, 100), (0x58, -100),
                          (0x74, NEIGHBOR)):
        pack_into('<i', frame, offset, value)
    frame[0xac] = clip
    wall = bytearray(32)
    pack_into('<ii', wall, 0, *first)
    pack_into('<h', wall, 8, SECOND)
    pack_into('<h', wall, 14, flags)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(WALL_BASE + 32 * FIRST, bytes(wall))
    cpu.mem_write(WALL_BASE + 32 * SECOND, pack('<ii', *second))
    cpu.mem_write(EDIT_MODE, pack('<h', editor))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, WALL_BASE + 32 * FIRST)
    expected_stop = (EDIT if editor else ACCEPT) if accepted else REJECT
    observed = []

    def stop(emu, address, _size, _data):
        observed.append(address)
        emu.emu_stop()

    for target in (REJECT, ACCEPT, EDIT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=target, end=target)
    cpu.emu_start(START, 0, count=140)
    if observed != [expected_stop] or cpu.reg_read(UC_X86_REG_EIP) != expected_stop:
        raise AssertionError(f'Unexpected getzrange wall gate targets {observed!r}')
    if cpu.reg_read(UC_X86_REG_ESP) != FRAME:
        raise AssertionError('Wall gate changed the stack')
    if unpack('<i', cpu.mem_read(FRAME + 0x70, 4))[0] != first[0]:
        raise AssertionError('Wrong first wall X sample')
    if accepted:
        if cpu.reg_read(UC_X86_REG_EAX) != SECTOR_BASE + 40 * NEIGHBOR:
            raise AssertionError('Wrong neighboring sector address')
        if unpack('<i', cpu.mem_read(FRAME + 0x40, 4))[0] != NEIGHBOR:
            raise AssertionError('Wrong neighboring sector index')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    inside = ((-160, -20), (160, -20))
    cases = (
        ((-190, -30), (-150, 8), 0, 0, 0, False), ((130, -10), (170, 20), 0, 0, 0, False),
        ((-120, -115), (130, -170), 0, 0, 0, False), ((-120, 160), (130, 170), 0, 0, 0, False),
        (*inside[::-1], 0, 0, 0, False), ((130, 80), (80, 130), 0, 0, 0, False),
        (*inside, 0, 1, 0, False), (*inside, 1, 64, 0, False),
        (*inside, 2, 65, 1, True), (*inside, 0, 64, 0, True),
    )
    for case in cases:
        check(memory, *case)
    mutations = ((0x56440, 0x8d, 9), (0x564a8, 0x8d, 9), (0x564ef, 0x8c, 9),
                 (0x56505, 0, 6), (0x56529, 0x84, 7))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated wall gate at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
