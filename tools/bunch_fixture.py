"""Shared Unicorn harness for complete Build sector scans and wall bunches."""
from hashlib import sha256
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn import x86_const as reg

from check_start_hook import DS
from verify_c_leaf import DATA_OFFSETS

STACK = 0x3e0000
MOVED = 0x330000
SAVED = (reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX, reg.UC_X86_REG_EDX,
         reg.UC_X86_REG_ESI, reg.UC_X86_REG_EDI, reg.UC_X86_REG_EBP)
ARGS = (reg.UC_X86_REG_EAX, reg.UC_X86_REG_EDX, reg.UC_X86_REG_EBX, reg.UC_X86_REG_ECX)


def addr(name):
    return DS + DATA_OFFSETS['_' + name]


class Scene:
    """Only code under test runs. The caller owns registers and the return frame."""

    def __init__(self, base, code, visited, trace):
        self.cpu = cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0, 0x400000)
        cpu.mem_write(base, bytes(code))
        self.base = base
        self.trace = trace
        cpu.hook_add(UC_HOOK_CODE, lambda uc, pc, n, _: visited.add(pc - base), None, base, base+len(code)-1)
        cpu.mem_write(addr('pow2char'), bytes(1 << i for i in range(8)))

    def put(self, name, value, index=0, fmt='h'):
        width = {'h': 2, 'H': 2, 'i': 4, 'B': 1}[fmt]
        self.cpu.mem_write(addr(name) + width * index, pack('<' + fmt, value))

    def get(self, name, index=0, fmt='h'):
        width = {'h': 2, 'H': 2, 'i': 4, 'B': 1}[fmt]
        return unpack('<' + fmt, self.cpu.mem_read(addr(name) + width * index, width))[0]

    def invoke(self, arg, exit_pc, frame):
        def write(cpu, access, address, width, value, data):
            self.trace.update(pack('<III', address, width, value & 0xffffffff))

        cpu = self.cpu
        cpu.hook_add(UC_HOOK_MEM_WRITE, write, None, DS, MOVED - 1)
        cpu.reg_write(reg.UC_X86_REG_ESP, STACK)
        cpu.reg_write(reg.UC_X86_REG_EAX, arg & 0xffffffff)
        saved = tuple(0x112000 + r for r in SAVED)
        for r, value in zip(SAVED, saved):
            cpu.reg_write(r, value)
        cpu.emu_start(self.base, exit_pc, count=60000)
        assert cpu.reg_read(reg.UC_X86_REG_EIP) == exit_pc
        assert cpu.reg_read(reg.UC_X86_REG_ESP) == STACK - 24 - frame
        assert unpack('<6I', cpu.mem_read(STACK-24, 24)) == saved[::-1]


def check_copies(base, code, seen, offsets):
    """Drive the byte, word and dword paths that aligned record sizes can skip."""
    cpu = Scene(base, code, seen, sha256()).cpu
    src, dst = STACK - 1024, STACK - 512
    payload = bytes(range(64))
    cpu.mem_write(src, payload)
    for offset in offsets:
        for size in (0, 1, 2, 3, 4, 6, 11, 44):
            cpu.mem_write(dst-1, b'\xfe' * 66)
            cpu.reg_write(reg.UC_X86_REG_ESI, src)
            cpu.reg_write(reg.UC_X86_REG_EDI, dst)
            cpu.reg_write(reg.UC_X86_REG_ECX, size)
            cpu.emu_start(base + offset, base + offset + 15, count=64)
            assert cpu.reg_read(reg.UC_X86_REG_EIP) == base + offset + 15
            assert cpu.reg_read(reg.UC_X86_REG_ECX) == 0
            assert cpu.reg_read(reg.UC_X86_REG_ESI) == src + size
            assert cpu.reg_read(reg.UC_X86_REG_EDI) == dst + size
            assert cpu.mem_read(dst-1, 66) == b'\xfe' + payload[:size] + b'\xfe' * (65-size)


def exercise(base, code, cases, run, expected, count, coverage, copies, extra=None):
    decoded = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(bytes(code), 0))
    assert sum(n for pc, n, op, args in decoded) == len(code)
    seen, trace = set(), sha256()
    for number, case in enumerate(cases, 1):
        trace.update(pack('<I', number))
        try:
            run(Scene(base, code, seen, trace), **case)
        except Exception as exc:
            raise AssertionError((hex(base), number, case, exc)) from exc
    starts = {pc for pc, n, op, args in decoded}
    assert seen <= starts
    assert (number, len(seen), len(decoded)) == (count, *coverage), (number, len(seen), len(decoded))
    check_copies(base, code, seen, copies)
    if extra:
        extra(base, code, seen)
    assert seen == starts, sorted(starts - seen)
    assert trace.hexdigest() == expected, trace.hexdigest()
    print(f'PASS: {base:#x}, {number} scenes, {coverage[0]}/{len(decoded)} in full calls, {len(seen)} with helper tests')
