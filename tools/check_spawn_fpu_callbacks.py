"""Exercise x87 detection, startup and spawn callback registration."""

import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES


STACK, RETURN = 0x3ff000, 0x3fff00
CONTROL_WORD = 0xa57f
PRESERVED = {UC_X86_REG_EBX: 0x12345678, UC_X86_REG_EDX: 0x9abcdef0}
INITIAL_HOOKS = (0x12345, 0x67890)


def exercise(memory, symbol, present, configure, *, known=0, disabled=0, hardware=True, kind=3):
    probing = symbol == '__chk8087_'
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    save = DS + DATA_OFFSETS['_save_spawn_state']
    restore = DS + DATA_OFFSETS['_restore_spawn_state']
    control = DS + DATA_OFFSETS['_fpu_control_word']
    actual = DS + DATA_OFFSETS['_fpu_present']
    reported = DS + DATA_OFFSETS['_fpu_type']
    cpu.mem_write(actual, bytes([present]))
    cpu.mem_write(reported, bytes([known]))
    cpu.mem_write(DS + DATA_OFFSETS['_skip_fpu_type_update'], bytes([disabled]))
    cpu.mem_write(control, pack('<H', CONTROL_WORD))
    cpu.mem_write(save, pack('<I', INITIAL_HOOKS[0]))
    cpu.mem_write(restore, pack('<I', INITIAL_HOOKS[1]))
    cpu.reg_write(UC_X86_REG_EAX, 0xffff0000)
    for reg, value in PRESERVED.items():
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.mem_write(STACK, pack('<I', RETURN))
    target = FUNCTION_ADDRESSES['configure_fpu_']
    if kind is not None:
        cpu.mem_write(target, b'\xc3')
    calls = []

    def get_hooks():
        return tuple(unpack('<I', cpu.mem_read(address, 4))[0] for address in (save, restore))

    expected = (tuple(0x10000 + CODE_OFFSETS[name] for name in
                      ('__save_8087_', '__rest_8087_')) if present and not probing else INITIAL_HOOKS)

    def configure_stub(engine, _address, _size, _data):
        assert get_hooks() == expected
        calls.append(engine.reg_read(UC_X86_REG_EAX))
        if kind is not None:
            engine.reg_write(UC_X86_REG_EAX, kind)

    start = LEAVES[symbol][0] - 0x25600
    probes = []

    def store_control(engine, address, size, _data):
        # Model a missing chip by leaving the stack slot untouched.
        assert bytes(engine.mem_read(address, size)) == bytes.fromhex('d9 3c 24')
        probes.append(address)
        if not hardware:
            engine.reg_write(UC_X86_REG_EIP, address + size)

    if probing:
        cpu.hook_add(UC_HOOK_CODE, store_control, begin=start + 0x16, end=start + 0x16)
    cpu.hook_add(UC_HOOK_CODE, configure_stub, begin=target, end=target)
    cpu.emu_start(start, RETURN, count=90)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_EIP) == RETURN
    assert all(cpu.reg_read(reg) == value for reg, value in PRESERVED.items())
    assert get_hooks() == expected
    assert calls == ([CONTROL_WORD] if configure else [])
    assert len(probes) == int(probing and not known)
    if probing and not known:
        # When running the actual helper Unicorn implements 387 infinity behavior.
        known = (3 if kind is None else kind) if hardware and not disabled else 0
        present = known
    assert cpu.mem_read(reported, 1) == bytes([known])
    assert cpu.mem_read(actual, 1) == bytes([present])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    memory = image(parser.parse_args().executable.read_bytes())
    for entry in ('__init_8087_', '_fpreset_'):
        for present in (0, 2):
            exercise(memory, entry, present, entry == '__init_8087_' or present != 0)
    exercise(memory, '__chk8087_', 2, False, known=3)
    exercise(memory, '__chk8087_', 2, False, hardware=False)
    exercise(memory, '__chk8087_', 2, True, disabled=1)
    exercise(memory, '__chk8087_', 0, True, kind=2)
    exercise(memory, '__chk8087_', 0, True, kind=None)
    print('PASS: four spawn FPU callback scenarios and five x87 startup probes')
