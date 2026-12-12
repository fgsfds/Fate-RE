"""Check registered-sector lookup, the dispatch frame and the common exit."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EIP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)


ENTRY, DISPATCH, CLEANUP = 0x28710, 0x287bd, 0x2930d
STACK, STOP = 0x3ff000, 0x3fff00
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CASES = ((0, (), 16), (1, (3, 5), 16), (0, (7,), 16),
         (2, (2, 6, 7), -3), (3, (5, 7, 7), 22))


def run_case(m, board, ids, kind):
    m.mem_write(DS + 0x7f87e, pack('<b', board))
    m.mem_write(DS + 0x7aa3c + board * 2, pack('<h', len(ids)))
    sector = DS + 0x27c3a0 + 40 * 7
    m.mem_write(sector, pack('<hh', 320, 9))
    m.mem_write(sector + 34, pack('<hH', kind, 0xab34))
    for i, value in enumerate(ids, 1):
        m.mem_write(DS + 0x7639c + board * 128 + i * 4, pack('<h', value))
        m.mem_write(DS + 0x7499c + board * 256 + i * 8, pack('<ii', -9000 - i, 8000 + i))
    m.mem_write(STACK, pack('<I', STOP))
    m.reg_write(UC_X86_REG_ESP, STACK)
    m.reg_write(UC_X86_REG_EAX, 7)
    for i, reg in enumerate(SAVED):
        m.reg_write(reg, 0x123400 + i)
    m.emu_start(ENTRY, DISPATCH if 7 in ids else STOP, count=500)
    if 7 in ids:
        index = ids.index(7) + 1
        assert m.reg_read(UC_X86_REG_EIP) == DISPATCH
        assert m.reg_read(UC_X86_REG_ESP) == STACK - 80
        frame = unpack('<14i', m.mem_read(STACK - 80, 56))
        assert frame[0] == 7 and frame[2:4] == (8000 + index, -9000 - index)
        assert frame[10:] == (329, 320, 0x34, index)
        assert m.reg_read(UC_X86_REG_EDI) == kind & 0xffffffff
        assert m.reg_read(UC_X86_REG_EBX) == index
        assert m.reg_read(UC_X86_REG_EAX) == 8000 + index
        assert m.reg_read(UC_X86_REG_EDX) == board * 256 + index * 8
        assert m.reg_read(UC_X86_REG_ESI) == 329
        # The tag handlers are outside the restored prefix.
        m.emu_start(CLEANUP, STOP, count=12)
    assert m.reg_read(UC_X86_REG_EIP) == STOP
    assert m.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert all(m.reg_read(reg) == 0x123400 + i for i, reg in enumerate(SAVED))


def check(executable, obj, tail):
    original = image(executable)
    symbol = 'activate_sector_'
    raw, size = LEAVES[symbol]
    assert ENTRY + size == DISPATCH
    code, bindings = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, bindings, read_le_fixups(executable)['pointers'], ENTRY)
    assert len(tail) == 2906 and tail == executable[raw + size:raw + size + len(tail)]
    data = {name: DS + addr for name, addr in DATA_OFFSETS.items()}
    restored, _ = bind_leaf_details(obj, symbol, data, address=ENTRY, functions=FUNCTION_ADDRESSES)
    for source in (original[ENTRY:DISPATCH], restored):
        for case in CASES:
            machine = Uc(UC_ARCH_X86, UC_MODE_32)
            machine.mem_map(0x10000, 0x3f0000)
            machine.mem_write(0x10000, original[0x10000:])
            machine.mem_write(ENTRY, source)
            run_case(machine, *case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'obj', 'tail'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.obj.read_bytes(), args.tail.read_bytes())
    print(f'PASS: {len(CASES)} activation lookups per image')
