"""Check each planar drawing entry and its shared VGA register writes."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_INSN
from unicorn import x86_const as r

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, LEAVES, bind_leaf_details, verify_leaf_relocations

STACK, STOP = 0x3ff000, 0x3fff00
ACTION = DS + DATA_OFFSETS['_drawing_action']
TABLE = DS + DATA_OFFSETS['_planar_action_bits']
ENTRIES = {
    'begin_planar_drawing_': 0x0205,
    'begin_interleaved_planar_drawing_': 0x1205,
    'end_planar_drawing_': 0x0005,
    'end_interleaved_planar_drawing_': 0x1005,
}
SAVED = (r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX,
         r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)


def run(cpu, entry, action, expected):
    writes = []
    def out(machine, port, width, value, _):
        writes.append((port, width, value))

    cpu.mem_write(ACTION, pack('<H', action))
    cpu.mem_write(STACK, pack('<I', STOP))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, 0xdeadbeef)
    for i, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0xa5500100 + i)
    hook = cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, r.UC_X86_INS_OUT)
    try:
        cpu.emu_start(entry, STOP, count=32)
    finally:
        cpu.hook_del(hook)
    if cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4:
        raise ValueError('Planar controller routine did not return normally')
    if any(cpu.reg_read(reg) != 0xa5500100 + i for i, reg in enumerate(SAVED)):
        raise ValueError('Planar controller routine clobbered a saved register')
    if writes != [(0x3ce, 2, word) for word in expected]:
        raise ValueError(f'Unexpected VGA sequence at {entry:#x} for action {action}: {writes}')


def check(executable, obj):
    loaded = image(executable)
    pointers = read_le_fixups(executable)['pointers']
    offsets = {name: DS + off for name, off in DATA_OFFSETS.items()}
    restored = {}
    for name in ENTRIES:
        raw, size = LEAVES[name]
        entry = raw - 0x25600
        code, bindings = bind_leaf_details(obj, name, DATA_OFFSETS, address=entry)
        verify_leaf_relocations(code, bindings, pointers, entry)
        if code != executable[raw:raw + size]:
            raise ValueError(f'{name} differs from the reference')
        restored[entry], _ = bind_leaf_details(obj, name, offsets, address=entry)

    # Both interleaved entries jump into their ordinary counterparts.
    # Install all four at once so those jumps stay inside the replacement.
    cases = 0
    for patches in ({}, restored):
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0x10000, 0x3f0000)
        cpu.mem_write(0x10000, loaded[0x10000:])
        for entry, code in patches.items():
            cpu.mem_write(entry, code)
        for name, mode in ENTRIES.items():
            for action, bits in enumerate((0x00, 0x18, 0x08, 0x10)):
                if cpu.mem_read(TABLE + action, 1)[0] != bits:
                    raise ValueError('Unexpected logical operation table')
                tail = [bits << 8 | 3] if name.startswith('begin_') else [0xff08, 0x0f07, 3]
                run(cpu, LEAVES[name][0] - 0x25600, action, [mode, *tail])
                if patches:
                    cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} planar drawing cases')
