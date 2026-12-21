"""Exercise the complete input mixer matrix with independent sample arithmetic."""
import argparse
from pathlib import Path
import re
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from pcm_byte_layout import DATA, OWNERS, verify_context
from verify_c_leaf import bind_leaf_details

SOURCE, MIX, STACK, RETURN = 0x320001, 0x330000, 0x340800, 0x340f00
MASK = 0xffffffff
NAME = re.compile(r'(mix|resample)_(scaled_)?(swapped_)?(mono|stereo)_to_(mono|stereo)_(un)?signed_(8|16)_')
# Source frames, destination frames, whole step, fractional step, left and right gains.
CASES = (
    (0, 2, 1, 0, 0, 0),
    (5, 1, 1, 0, -32768, 32767),
    (4, 6, 1, 0, 0x615b, -0x5451),
    (6, 5, 1, 0x9abcdef1, -0x4723, 0x3274),
    (4, 6, 0, 0x72345678, 0x7fff, -32768),
    # The initial phase is 0x73335555. Check both sides of the first carry.
    (4, 1, 1, 0x8cccaaaa, 0x4000, 0x7fff),
    (4, 1, 1, 0x8cccaaab, 0x4000, 0x7fff),
)
SAMPLES = bytes.fromhex('00 80 ff 7f ff ff 00 00 81 30 51 ef 00 ff 80 00 37 ab d1 72 42 16 01 80')


def signed_word(value):
    return ((value + 0x8000) & 0xffff) - 0x8000


def exercise(cpu, reads, writes, name, entry, case):
    kind, scaled, swapped, src, dst, unsigned, bits = NAME.fullmatch(name).groups()
    size = int(bits) // 8
    inputs = 2 if src == 'stereo' else 1
    outputs = 2 if dst == 'stereo' else 1
    frame = inputs * size
    count, limit, step, fraction, left, right = case
    samples = SAMPLES[:count * frame]
    initial = [((0xfffffff1 if i % 2 else 0x7ffffff6) + 73*i) & MASK for i in range(14)]
    cpu.mem_write(SOURCE, SAMPLES)
    cpu.mem_write(MIX, pack('<14I', *initial))
    cpu.mem_write(STACK, pack('<I', RETURN))
    for key, fmt, values in (
        ('_pcm_sample_end', 'I', (SOURCE + len(samples),)),
        ('_pcm_mix_end', 'I', (MIX + (limit - 1)*outputs*4,)),
        ('_pcm_left_gain', 'h', (left,)), ('_pcm_right_gain', 'h', (right,)),
        ('_pcm_fractional_step', 'I', (fraction,)),
        ('_pcm_source_step', 'II', (step * frame, (step + 1) * frame)),
    ):
        cpu.mem_write(DS + DATA[key], pack('<' + fmt, *values))

    a, b, phase, scratch = 0x5b73095b, 0xe8a75293, 0x73335555, 0x369cf135
    for reg, value in ((UC_X86_REG_EAX, a), (UC_X86_REG_EBX, b), (UC_X86_REG_ECX, phase),
                       (UC_X86_REG_EDX, 0xd6a78f43), (UC_X86_REG_EBP, scratch),
                       (UC_X86_REG_ESI, SOURCE), (UC_X86_REG_EDI, MIX), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    reads.clear()
    writes.clear()
    cpu.emu_start(entry, RETURN, count=400)

    expected = initial.copy()
    pos = out = 0
    accesses = []
    for _ in range(limit):
        if pos >= len(samples):
            break
        values = []
        for i in range(inputs):
            at = pos + size * i
            accesses.append((SOURCE + at, size))
            values.append(int.from_bytes(samples[at:at+size], 'little'))
        if swapped:
            values.reverse()
        for channel in range(outputs):
            source = channel % inputs
            value = values[source]
            if size == 1:
                # Byte readers replace AH or BH and keep the previous AL or BL.
                low = a if source == 0 else b
                value = (value << 8) | (low & 255)
            delta = signed_word(value ^ (0x8000 if unsigned else 0))
            if scaled:
                product = delta * (left if channel == 0 else right)
                delta = signed_word((product >> 16) * 2)
                # IMUL writes the product's low word to AX. A mono source
                # duplicated to stereo uses the same saved input for both.
                if channel + 1 == outputs:
                    a = product
            expected[out] = (expected[out] + delta) & MASK
            out += 1
        if kind == 'resample':
            carry, phase = divmod(phase + fraction, 1 << 32)
            if frame != 1:
                scratch = carry
            pos += (step + carry) * frame
        else:
            pos += frame
    assert cpu.reg_read(UC_X86_REG_EIP) == RETURN and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_ESI) == SOURCE + pos
    assert cpu.reg_read(UC_X86_REG_EDI) == MIX + out*4
    assert cpu.reg_read(UC_X86_REG_ECX) == phase and cpu.reg_read(UC_X86_REG_EBP) == scratch
    assert reads == accesses, (reads, accesses)
    assert writes == [(MIX + 4*i, 4) for i in range(out)]
    assert cpu.mem_read(SOURCE, len(SAMPLES)) == SAMPLES
    actual = unpack('<14I', cpu.mem_read(MIX, 56))
    assert actual == tuple(expected), (actual, expected)


