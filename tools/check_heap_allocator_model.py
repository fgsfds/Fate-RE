"""Compare the flat heap allocation model against the original allocator."""
import argparse
from hashlib import sha256
from pathlib import Path
import random
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from match_objects import read_object
from omf_fixups import read_fixups


def check(reference, obj):
    image = Path(reference).read_bytes()
    if sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected reference executable')
    blob = Path(obj).read_bytes()
    segments, publics = read_object(blob)
    if publics != [(1, 0, 'allocate_region_model_')] or read_fixups(blob):
        raise ValueError('Unexpected allocator model object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x100000, 0x60000)
    original = bytearray(image[0x8a59e:0x8a646])
    if original[3:6] != bytes.fromhex('1e8eda') or original[0x9e] != 0x1f:
        raise ValueError('Unexpected allocator segment frame')
    # Unicorn has no DOS selector table. Keep the flat data mapping and omit
    # the matching DS save/load/restore instructions in the test copy only.
    original[3:6] = b'\x90' * 3
    original[0x9e] = 0x90
    cpu.mem_write(0x100000, bytes(original))
    cpu.mem_write(0x110000, bytes(segments[1]['data']))
    base = 0x120000
    rng = random.Random(0x64f9e)

    def make_heap():
        data = bytearray(0x6000)
        nodes = [base + 0x100 + n * 0x1000 for n in range(rng.randrange(6))]
        sentinel = base + 0x20
        chain = [sentinel, *nodes, sentinel]
        sizes = [rng.randrange(3, 600) * 4 for _ in nodes]
        def put(address, *words):
            struct.pack_into('<' + 'I' * len(words), data, address - base, *words)
        put(sentinel, 0, chain[-2], chain[1])
        for i, (node, size) in enumerate(zip(nodes, sizes), 1):
            put(node, size, chain[i - 1], chain[i + 1])
        cursor = rng.randrange(len(nodes) + 1)
        put(base + 12, chain[cursor + 1], max(sizes[:cursor], default=0),
            max(sizes, default=0) + rng.choice((0, 4, 128)), rng.randrange(20), len(nodes))
        return bytes(data), sizes

    def run(entry, data, request):
        cpu.mem_write(base, data)
        cpu.mem_write(0x15f000, struct.pack('<I', 0x150000))
        for reg, value in ((r.UC_X86_REG_EAX, request), (r.UC_X86_REG_EBX, base),
                           (r.UC_X86_REG_EDX, 0), (r.UC_X86_REG_ECX, 0x12345678),
                           (r.UC_X86_REG_ESI, 0x23456789), (r.UC_X86_REG_EDI, 0x3456789a),
                           (r.UC_X86_REG_EBP, 0x456789ab), (r.UC_X86_REG_ESP, 0x15f000),
                           (r.UC_X86_REG_EFLAGS, 2)):
            cpu.reg_write(reg, value)
        try:
            cpu.emu_start(entry, 0x150000, count=3000)
        except Exception as error:
            raise AssertionError(f'Allocator execution failed at {cpu.reg_read(r.UC_X86_REG_EIP):#x}'
                                 f' for entry {entry:#x}, request {request:#x}') from error
        if (cpu.reg_read(r.UC_X86_REG_EIP) != 0x150000
                or cpu.reg_read(r.UC_X86_REG_ESP) != 0x15f004
                or cpu.reg_read(r.UC_X86_REG_ESI) != 0x23456789
                or cpu.reg_read(r.UC_X86_REG_EDI) != 0x3456789a
                or cpu.reg_read(r.UC_X86_REG_EBP) != 0x456789ab):
            raise AssertionError('Allocator changed the preserved frame')
        return cpu.reg_read(r.UC_X86_REG_EAX), bytes(cpu.mem_read(base, len(data)))

    count = 0
    for _ in range(400):
        data, sizes = make_heap()
        requests = [0, 1, 4, 5, 8, 9, 0xfffffff8, 0xfffffff9, 0xffffffff,
                    rng.randrange(1, 3000)]
        requests += [max(0, size + delta) for size in sizes for delta in (-8, -7, -4, 0)]
        for request in requests:
            if run(0x100000, data, request) != run(0x110000, data, request):
                raise AssertionError(f'Allocator differs for request {request:#x}')
            count += 1
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.reference, args.object)} allocator comparisons')
