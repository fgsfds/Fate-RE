"""Exercise all 32 PCM output loops, including saturation and swapped channels."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from verify_c_leaf import LEAVES, bind_leaf_details
from verify_c_suite import GROUPS

ENTRY, BUFFER, STACK, STOP = 0x10000, 0x20000, 0x30f00, 0x30ff0
UNIT_SIZE, NAMES = GROUPS['pcmaudio']
CASES = (
    ((0x1267, -0x35ac),),
    ((-32769, 32768), (32768, -32769), (-32768, 32767), (32767, -32768)),
    ((0, -1), (1, 0), (0x7fffffff, -0x80000000), (-0x80000000, 0x7fffffff)),
    ((255, 256), (-255, -256), (65535, 65536), (-65535, -65536)),
)


def convert(sample, name):
    if '_clipped_' in name:
        sample = min(32767, max(-32768, sample))
    value = sample & 0xffff
    if '_unsigned_' in name:
        value ^= 0x8000
    return bytes([value >> 8]) if name.endswith('_8_') else pack('<H', value)


def exercise(name, code, frames):
    stereo = '_stereo_' in name
    src, expected = bytearray(), bytearray()
    for frame in frames:
        values = frame if stereo else frame[:1]
        src.extend(pack('<' + 'i'*len(values), *values))
        if '_swapped_' in name:
            values = reversed(values)
        for value in values:
            expected.extend(convert(value, name))

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(ENTRY, 0x1000)
    cpu.mem_map(BUFFER, 0x1000)
    cpu.mem_map(STACK & ~0xfff, 0x1000)
    cpu.mem_write(ENTRY, code)
    source, dest = BUFFER + 3, BUFFER + 0xfff - len(expected)
    cpu.mem_write(source, bytes(src))
    cpu.mem_write(dest - 1, b'\x5a' * (len(expected) + 2))
    cpu.mem_write(STACK, pack('<I', STOP))
    saved = {UC_X86_REG_EDX: 0x62781234, UC_X86_REG_EBP: 0xabcde137}
    if not stereo:
        saved[UC_X86_REG_EBX] = 0x82cf57bf
    for reg, value in saved.items():
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_ESI, source)
    cpu.reg_write(UC_X86_REG_EDI, dest)
    cpu.reg_write(UC_X86_REG_ECX, len(frames))
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    reads, writes = [], []
    for kind, log in ((UC_HOOK_MEM_READ, reads), (UC_HOOK_MEM_WRITE, writes)):
        cpu.hook_add(kind, lambda _uc, _kind, at, size, _value, events: events.append((at, size)),
                     user_data=log, begin=BUFFER, end=BUFFER + 0xfff)
    cpu.emu_start(ENTRY, STOP, count=256)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_ECX) == 0
    assert all(cpu.reg_read(reg) == value for reg, value in saved.items())
    assert cpu.reg_read(UC_X86_REG_ESI) == source + len(src)
    assert cpu.reg_read(UC_X86_REG_EDI) == dest + len(expected)
    assert reads == [(source + i, 4) for i in range(0, len(src), 4)]
    width = 2 if stereo or name.endswith('_16_') else 1
    assert writes == [(dest + i, width) for i in range(0, len(expected), width)]
    assert cpu.mem_read(source, len(src)) == src
    assert cpu.mem_read(dest - 1, len(expected) + 2) == b'\x5a' + expected + b'\x5a'


MUTATIONS = {
    # Store the wrong byte, change the bias, repeat the left channel or move a clipping threshold.
    'output_signed_8_': ('8827', '8807'),
    'output_unsigned_16_': ('3500800000', '3500400000'),
    'output_stereo_signed_16_': ('8b5e04', '8b5e00'),
    'output_clipped_mono_signed_16_': ('3dff7f0000', '3dff7f0100'),
}


def check(exe, obj):
    covered = rejected = 0
    for name in NAMES:
        raw, length = LEAVES[name]
        code, refs = bind_leaf_details(obj, name, {}, address=raw - 0x25600, functions={})
        assert not refs and len(code) == length and code == exe[raw:raw+length]
        covered += length
        for frames in CASES:
            try:
                exercise(name, code, frames)
            except AssertionError as error:
                raise AssertionError((name, frames)) from error
        if name in MUTATIONS:
            before, after = map(bytes.fromhex, MUTATIONS[name])
            assert code.count(before) == 1 and len(before) == len(after)
            try:
                exercise(name, code.replace(before, after), CASES[1])
            except AssertionError:
                rejected += 1
    assert len(NAMES) == 32 and covered == UNIT_SIZE - 1024 == 1384 and rejected == len(MUTATIONS)
    print(f'PASS: {covered} PCM output bytes, {len(NAMES)*len(CASES)} cases and {rejected} rejected mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