def machine(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0, memory[:0x400000])
    reads = []
    cpu.hook_add(UC_HOOK_MEM_READ, lambda _cpu, _kind, address, size, _value, _data:
                 reads.append((address, size)), begin=SOURCE - 1, end=SOURCE + 0xff)
    writes = []
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda _cpu, _kind, address, size, _value, _data:
                 writes.append((address, size)), begin=SOURCE - 1, end=MIX + 0xff)
    return cpu, reads, writes


MUTATIONS = (
    # Read the first byte twice, then try a wrong zero extension on the right.
    ('mix_scaled_stereo_to_stereo_unsigned_8_', 2, '8a7e01', '8a7e00'),
    ('mix_scaled_stereo_to_stereo_unsigned_8_', 2, '0fb7c3', '0fb7c0'),
    # Lose the carry in each stepping path, or index the step pair as words.
    ('resample_mono_to_mono_signed_8_', 6, '1335', '0335'),
    ('resample_mono_to_mono_signed_16_', 6, '0334ad', '03346d'),
    ('resample_scaled_swapped_stereo_to_mono_signed_16_', 3, '13ed', '03ed'),
    # Stop one frame early at the mix limit.
    ('mix_mono_to_mono_signed_8_', 3, '76e3', '72e3'),
)


def check(executable, obj=None):
    memory = image(executable)
    if obj is not None:
        verify_context(obj)
        restored = bytearray(memory)
        symbols = {key: DS + offset for key, offset in DATA.items()}
        for name, (_, size, entry) in OWNERS.items():
            code, _ = bind_leaf_details(obj, name, symbols, address=entry)
            if len(code) != size or code != memory[entry:entry + size]:
                raise ValueError(f'Compiled mixer differs from the demo at {name}')
            restored[entry:entry + size] = code
        memory = bytes(restored)
    cpu, reads, writes = machine(memory)
    assert len(OWNERS) == 128
    for name, (_, _, entry) in OWNERS.items():
        for case in CASES:
            try:
                exercise(cpu, reads, writes, name, entry, case)
            except AssertionError as error:
                raise AssertionError((name, case, error)) from error
    for name, index, before, after in MUTATIONS:
        _, length, entry = OWNERS[name]
        routine = bytes(memory[entry:entry+length])
        original, changed = bytes.fromhex(before), bytes.fromhex(after)
        assert len(original) == len(changed) and routine.count(original) == 1
        cpu, reads, writes = machine(memory)
        cpu.mem_write(entry, routine.replace(original, changed))
        try:
            exercise(cpu, reads, writes, name, entry, CASES[index])
        except AssertionError:
            continue
        raise AssertionError(f'Undetected mixer mutation in {name} at {routine.index(original)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path, nargs='?', help='Exercise the complete compiled input mixer')
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes() if args.object else None)
    print(f'PASS: {len(OWNERS)} mixer routines, {len(CASES)} cases each, {len(MUTATIONS)} rejected mutations')
