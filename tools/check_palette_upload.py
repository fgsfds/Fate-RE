"""Check the compiled palette upload through both real-mode interrupt adapters."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from unicorn import x86_const as r

from check_bios_display import COLOR_BASE, COLOR_OFFSET, STACK, STOP, display_machine
from compare_exe import TARGET_SHA256
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES
from verify_c_suite import production_binder

UPLOAD = 'upload_bios_palette_'
BRIDGE = 'call_graphics_real_mode_interrupt_'
ALLOC = FUNCTION_ADDRESSES['allocate_graphics_dos_buffer_']
FREE = FUNCTION_ADDRESSES['free_graphics_dos_buffer_']
CLEAR = FUNCTION_ADDRESSES['memset_']
SOURCE = 0x280001
DEST = COLOR_BASE + COLOR_OFFSET
REAL_SEGMENT = 0x1234


def exercise(code, extender, count, allocation):
    cpu = display_machine(code)
    # The real-mode segment and protected-mode selector are different.
    saved = {r.UC_X86_REG_EBX: 0xacf912, r.UC_X86_REG_ECX: 0xdecaf,
             r.UC_X86_REG_ESI: 0x178124, r.UC_X86_REG_EDI: 0x224466,
             r.UC_X86_REG_EBP: 0x887766, r.UC_X86_REG_ES: 24, r.UC_X86_REG_FS: 16}
    for reg, value in saved.items():
        cpu.reg_write(reg, value)
    cpu.reg_write(r.UC_X86_REG_EAX, SOURCE)
    cpu.reg_write(r.UC_X86_REG_EDX, 0x12340000 | count)
    cpu.mem_write(DATA_OFFSETS['_dos_extender_type'], bytes([extender]))
    colors = bytes((i * 37 + 7) & 255 for i in range(4 * count))
    if colors:
        cpu.mem_write(SOURCE, colors)
    sentinel = b'\xa7' * (count * 3 + 2)
    cpu.mem_write(DEST - 1, sentinel)
    calls, buffers = [], []
    reg = cpu.reg_read

    def service(uc, pc, size, _):
        if pc == ALLOC:
            calls.append(('allocate', reg(r.UC_X86_REG_EAX)))
            ptr = reg(r.UC_X86_REG_EDX)
            buffers.append(ptr)
            if allocation:
                uc.mem_write(ptr, struct.pack('<HIH', REAL_SEGMENT, COLOR_OFFSET, 32))
            uc.reg_write(r.UC_X86_REG_EAX, allocation)
        elif pc == CLEAR:
            value = reg(r.UC_X86_REG_EDX)
            length = reg(r.UC_X86_REG_EBX)
            assert value == 0 and length == (50 if extender == 1 else 18)
            uc.mem_write(reg(r.UC_X86_REG_EAX), bytes(length))
            calls.append(('clear', length))
        elif pc == FREE:
            assert [reg(r.UC_X86_REG_EAX)] == buffers
            calls.append(('free',))

    def interrupt(uc, number, _):
        ax, bx, cx = (reg(x) for x in (r.UC_X86_REG_AX, r.UC_X86_REG_BX, r.UC_X86_REG_CX))
        if extender == 1:
            assert (number, ax, bx, cx, reg(r.UC_X86_REG_ES)) == (0x31, 0x300, 0x10, 0, 8)
            frame = reg(r.UC_X86_REG_EDI)
            expected = struct.pack('<8I9H', 0, 0, 0, 0, 0, 0, count, 0x1012,
                                   0, REAL_SEGMENT, 0, 0, 0, 0, 0, 0, 0)
        else:
            assert (number, ax, bx, cx, reg(r.UC_X86_REG_EDI)) == (0x21, 0x2511, 0, count, 0)
            frame = reg(r.UC_X86_REG_EDX)
            expected = struct.pack('<5H2I', 0x10, 0, REAL_SEGMENT, 0, 0, 0x1012, 0)
        assert uc.mem_read(frame, len(expected)) == expected
        calls.append(('interrupt', number))

    for pc in (ALLOC, CLEAR, FREE):
        cpu.mem_write(pc, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(code[UPLOAD][0], STOP, count=1000 + 40 * count)
    expected = [('allocate', count * 3)]
    if allocation:
        expected.extend([('clear', 50 if extender == 1 else 18),
                         ('interrupt', 0x31 if extender == 1 else 0x21), ('free',)])
        rgb = b''.join(colors[i:i + 3] for i in range(0, len(colors), 4))
        sentinel = b'\xa7' + rgb + b'\xa7'
    assert cpu.mem_read(DEST - 1, len(sentinel)) == sentinel
    assert calls == expected, calls
    saved.update({r.UC_X86_REG_ESP: STACK + 4, r.UC_X86_REG_EIP: STOP,
                  r.UC_X86_REG_EAX: int(bool(allocation)), r.UC_X86_REG_DS: 8})
    for key, value in saved.items():
        assert reg(key) == value, (key, reg(key), value)


def check(exe, obj):
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Wrong reference executable')
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    code, cache = {}, {}
    for name in (UPLOAD, BRIDGE):
        raw, size = LEAVES[name]
        address = raw - 0x25600
        payload, _ = bind(obj, name, address, cache)
        if payload != exe[raw:raw + size]:
            raise ValueError(f'{name} differs from the demo')
        code[name] = address, bytes(payload)
    cases = 0
    for extender in (1, 2):
        for count, allocation in ((3, 0), (0, 1), (1, 1), (5, 1), (256, 1)):
            try:
                exercise(code, extender, count, allocation)
            except AssertionError as error:
                raise AssertionError((extender, count, allocation, error)) from error
            cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} palette upload cases')
