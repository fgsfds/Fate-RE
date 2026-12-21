"""Compare complete route records from all 25 board path initializers."""
import argparse
from pathlib import Path
from struct import Struct, pack, unpack_from

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, SPRITE_PATH_BOARDS, bind_leaf_details

STACK, STOP, OUTPUT = 0x210800, 0x210f00, 0x200000
RECORD = Struct('<IIIhii')
COUNT = (9,) * 15 + (15, 9, 24, 15, 9, 16, 11, 9, 9, 11)
NAV = DS + DATA_OFFSETS['_board_path_data']
SECTORS = DS + DATA_OFFSETS['_board_path_sectors']


def run(entry, code, count):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x10000)
    cpu.mem_map(STACK & ~0xfff, 0x1000)
    cpu.mem_map(OUTPUT, 0x1000)
    cpu.mem_write(entry, code)
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.mem_write(OUTPUT, b'\xa5' * 0x1000)
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, OUTPUT + 4)
    cpu.reg_write(r.UC_X86_REG_EDX, OUTPUT + 8)
    cpu.reg_write(r.UC_X86_REG_EBX, OUTPUT + 12)
    cpu.reg_write(r.UC_X86_REG_ECX, OUTPUT + 16)
    cpu.emu_start(entry, STOP, count=400)
    if cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4:
        raise ValueError('Unexpected return from board path initializer')
    output = bytes(cpu.mem_read(OUTPUT, 0x1000))
    end = 16 + count * RECORD.size
    if output[:4] != b'\xa5' * 4 or output[6:8] != b'\xa5' * 2 or output[end:] != b'\xa5' * (4096 - end):
        raise ValueError('Write outside path initializer results')
    last, descriptors, bounds = unpack_from('<hxxII', output, 4)
    if last != count - 1 or not NAV <= bounds < descriptors < NAV + 56008:
        raise ValueError('Unexpected board limits or zone data')
    for points, sectors, hops, width, ceiling, floor in RECORD.iter_unpack(output[16:end]):
        if not (0 < width and NAV <= points < hops and hops + width * width <= NAV + 56008
                and SECTORS <= sectors and sectors + width * 2 <= SECTORS + 0x10f2):
            raise ValueError('Path record outside navigation data or sector workspace')
    return output[:end]


def check(executable, build):
    original = image(executable)
    offsets = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    for board, (name, count) in enumerate(zip(SPRITE_PATH_BOARDS, COUNT, strict=True), 1):
        entry = FUNCTION_ADDRESSES[name]
        size = LEAVES[name][1]
        code, _ = bind_leaf_details((build / f'path{board:02}.obj').read_bytes(), name, offsets,
                                    address=entry)
        expected = run(entry, original[entry:entry + size], count)
        if run(entry, code, count) != expected:
            raise ValueError(f'Board {board} path initializer differs')
    return sum(COUNT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} route records on {len(COUNT)} boards')
