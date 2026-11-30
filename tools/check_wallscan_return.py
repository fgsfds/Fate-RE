"""Verify opaque VGA lane rotation, its timer call, and the shared wall return."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from unicorn import Uc, UcError, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INSN, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ENTRY, REENTER, TIMER, RELEASE = 0x49129, 0x48777, 0x31ec4, 0x49187
SP, RETURN = STACK - 0x70, STACK + 0x100
SAVED = (0x82314500, 0x47355272, 0x37293ef7)
FIRST, CURRENT, LAST = 15, 53, 47


def check(memory, entry, planar, lane, last_lane):
    frame = bytearray((index * 23 + 7) & 255 for index in range(0x7c))
    for off, value in ((0x20, FIRST), (0x28, LAST), (0x44, 4 if planar else 1), (0x50, CURRENT)):
        pack_into('<i', frame, off, value)
    frame[0x60], frame[0x5c] = lane, last_lane
    pack_into('<4I', frame, 0x64, *SAVED, RETURN)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(SP, bytes(frame))
    cpu.mem_write(DS + 0x14003, bytes((planar,)))
    cpu.reg_write(UC_X86_REG_ESP, SP)
    for reg in (UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI):
        cpu.reg_write(reg, 0x72400000 + reg)
    ports, calls = [], []

    def port_write(emu, port, size, value, data):
        ports.append((port, size, value))

    def stub_timer(emu, address, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack('<I', emu.mem_read(sp, 4))[0]
        calls.append((sp, ret))
        emu.reg_write(UC_X86_REG_EAX, 0x501a0023)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, stub_timer, begin=TIMER, end=TIMER)
    cpu.hook_add(UC_HOOK_INSN, port_write, None, 1, 0, UC_X86_INS_OUT)
    for stop in (REENTER, RETURN):
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=stop, end=stop)
    cpu.emu_start(entry, 0, count=100)

    expected_ports = []
    reenter = False
    if entry == ENTRY and planar:
        rotated = 1 if lane == 8 else 2 * lane
        frame[0x60] = rotated
        pack_into('<i', frame, 0x20, FIRST + 1)
        expected_ports.append((0x3c5, 1, rotated))
        reenter = rotated != last_lane
    expected_calls = [(SP - 4, RELEASE)] if entry == ENTRY and not reenter else []
    if ports != expected_ports or calls != expected_calls:
        raise AssertionError(f'Incorrect opaque port write or timer call: {ports!r}, {calls!r}')
    if cpu.mem_read(SP, len(frame)) != frame:
        raise AssertionError('Incorrect opaque plane update or frame guard')
    if reenter:
        if (cpu.reg_read(UC_X86_REG_EIP), cpu.reg_read(UC_X86_REG_ESP)) != (REENTER, SP):
            raise AssertionError('Incorrect opaque plane restart')
        return
    registers = (UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_EIP, UC_X86_REG_ESP)
    actual = tuple(cpu.reg_read(reg) for reg in registers)
    if actual != (*SAVED, RETURN, SP + 0x7c):
        raise AssertionError(f'Incorrect opaque return state: {actual!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    blob = args.exe.read_bytes()
    if sha256(blob).hexdigest() != TARGET_SHA256:
        raise ValueError('Unsupported executable SHA-256')
    memory = image(blob)
    cases = ((ENTRY, 0, 1, 2), (ENTRY, 1, 8, 2), (ENTRY, 1, 2, 4), (RELEASE, 1, 4, 1))
    for case in cases:
        check(memory, *case)
    mutations = ((0x49151, 0x74, 1), (0x49167, 0x4b, 2), (0x4918e, 4, 3))
    for address, replacement, witness in mutations:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *cases[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f'Fixture accepted mutated opaque return at {address:#x}')
    result = json.dumps(dict(status='PASS', cases=len(cases), mutations=len(mutations)))
    args.output.write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
