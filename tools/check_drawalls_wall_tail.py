"""Check adjoining-sector scheduling and completion of a wall bunch scan."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

FRAME, START, NEXT_WALL, FINISH = STACK - 0x74, 0x47428, 0x46336, 0x47516
SCANSECTOR = 0x44bd6
WALL = DS + 0x231100
HITS, SECTORS_SCANNED, MASKS, TOP, BOTTOM, NEXT_SCAN = (
    DS + x for x in (0x289134, 0x1ecd20, 0x14029, 0x19e6e0, 0x1a7ce0, 0x1d8560)
)
OCCLUDERS, USED, ORDER, TYPES = (DS + x for x in (0x140b1, 0x28914e, 0x1d5560, 0x1db5e0))
LEFT, RIGHT, SCAN, SAVED_COUNT, SAVED_USED = 3, 8, 11, 5, 19


def check(memory, hits, neighbor, visited, blocking, open_column, successor):
    frame = bytearray(b'\xa7' * 0x74)
    for offset, value in ((0x10, SAVED_USED), (0x14, SAVED_COUNT), (0x20, neighbor),
                          (0x30, LEFT), (0x3c, WALL), (0x40, SCAN)):
        pack_into('<i', frame, offset, value)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(FRAME, bytes(frame))
    for addr, fmt, value in (
        (WALL + 14, '<h', 32 if blocking else 0),
        (HITS, '<h', hits), (SECTORS_SCANNED + (neighbor >> 3), '<B', (1 << (neighbor & 7)) if visited else 0),
        (OCCLUDERS, '<i', 17), (USED, '<h', 28), (ORDER + 4 * SAVED_COUNT, '<i', -1),
        (TYPES + SAVED_COUNT, '<B', 0xa1), (NEXT_SCAN + 2 * SCAN, '<h', successor)
    ):
        cpu.mem_write(addr, pack(fmt, value))
    cpu.mem_write(MASKS, bytes(1 << index for index in range(8)))
    for col in range(LEFT, RIGHT + 1):
        cpu.mem_write(TOP + 2 * col, pack('<h', 23))
        cpu.mem_write(BOTTOM + 2 * col, pack('<h', 29 if col == open_column else 23))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EBP, RIGHT)
    calls = []

    def scan(emu, _pc, _size, _data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((emu.reg_read(UC_X86_REG_EAX), ret))
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, scan, begin=SCANSECTOR, end=SCANSECTOR)
    stop = FINISH if hits < 0 or successor < 0 else NEXT_WALL
    cpu.emu_start(START, stop, count=210)
    if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (stop, FRAME):
        raise AssertionError('Wrong wall bunch continuation')
    passes = hits >= 0 and neighbor >= 0 and not visited and not blocking
    expected_calls = []
    if passes and LEFT <= open_column <= RIGHT:
        expected_calls.append((neighbor, 0x4749b if open_column == RIGHT else 0x474bf))
    if expected_calls != calls:
        raise AssertionError(f'Unexpected adjoining sector calls {calls!r}')
    if hits >= 0:
        pack_into('<i', frame, 0x40, successor)
    if cpu.mem_read(FRAME, len(frame)) != frame:
        raise AssertionError('Wrong wall scan frame after advancing')
    restore = passes and not expected_calls
    for addr, fmt, value in ((OCCLUDERS, '<i', SAVED_COUNT + 1 if restore else 17),
                             (USED, '<h', SAVED_USED if restore else 28),
                             (ORDER + 4 * SAVED_COUNT, '<i', SCAN if restore else -1),
                             (TYPES + SAVED_COUNT, '<B', 0 if restore else 0xa1)):
        data = pack(fmt, value)
        if cpu.mem_read(addr, len(data)) != data:
            raise AssertionError('Wrong wall bunch occlusion accounting')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((-1, 11, False, False, RIGHT, 28), (0, -1, False, False, RIGHT, 28),
             (42, 17, True, False, RIGHT, 28), (42, 17, False, True, RIGHT, -1),
             (42, 17, False, False, RIGHT, 28), (42, 17, False, False, LEFT + 2, -1),
             (42, 17, False, False, -1, 28))
    for case in cases:
        check(memory, *case)
    mutations = ((0x47431, 0x8d, 0), (0x4745a, 0x84, 2), (0x4748f, 0x7c, 4),
                 (0x474c8, 0x74, 6))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated wall bunch tail at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
