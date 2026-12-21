"""Exercise the paired retrace and palette entry points with simulated VGA I/O."""
import argparse
from dataclasses import replace
from pathlib import Path

from unicorn import UC_HOOK_INSN, UC_HOOK_MEM_READ
from unicorn.x86_const import UC_X86_INS_IN, UC_X86_INS_OUT

from check_start_hook import image
from differential import BehaviorMismatch, Contract, Machine
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations

WAIT, WRITE = 0x40b82, 0x40b99
STACK, STOP, SOURCE = 0x3e0000, 0x3ff000, 0x190043
DF = 0x400
PRESERVED = ('ebx', 'edi', 'ebp')
# Each row ends at a rising edge. Vary the initial phase and unrelated bits.
EDGES = ((0x87, 0x08), (0xff, 0x89, 0x00, 0x12, 0xf7, 0xac), (0x08, 0x01, 0x29))


def exercise(wait, upload, entry, dac, count):
    samples = [(count - i, value) for i, edge in enumerate(EDGES[:count]) for value in edge]
    palette = bytes((i * 53 + i // 3 + count) & 255 for i in range(768))
    contract = Contract(entry, STOP, STACK, cleanup=4, preserved=PRESERVED + ('esi',),
                        results=('eax', 'ecx', 'edx'), flags_mask=DF, instruction_limit=160)
    machine = Machine(contract, wait)
    machine.write(SOURCE, palette)
    reads, writes, loads = [], [], []

    def read_status(cpu, port, size, _data):
        index = len(reads)
        reads.append((port, size, machine.register('ecx')))
        if index >= len(samples):
            cpu.emu_stop()
            return 0
        return samples[index][1]

    def write_port(_cpu, port, size, value, _data):
        writes.append((port, size, value))

    def read_memory(_cpu, _kind, address, size, _value, _data):
        if (address, size) != (STACK, 4):
            loads.append((address, size))

    machine.cpu.hook_add(UC_HOOK_INSN, read_status, None, 1, 0, UC_X86_INS_IN)
    machine.cpu.hook_add(UC_HOOK_INSN, write_port, None, 1, 0, UC_X86_INS_OUT)
    machine.cpu.hook_add(UC_HOOK_MEM_READ, read_memory)
    initial = {key: 0x77770000 + i for i, key in enumerate(PRESERVED)}
    initial.update(ecx=count, esi=SOURCE, eax=0xaabbccdd, edx=0xface1234, eflags=DF | 2)
    retrace = machine.run(initial)
    if reads != [(0x3da, 1, remaining) for remaining, _ in samples] or writes or loads:
        raise BehaviorMismatch('Unexpected retrace polls or memory reads')
    if retrace.registers != {
            'eax': samples[-1][1], 'ecx': 0, 'edx': 0x3da, 'eflags': 0}:
        raise BehaviorMismatch('Incorrect retrace phase, register state or direction flag')

    # Keep the returned registers and flags. MOV CX alone cannot clear high ECX.
    machine.add_code(dac, upload)
    machine.contract = replace(contract, entry=dac, preserved=PRESERVED,
                               results=contract.results + ('esi',), instruction_limit=2000)
    result = machine.run({})
    if loads != [(SOURCE + i, 1) for i in range(len(palette))]:
        raise BehaviorMismatch('Palette source reads differ')
    if writes != [(0x3c8, 1, 0)] + [(0x3c9, 1, b) for b in palette]:
        raise BehaviorMismatch('DAC index or RGB byte sequence differs')
    if result.registers != {'eax': palette[-1], 'ecx': 0, 'edx': 0x3c9,
                            'esi': SOURCE + len(palette), 'eflags': 0}:
        raise BehaviorMismatch('Palette upload clobbers differ')


def check(exe, obj):
    mapped = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    original = (bytes(mapped[WAIT:WRITE]), bytes(mapped[WRITE:WRITE + 27]))
    placements = [(*original, WAIT, WRITE)]
    for entry, dac in ((WAIT, WRITE), (0x350000, 0x340000)):
        code = []
        for name, address, expected, site in (
                ('wait_vertical_retrace_', entry, original[0], WAIT),
                ('write_vga_palette_', dac, original[1], WRITE)):
            body, refs = bind_leaf_details(obj, name, {}, address=address)
            if body != expected or refs:
                raise ValueError(f'Unexpected bytes or fixups in {name}')
            verify_leaf_relocations(body, refs, pointers, site)
            code.append(body)
        placements.append((*code, entry, dac))
    for placement in placements:
        for count in range(1, len(EDGES) + 1):
            exercise(*placement, count)

    # Invert each poll, omit CLD, skip a component, or select the wrong port.
    for part, offset, replacement in ((0, 12, 0x74), (0, 17, 0x75), (0, 21, 0x90),
                                      (1, 22, 0x90), (1, 9, 0xc8)):
        candidate = list(original)
        data = bytearray(candidate[part])
        data[offset] = replacement
        candidate[part] = bytes(data)
        try:
            exercise(*candidate, WAIT, WRITE, 3)
        except BehaviorMismatch:
            continue
        raise AssertionError(f'Accepted VGA mutation {part}:{offset}')
    print('PASS: 50 exact bytes, 9 retrace and upload pairs, 769 DAC writes each, 5 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
