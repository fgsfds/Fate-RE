"""Check Watcom display probes against scripted BIOS replies and protected-mode data."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES
from verify_c_suite import production_binder

SET = 'set_and_query_bios_mode_'
DETECT = 'detect_display_adapters_'
LEGACY = 'detect_legacy_display_adapters_'
SUPPORT = 'bios_mode_supported_'
MONO = 'detect_mono_adapter_'
COLOR = 'detect_color_adapter_'
PROBE = 'probe_video_adapter_'
GDT, STACK, STOP = 0x8000, 0x1e0000, 0x1f0000
BIOS_BASE, BIOS_OFFSET = 0x100000, 0x4000
BIOS = BIOS_BASE + BIOS_OFFSET
REGS = (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX, r.UC_X86_REG_EDX)


def routines(exe, obj):
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Wrong reference executable')
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    result, cache = {}, {}
    for name in (SET, DETECT, LEGACY):
        raw, size = LEAVES[name]
        address = raw - 0x25600
        code, _ = bind(obj, name, address, cache)
        if code != exe[raw:raw + size]:
            raise ValueError(f'{name} differs from the demo')
        result[name] = address, bytes(code)
    return result


def exercise(code, name, calls, expected, *, request=0, preserve=0, flags=0, equipment=0x56):
    """Each scripted call specifies its service, register inputs and return values."""
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x200000)
    for address, data in code.values():
        cpu.mem_write(address, data)
    # Flat data and a separate BIOS selector catch an accidental near access.
    cpu.mem_write(GDT + 8, bytes.fromhex('ffff00000093cf00 ffff00001093cf00'))
    cpu.reg_write(r.UC_X86_REG_GDTR, (0, GDT, 23, 0))
    for reg in (r.UC_X86_REG_DS, r.UC_X86_REG_ES, r.UC_X86_REG_FS, r.UC_X86_REG_SS):
        cpu.reg_write(reg, 8)
    cpu.mem_write(DATA_OFFSETS['_bios_data_selector'], struct.pack('<H', 16))
    cpu.mem_write(DATA_OFFSETS['_bios_data_offset'], struct.pack('<I', BIOS_OFFSET))
    cpu.mem_write(DATA_OFFSETS['_preserve_display'], struct.pack('<H', preserve))
    cpu.mem_write(BIOS + 0x10, b'\x56')
    cpu.mem_write(BIOS + 0x88, bytes([flags]))
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, request)
    saved = {r.UC_X86_REG_EBX: 0x24681357, r.UC_X86_REG_ECX: 0x13579bdf,
             r.UC_X86_REG_EDX: 0x98badcfe, r.UC_X86_REG_EBP: 0x11223344,
             r.UC_X86_REG_ES: 8, r.UC_X86_REG_FS: 8}
    for reg, value in saved.items():
        cpu.reg_write(reg, value)
    pending = list(calls)

    def reply(service):
        if not pending:
            raise ValueError(f'{name} made an unexpected call to {service}')
        wanted, inputs, outputs = pending.pop(0)
        actual = tuple(cpu.reg_read(reg) for reg in REGS[:len(inputs)])
        if (service, actual) != (wanted, inputs):
            raise ValueError(f'{name} called {service} {actual}, expected {wanted} {inputs}')
        for reg, value in zip(REGS, outputs):
            cpu.reg_write(reg, value)

    def interrupt(uc, number, _):
        reply(number)
        uc.reg_write(r.UC_X86_REG_BP, 0xabcd)

    def helper(uc, address, size, service):
        reply(service)

    cpu.hook_add(UC_HOOK_INTR, interrupt)
    for service in (SUPPORT, MONO, COLOR, PROBE):
        address = FUNCTION_ADDRESSES[service]
        cpu.mem_write(address, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, helper, service, begin=address, end=address)
    cpu.emu_start(code[name][0], STOP, count=250)
    saved.update({r.UC_X86_REG_ESP: STACK + 4, r.UC_X86_REG_EIP: STOP, r.UC_X86_REG_AX: expected})
    for reg, value in saved.items():
        if cpu.reg_read(reg) != value:
            raise ValueError(f'{name} register {reg} returned {cpu.reg_read(reg):#x}, expected {value:#x}')
    if pending or cpu.mem_read(BIOS + 0x10, 1)[0] != equipment:
        raise ValueError(f'{name} skipped a call or changed the wrong equipment bits')
    return 1


def check(exe, obj):
    code = routines(exe, obj)
    count = 0

    def query(mode):
        return 0x10, (0xf00, 0, 0, 0), (0x5080 | mode,)

    for request, supported, preserve, equipment in (
            (0x12348007, False, 1, 0x56), (0x12340007, True, 1, 0x76),
            (15, True, 0, 0x76), (3, True, 0, 0x66), (0x13, True, 0x100, 0x66)):
        arg = (request & 0xffff) | (0xffff0000 if request & 0x8000 else 0)
        calls = [(SUPPORT, (arg,), (int(supported),))]
        if supported:
            calls.append((0x10, (request | (0x80 if preserve else 0), 0, 0, 0), (0x1234,)))
        count += exercise(code, SET, calls + [query(0x12)], 0x12, request=request,
                          preserve=preserve, equipment=equipment)

    mono = MONO, (), (6,)
    color = COLOR, (), (2,)
    probe = PROBE, (), (1,)
    combo = 0x1a00, 0, 0, 0
    present = 0x10, combo, (0x551a, 0xfedc, 0x2468, 0x1357)
    for pair, flags, helpers, result in (
            (0x0101, 0, [mono, mono], 0x0606), (0x0204, 0xa3, [], 0x0304),
            (0x0402, 0xb9, [], 0x0403), (0x0404, 0x8a, [], 0x0404),
            (0x0807, 0, [probe], 0x0810), (0x0702, 0, [probe], 0x0902),
            (0x0308, 0, [(PROBE, (), (0,))], 0x0308), (0x820c, 0, [], 0x820c)):
        calls = [present, (0x10, combo, (0x1a, pair))] + helpers
        count += exercise(code, DETECT, calls, result, flags=flags)

    # The second EGA probe clears CL, leaving ECX's upper half from the first reply.
    for switches, config, flags, mode, helpers, result in (
            (11, 3, 0xb3, 3, [mono], 0x0603), (0, 0, 0xa9, 7, [mono], 0x0306),
            (4, 1, 0x87, 11, [mono], 0x0406), (5, 0x103, 0, 15, [color], 0x0205),
            (6, 0x200, 0, 3, [color, mono], 0x0602), (7, 4, 0, 7, [color, mono], 0x0206),
            (12, None, 0, 3, [color, mono], 0x0602)):
        calls = [(0x10, (0x1200, 0x10, 0, 0), (0, 0, 0xa5b60700 | switches, 0x42))]
        if config is not None:
            calls.append((0x10, (0x1200, 0x10, 0xa5b60000, 0), (0, config)))
        calls.extend(helpers + [query(mode)])
        count += exercise(code, LEGACY, calls, result, flags=flags)
        if config is None:
            for prefix in ([(0x10, combo, (0,))], [present, (0x10, combo, (0x1a, 13))]):
                count += exercise(code, DETECT, prefix + calls, result)
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} display BIOS cases')
