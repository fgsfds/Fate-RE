"""Exercise the complete Watcom open and sopen paths with scripted DOS calls."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object
from verify_stream_items import StreamObject

OPEN = StreamObject('open_', 0x61368, 590, (
    (26, 'sopen_'), (128, 'isatty_'), (159, 'set_errno_'), (220, 'set_dos_errno_'),
    (374, 'get_io_mode_'), (385, 'isatty_'), (474, 'set_io_mode_'),
    (499, 'get_io_mode_'), (512, 'set_io_mode_'), (547, 'set_dos_errno_'),
), data=((274, '_file_creation_mask'), (459, '_default_file_mode')),
    tail=(('sopen_', 36), ('__set_binary_', 489)))
STACK, STOP, PATH = 0x3f8000, 0x3000, 0x330000
FILENAME = b'   PATH\\FILE.DAT\0'
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = tuple(0xabcdef10 + i for i in range(len(SAVED)))
HANDLE, TEMP = 7, 12
PRIOR = 0x10000 | 0xf7
CREATED = ('open', 'create', 'close', 'open')
TRUNCATED = ('open', 'truncate')


@dataclass(frozen=True)
class Case:
    flags: int
    # Successful requests name the service. A tuple supplies its DOS error.
    sequence: tuple = ('open',)
    mode: int = 0
    mask: int = 0
    default: int = 0
    device: bool = False
    error: int = 0
    exclusive: bool = False


def cases():
    for access in (0, 1, 2, 3):
        for text, default in ((0, 0), (0, 0x200), (0x100, 0x200), (0x200, 0), (0x300, 0)):
            yield Case(0x90 | access | text, default=default)
    yield Case(0x441, ('open', 'close'), exclusive=True)
    yield Case(0x441, device=True)
    yield Case(0x440)
    yield Case(0x42, TRUNCATED)
    yield Case(0x42, ('open', ('truncate', 5), ('close', 6)), error=5)
    yield Case(0, (('open', 2),), error=2)
    yield Case(0x21, (('open', 5),), error=5)
    for mode, mask in ((0, 0), (0x100, 0), (0x100, 0x80), (0x180, 0x80), (0x80, 0)):
        yield Case(0xb2, (('open', 2), *CREATED[1:]), mode=mode, mask=mask)
    for i, error in enumerate((5, 6, 4), 1):
        yield Case(0x21, (('open', 2), *CREATED[1:i], (CREATED[i], error)), error=error)


def exercise(code, case, share):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(OPEN.base, code)
    cpu.mem_write(PATH, FILENAME)
    for key, value in (('_file_creation_mask', case.mask), ('_default_file_mode', case.default)):
        cpu.mem_write(DS + DATA_OFFSETS[key], pack('<I', value))
    sharing = () if share is None else (share,)
    args = (STOP, PATH, case.flags, *sharing, case.mode)
    saved = pack('<' + 'I' * len(args), *args)
    cpu.mem_write(STACK, saved)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    for reg, value in zip(SAVED, POISON):
        cpu.reg_write(reg, value)
    calls, services = [], []

    def runtime(machine, address, _size, name):
        arg = machine.reg_read(UC_X86_REG_EAX)
        if name == 'set_io_mode_':
            calls.append((name, arg, machine.reg_read(UC_X86_REG_EDX)))
        else:
            calls.append((name, arg))
        result = {'isatty_': int(case.device), 'get_io_mode_': PRIOR, 'set_dos_errno_': 0xffffffff}
        machine.reg_write(UC_X86_REG_EAX, result.get(name, 0xdecafbad))

    for name in ('get_io_mode_', 'set_io_mode_', 'isatty_', 'set_errno_', 'set_dos_errno_'):
        target = FUNCTION_ADDRESSES[name]
        cpu.mem_write(target, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, runtime, name, target, target)

    def interrupt(machine, number, _):
        assert number == 0x21
        ax, bx, cx, dx = map(machine.reg_read, (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX))
        service = {0x3d: 'open', 0x3c: 'create', 0x3e: 'close', 0x40: 'truncate'}[ax >> 8 & 0xff]
        reply = case.sequence[len(services)]
        expected, error = reply if isinstance(reply, tuple) else (reply, 0)
        assert service == expected, (case, service, expected)
        if service in ('open', 'create'):
            assert dx == PATH + 3 and machine.mem_read(dx, len(FILENAME) - 3) == FILENAME[3:]
        if service == 'open':
            assert ax & 0xff == (case.flags & 0x83) | (share or 0)
        elif service == 'create':
            assert cx == int(not (((case.mode or 0x180) ^ case.mask) & 0x80)), (case, cx)
        elif service == 'close':
            assert bx == (TEMP if 'create' in services else HANDLE)
        else:
            assert bx == HANDLE and cx == 0 and dx == machine.reg_read(UC_X86_REG_ESP) + 8
        services.append(service)
        flags = machine.reg_read(UC_X86_REG_EFLAGS)
        machine.reg_write(UC_X86_REG_EFLAGS, (flags & ~1) | int(bool(error)))
        # Preserve junk above the low DOS word to exercise the error and handle casts.
        value = error or {'open': 0x34560000 | HANDLE, 'create': TEMP}.get(service, 0)
        machine.reg_write(UC_X86_REG_EAX, 0x12340000 | value if error else value)

    cpu.hook_add(UC_HOOK_INTR, interrupt)
    entry = OPEN.base if share is None else FUNCTION_ADDRESSES['sopen_']
    cpu.emu_start(entry, STOP, count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(map(cpu.reg_read, SAVED)) == POISON and cpu.mem_read(STACK, len(saved)) == saved
    assert len(services) == len(case.sequence)
    access = case.flags & 3
    expected = []
    if access and case.sequence[0] == 'open':
        expected.append(('isatty_', HANDLE))
    if case.error or case.exclusive:
        expected.append(('set_dos_errno_', case.error) if case.error else ('set_errno_', 7))
        result = 0xffffffff
    else:
        mode = (PRIOR & ~0xc3) | (1, 2, 3, 0)[access]
        if case.device:
            mode |= 0x2000
        if case.flags & 0x10:
            mode |= 0x80
        translation = case.flags & 0x300
        if (translation & 0x200) or (not translation and case.default == 0x200):
            mode |= 0x40
        expected.extend([('get_io_mode_', HANDLE), ('isatty_', HANDLE), ('set_io_mode_', HANDLE, mode)])
        result = HANDLE
    assert calls == expected, (case, calls, expected)
    assert cpu.reg_read(UC_X86_REG_EAX) == result


def check(exe, obj):
    OPEN.bind(exe, obj)
    OPEN.check_frame(exe, obj)
    raw = parsed_leaf_object(obj)[0][1]['data']
    for bad, reason in (
        (mutate_external(obj, b'isatty_', b'xsatty_'), 'call sites'),
        (mutate_external(obj, b'_file_creation_mask', b'_file_creation_task'), 'data sites'),
        (mutate_code(obj, 459, raw[459] ^ 1), 'code'),
    ):
        try:
            OPEN.bind(exe, bad)
        except ValueError as exc:
            assert str(exc) == f'Changed open_ {reason}', str(exc)
        else:
            raise AssertionError(f'Accepted corruption of {reason}')
    memory = image(exe)
    original = memory[OPEN.base:OPEN.base + OPEN.size]
    loaded = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    compiled = b''.join(bind_leaf_details(obj, name, loaded, address=OPEN.base + offset,
                                         functions=FUNCTION_ADDRESSES)[0]
                        for name, offset in ((OPEN.symbol, 0), *OPEN.tail))
    assert compiled == original
    tests = list(cases())
    for case in tests:
        for share in (None, 0x40):
            for code in (original, compiled):
                exercise(code, case, share)
    print(f'PASS: {2 * len(tests)} original and restored open/sopen calls, ten OMF calls and two LE sites')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
