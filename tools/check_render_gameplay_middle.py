"""Replay the two exact renderer middle slices and their complete private CALL context."""
from argparse import ArgumentParser
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)

from bind_render_gameplay_middle import DATA, FUNCTIONS, MODEL, SECTIONS, bind_section, verify_context
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

OWNER, RAW_BIAS, RAW_DATA_BIAS = (0x2c48d, 0x2d1bd), 0x25600, 0x9b600
OWNER_SHA = "661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971"
CUTS = {"ripple": (0x2cefe, 0x2cf2b, 0x001, 0x02e),
        "listener": (0x2d0f0, 0x2d133, 0x203, 0x246)}
PUBLIC = "render_gameplay_middle_"
STACK, SP, CALLER, HELPER = 0x3ff000, 0x3ff400, 0x310000, 0x310100
GPRS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
INPUT = (0x45cdce8a, 0xfbb1a2d3, 0x8655d990, 0xf8fc60a9, 0x720961b5, 0x47eac832, 0xcb52f5cc)
DRAW_REGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
DRAW_CLOBBERS = (0x71238abd, 0xf99c50ce, 0x2a2527c1, 0x8d09be18)
RIPPLE_RESULT, DRAW_FLAGS, RIPPLE_FLAGS = 0x5d8dd210, 0xa93, 0x2d7
INPUT_FLAGS, FLAGS_DEFINED, AF = 0xed7, 0xed5, 0x010
WIDTH, STATUS, FORMAT = 0x287e90, 0x1df6c, 0x570
FLAG, PIXELS = 0x1ecdc4, 0x200128
SECTOR, VISIBILITY, MODE, LENGTH = 0x5acfc, 0x1ec6a0, 0x62f1c, 0x7f874
COUNT, LISTENER, LOCAL, FIRST, NEXT = 0x13ce0, 0x3cfa, 0x13ce2, 0x19028a, 0x18fd78
FMT_TEXT = b"(Player %ld's view)"
CALLS = {"ripple": (0x2eb57, 0x2eead, 0x2cf2b, 0x02e, 0),
         "format": (0x601f3, 0x60222, 0x2d0ff, 0x212, 12),
         "length": (0x60381, 0x60399, 0x2d113, 0x226, 8),
         "draw": (0x560de, 0x4918d, 0x2d133, 0x246, 8)}


def raw(value, size=4):
    return value & ((1 << (size * 8)) - 1)


def dword(value):
    return pack("<I", raw(value))


def signed(value):
    return (raw(value) ^ 0x80000000) - 0x80000000


def parity(value):
    return 4 if (value & 255).bit_count() % 2 == 0 else 0


def test_flags(previous, value):
    return (previous & ~0x8c5) | (0x80 if raw(value) >> 31 else 0) | (0x40 if not raw(value) else 0) | parity(value)


def add_esp_flags(previous, start, delta):
    result = start + delta
    assert start >= 0 and result < 0x80000000
    af = AF if (start & 15) + delta > 15 else 0
    return (previous & ~0x8d5) | af | parity(result)


@dataclass(frozen=True)
class RippleCase:
    flags: int
    pixels: int
    next_flags: int | None = None
    next_pixels: int | None = None
    late_flags: int | None = None
    late_pixels: int | None = None
    callback_flags: int | None = None
    callback_pixels: int | None = None


@dataclass(frozen=True)
class ListenerCase:
    width: int
    chain: tuple[int, ...]
    listener: int
    synthetic_length: int | None = None
    format_payload: bytes | None = None
    length_width: int | None = None
    length_payload: bytes | None = None
    draw_width: int | None = None
    draw_payload: bytes | None = None

    @property
    def ordinal(self):
        return 1 + (self.chain.index(self.listener) if self.listener in self.chain else len(self.chain))


def fixtures():
    ripple = [RippleCase(flags, addr) for flags, addr in product(
        (0, 1, 2, 3, 4, 5, 0x80, 0x84, 0xaf, 0xff), (0, 0x2c0000, 0x2d0004))]
    ripple.extend((
        RippleCase(4, 0, next_flags=0xb2, next_pixels=0x2c0000, late_flags=0xc3, late_pixels=0),
        RippleCase(0xa4, 0x2c0000, next_flags=0xff, late_flags=0x04, late_pixels=0x2d0004,
                   callback_flags=0xd5, callback_pixels=0),
        RippleCase(0x84, 0x2c0000, next_pixels=0, late_pixels=0x2d0004),
        RippleCase(0, 0x2c0000, next_flags=4, next_pixels=0),
    ))
    listener = [ListenerCase(width, chain, who, length) for width, (chain, who), length in product(
        (-0x80000000, -321, -1, 0, 1, 321, 0x7fffffff),
        (((3, 7, 0), 3), ((3, 7, 0), 0), ((3, 7), -32768), ((), 7)),
        (None, 0, 1, 0x3fffffff, 0x40000000, 0x40000001, 0x7fffffff, 0x80000000, 0xffffffff))]
    listener.extend((
        ListenerCase(640, (3, 7), 7, format_payload=b"rewritten", length_width=-1,
                     length_payload=b"later", draw_width=-999, draw_payload=b"done"),
        ListenerCase(-7, (3,), 5, format_payload=b"", length_width=0x7fffffff,
                     length_payload=b"buffer changed after length"),
        ListenerCase(300, (7, 0), 0, format_payload=b"head\0ignored", length_width=-0x80000000),
    ))
    return ripple, listener


def relocated_programs(exe, obj):
    assert sha256(exe).hexdigest() == TARGET_SHA256
    owner = exe[RAW_BIAS + OWNER[0]:RAW_BIAS + OWNER[1]]
    assert len(owner) == 3376 and sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(exe)["pointers"]
    owner_le = dict(pointers.between(*OWNER))
    assert len(owner_le) == 217
    verify_context(obj)
    mixed, placed_le = bytearray(owner), dict(owner_le)
    placed_sites = set()
    for name, start, stop, dest in SECTIONS:
        cut, refs = bind_section(obj, name, dest, {})
        end = dest + len(cut)
        assert len(cut) == stop - start and placed_sites.isdisjoint(range(dest, end))
        placed_sites.update(range(dest, end))
        verify_leaf_relocations(cut, refs, pointers, dest, code_bindings={})
        for site in tuple(placed_le):
            if dest <= site < end:
                del placed_le[site]
        placed_le.update((dest + off, value + 0x80000) for off, value in refs.items())
        mixed[dest - OWNER[0]:end - OWNER[0]] = cut
    assert placed_sites == {site for dest, end, _, _ in CUTS.values() for site in range(dest, end)}
    assert mixed == owner and placed_le == owner_le
    native, _ = bind_leaf_details(obj, PUBLIC, DATA, address=HELPER, functions=FUNCTIONS)
    assert len(native) == MODEL["size"] == 584
    assert native[:1] == bytes.fromhex("55") and native[-2:] == bytes.fromhex("5dc3")
    return owner, bytes(mixed), native


def ripple_model(case):
    trace = [("read", FLAG, 1, case.flags)]
    out_flags, pixels = case.flags, case.pixels
    regs = list(INPUT)
    eflags = test_flags(INPUT_FLAGS, case.flags & 4)
    regs[0] = case.flags & 4
    called = False
    if case.flags & 4:
        out_flags = case.flags if case.next_flags is None else case.next_flags
        pixels = case.pixels if case.next_pixels is None else case.next_pixels
        trace.extend((("read", FLAG, 1, out_flags), ("read", PIXELS, 4, pixels)))
        out_flags &= ~4
        trace.append(("write", FLAG, 1, out_flags))
        regs[0], regs[4] = out_flags, pixels
        eflags = test_flags(eflags, pixels)
        pixels = pixels if case.late_pixels is None else case.late_pixels
        if regs[4] != 0:
            called = True
            trace.append(("call", "ripple", (regs[4],), ()))
            out_flags = out_flags if case.callback_flags is None else case.callback_flags
            pixels = pixels if case.callback_pixels is None else case.callback_pixels
            regs[0], eflags = RIPPLE_RESULT, RIPPLE_FLAGS
    return trace, {FLAG: (1, out_flags), PIXELS: (4, pixels)}, tuple(regs), eflags, called


def format_label(case, ordinal):
    payload = f"(Player {ordinal}'s view)".encode() if case.format_payload is None else case.format_payload
    return payload + bytes(1)


def listener_model(case):
    formatted = format_label(case, case.ordinal)
    width = case.width if case.length_width is None else case.length_width
    visible = formatted if case.length_payload is None else case.length_payload + b"\0"
    length = len(formatted.split(b"\0", 1)[0]) if case.synthetic_length is None else case.synthetic_length
    x = raw(signed(width) // 2 - length * 4)
    trace = [
        ("call", "format", (), (STATUS, FORMAT, case.ordinal)),
        ("call", "length", (STATUS,), (STATUS, 0), formatted.split(b"\0", 1)[0]),
        ("read", WIDTH, 4, raw(width)),
        ("call", "draw", (x, 0, 24, 0xffffffff), (STATUS, 0), visible.split(b"\0", 1)[0]),
    ]
    if case.draw_payload is not None:
        visible = case.draw_payload + b"\0"
    if case.draw_width is not None:
        width = case.draw_width
    return trace, formatted, visible, width


def replay(label, program, case, exe, private):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x321000)
    cpu.mem_map(STACK, 0x1000)
    cpu.reg_write(UC_X86_REG_ESP, SP)
    cpu.reg_write(UC_X86_REG_EFLAGS, INPUT_FLAGS)
    for reg, value in zip(GPRS, INPUT):
        cpu.reg_write(reg, value)

    def setval(address, value, size):
        cpu.mem_write(address, raw(value, size).to_bytes(size, "little"))

    def get(address, size=4):
        return int.from_bytes(cpu.mem_read(address, size), "little")

    def regs():
        return tuple(cpu.reg_read(reg) for reg in GPRS)

    def byte_string():
        return bytes(cpu.mem_read(STATUS, 96)).split(b"\0", 1)[0]

    def full_pattern(start, size):
        return bytes((start + off * 57 + 37) & 255 for off in range(size))

    frame = bytearray(full_pattern(SP, 0x80))
    frame[:4] = dword(0x7abc0000)
    frame[0x54:0x6c] = b"".join(dword(value) for value in (INPUT[6], INPUT[5], INPUT[4], INPUT[2], INPUT[1], CALLER))
    expected_stack = bytearray(full_pattern(STACK, 0x1000))
    expected_stack[SP - STACK:SP - STACK + len(frame)] = frame
    cpu.mem_write(STACK, bytes(expected_stack))

    dest, end, start, stop = CUTS[label]
    if private:
        cpu.mem_write(HELPER, program)
        cpu.mem_write(CALLER, b"\xe8" + pack("<i", HELPER - CALLER - 5))
        entry, finish = CALLER, CALLER + 5
        focus_entry, focus_end = HELPER + start, HELPER + stop
    else:
        cpu.mem_write(OWNER[0], program)
        entry, finish = (dest if label == "ripple" else dest - 1), end
        focus_entry, focus_end = dest, end
        if label == "listener":
            cpu.reg_write(UC_X86_REG_EDI, case.ordinal)

    if label == "ripple":
        seed = {FLAG: (1, case.flags), PIXELS: (4, case.pixels)}
        expected_trace, state, end_regs, end_flags, called = ripple_model(case)
    else:
        seed = {FLAG: (1, 0x80), PIXELS: (4, 0x2c0000), WIDTH: (4, case.width)}
        expected_trace, formatted, visible, final_width = listener_model(case)
        state = dict(seed)
        state[WIDTH] = (4, final_width)

    chain = case.chain if label == "listener" else ()
    seed.update({SECTOR: (2, 2), VISIBILITY: (1, 4), MODE: (1, 3), LENGTH: (1, 0),
                 COUNT: (2, 2 if label == "listener" else 1),
                 LISTENER: (2, case.listener if label == "listener" else 3),
                 LOCAL: (2, 1), FIRST: (2, chain[0] if chain else -1)})
    for i, slot in enumerate(chain):
        seed[NEXT + 2 * slot] = (2, chain[i + 1] if i + 1 < len(chain) else -1)
    guards = {}
    for address, size in ((FLAG, 1), (PIXELS, 4), (WIDTH, 4), (STATUS, 96), (FORMAT, len(FMT_TEXT) + 1)):
        guards[address] = (address - 7, bytearray(full_pattern(address - 7, size + 14)))
        cpu.mem_write(address - 7, bytes(guards[address][1]))
    format_raw = RAW_DATA_BIAS + FORMAT
    format_bytes = exe[format_raw:format_raw + len(FMT_TEXT) + 1]
    assert format_bytes == FMT_TEXT + bytes(1)
    cpu.mem_write(FORMAT, format_bytes)
    for address, (size, value) in seed.items():
        setval(address, value, size)

    callbacks = {description[0]: (name, description[1:]) for name, description in CALLS.items()}
    code_rets = {}
    for address, (name, (ret_site, owner_return, private_return, _)) in callbacks.items():
        ret_instruction = b"\xc2\x08\0" if name == "draw" else b"\xc3"
        assert exe[RAW_BIAS + ret_site:RAW_BIAS + ret_site + len(ret_instruction)] == ret_instruction
        cpu.mem_write(address, ret_instruction)
        code_rets[HELPER + private_return if private else owner_return] = name

    body_sp = SP - (8 if private else 0)
    trace, stack, shadow, frame_reads, frame_writes, background = [], [], [], [], [], []
    begin_state, end_state = [], []
    active = label == "ripple" and not private
    scratch0 = int.from_bytes(frame[0x4c:0x50], "little")
    ordinal_push = HELPER + 0x202 if private else dest - 1
    model_phase = seed[COUNT][1]

    def memory(uc, access, address, size, value, _):
        pc = uc.reg_read(UC_X86_REG_EIP)
        mode = "read" if access == UC_MEM_READ else "write"
        value = get(address, size) if mode == "read" else raw(value, size)
        if STACK <= address < STACK + 0x1000:
            if SP <= address:
                assert address + size <= SP + 0x54
                if mode == "read":
                    frame_reads.append((address - SP, size, value))
                else:
                    frame_writes.append((address - SP, size, value))
                return
            if private and address in (SP - 4, SP - 8):
                shadow.append((pc, mode, address - SP, size, value))
                return
            assert active or label == "listener" and pc == ordinal_push
            member = code_rets.get(value) if size == 4 and (pc in callbacks or pc + 5 == value) else None
            stack.append((mode, address - body_sp, size, ("return", member) if member else value))
            return
        event = (mode, address, size, value)
        (trace if active else background).append(event)

    def hook(uc, address, _size, _):
        nonlocal active
        if address == focus_entry:
            active = True
            begin_state.append((regs(), uc.reg_read(UC_X86_REG_EFLAGS)))
            assert uc.reg_read(UC_X86_REG_ESP) == body_sp - (4 if label == "listener" else 0)
        if address == focus_end:
            end_state.append((regs(), uc.reg_read(UC_X86_REG_EFLAGS)))
            assert uc.reg_read(UC_X86_REG_ESP) == body_sp
            active = False
        if label == "ripple":
            if address == (HELPER + 0x011 if private else 0x2cf0e):
                if case.next_flags is not None:
                    setval(FLAG, case.next_flags, 1)
                if case.next_pixels is not None:
                    setval(PIXELS, case.next_pixels, 4)
            if address == (HELPER + 0x01e if private else 0x2cf1b):
                if case.late_flags is not None:
                    setval(FLAG, case.late_flags, 1)
                if case.late_pixels is not None:
                    setval(PIXELS, case.late_pixels, 4)
        if address not in callbacks:
            return

        assert active and begin_state
        name, (_, owner_return, private_return, outgoing) = callbacks[address]
        esp = uc.reg_read(UC_X86_REG_ESP)
        assert esp == body_sp - outgoing - 4
        ret = HELPER + private_return if private else owner_return
        assert get(esp) == ret
        assert bytes(uc.mem_read(ret - 5, 5)) == b"\xe8" + pack("<i", address - ret)
        args = tuple(get(esp + i) for i in range(4, outgoing + 4, 4))
        flags = uc.reg_read(UC_X86_REG_EFLAGS)
        if name == "ripple":
            trace.append(("call", name, (uc.reg_read(UC_X86_REG_EAX),), args))
            assert (flags ^ test_flags(INPUT_FLAGS, uc.reg_read(UC_X86_REG_ESI))) & (FLAGS_DEFINED & ~AF) == 0
            if case.callback_flags is not None:
                setval(FLAG, case.callback_flags, 1)
            if case.callback_pixels is not None:
                setval(PIXELS, case.callback_pixels, 4)
            uc.reg_write(UC_X86_REG_EAX, RIPPLE_RESULT)
            uc.reg_write(UC_X86_REG_EFLAGS, RIPPLE_FLAGS)
        elif name == "format":
            trace.append(("call", name, (), args))
            assert bytes(uc.mem_read(FORMAT, len(FMT_TEXT) + 1)) == FMT_TEXT + b"\0"
            assert (flags ^ begin_state[0][1]) & FLAGS_DEFINED == 0
            payload = format_label(case, signed(args[2]))
            uc.mem_write(args[0], payload)
            uc.reg_write(UC_X86_REG_EAX, len(payload) - 1)
            uc.reg_write(UC_X86_REG_EFLAGS, 0x8d7)
        elif name == "length":
            current = byte_string()
            trace.append(("call", name, (uc.reg_read(UC_X86_REG_EAX),), args, current))
            length_result = len(current) if case.synthetic_length is None else case.synthetic_length
            assert (flags ^ add_esp_flags(0x8d7, body_sp - 12, 12)) & FLAGS_DEFINED == 0
            if case.length_width is not None:
                setval(WIDTH, case.length_width, 4)
            if case.length_payload is not None:
                uc.mem_write(STATUS, case.length_payload + b"\0")
            uc.reg_write(UC_X86_REG_EAX, length_result)
            uc.reg_write(UC_X86_REG_EFLAGS, 0x8c7)
        else:
            registers = tuple(uc.reg_read(reg) for reg in DRAW_REGS)
            trace.append(("call", name, registers, args, byte_string()))
            assert (flags ^ test_flags(0x8c7, 0)) & (FLAGS_DEFINED & ~AF) == 0
            if case.draw_width is not None:
                setval(WIDTH, case.draw_width, 4)
            if case.draw_payload is not None:
                uc.mem_write(STATUS, case.draw_payload + b"\0")
            for reg, value in zip(DRAW_REGS, DRAW_CLOBBERS):
                uc.reg_write(reg, value)
            uc.reg_write(UC_X86_REG_EFLAGS, DRAW_FLAGS)

    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory)
    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.emu_start(entry, finish, count=300)
    assert cpu.reg_read(UC_X86_REG_EIP) == finish and cpu.reg_read(UC_X86_REG_ESP) == SP
    if not private:
        end_state.append((regs(), cpu.reg_read(UC_X86_REG_EFLAGS)))
    assert len(begin_state) == len(end_state) == 1
    assert trace == expected_trace, (case, private, trace, expected_trace)

    def expect_stack_write(offset, value):
        at = body_sp - STACK + offset
        expected_stack[at:at + 4] = dword(value)

    def expect_return(name):
        _, _, orig, priv, outgoing = CALLS[name]
        off = -outgoing - 4
        expect_stack_write(off, HELPER + priv if private else orig)
        return [("write", off, 4, ("return", name)), ("read", off, 4, ("return", name))]

    expected_stack_trace = []
    if label == "ripple":
        if called:
            expected_stack_trace.extend(expect_return("ripple"))
        assert end_state[0][0] == end_regs
        assert (end_state[0][1] ^ end_flags) & (FLAGS_DEFINED if called else FLAGS_DEFINED & ~AF) == 0
    else:
        for off, value in ((-4, case.ordinal), (-8, FORMAT), (-12, STATUS)):
            expected_stack_trace.append(("write", off, 4, value))
            expect_stack_write(off, value)
        expected_stack_trace.extend(expect_return("format"))
        for off, value in ((-4, 0), (-8, STATUS)):
            expected_stack_trace.append(("write", off, 4, value))
            expect_stack_write(off, value)
        expected_stack_trace.extend(expect_return("length"))
        expected_stack_trace.extend(expect_return("draw"))
        eax, edx, ebx, ecx = DRAW_CLOBBERS
        assert end_state[0][0] == (eax, ebx, ecx, edx, *begin_state[0][0][4:])
        assert (end_state[0][1] ^ DRAW_FLAGS) & FLAGS_DEFINED == 0
    assert stack == expected_stack_trace, (label, case, private, stack, expected_stack_trace)

    if private:
        assert shadow == [(CALLER, "write", -4, 4, CALLER + 5),
                          (HELPER, "write", -8, 4, INPUT[6]),
                          (HELPER + 0x246, "read", -8, 4, INPUT[6]),
                          (HELPER + 0x247, "read", -4, 4, CALLER + 5)]
        expected_stack[SP - STACK - 8:SP - STACK] = dword(INPUT[6]) + dword(CALLER + 5)
        prefix = [("read", FLAG, 1, 0x80)] if label == "listener" else []
        prefix += [("read", SECTOR, 2, 2), ("read", VISIBILITY, 1, 4), ("read", SECTOR, 2, 2),
                   ("read", MODE, 1, 3), ("read", LENGTH, 1, 0), ("read", COUNT, 2, model_phase)]
        expected_reads = [(0, 2, 0), (0, 2, 0)]
        expected_writes = []
        if label == "listener":
            prefix.extend((("read", LISTENER, 2, raw(case.listener, 2)), ("read", LOCAL, 2, 1),
                           ("read", FIRST, 2, raw(chain[0] if chain else -1, 2)),
                           ("read", LISTENER, 2, raw(case.listener, 2))))
            for i, slot in enumerate(chain[:case.ordinal - 1]):
                prefix.append(("read", NEXT + 2 * slot, 2, raw(chain[i + 1] if i + 1 < len(chain) else -1, 2)))
            expected_reads.extend((0x4c, 4, i) for i in range(1, case.ordinal + 1))
            expected_writes.extend((0x4c, 4, i) for i in range(1, case.ordinal + 1))
            expected_stack[SP - STACK + 0x4c:SP - STACK + 0x50] = dword(case.ordinal)
        assert background == prefix, (label, case, background, prefix)
        assert frame_reads == expected_reads and frame_writes == expected_writes
        assert cpu.reg_read(UC_X86_REG_EBP) == INPUT[6]
        if label == "listener":
            assert regs() == (*end_state[0][0][:-1], INPUT[6])
            assert (cpu.reg_read(UC_X86_REG_EFLAGS) ^ end_state[0][1]) & FLAGS_DEFINED == 0
    else:
        assert not shadow and not frame_reads and not frame_writes and not background
        assert get(SP + 0x4c) == scratch0
    assert bytes(cpu.mem_read(STACK, 0x1000)) == expected_stack

    final_data = {address: data for address, data in seed.items()}
    final_data.update(state)
    for address, (size, value) in final_data.items():
        assert get(address, size) == raw(value, size), (address, size, value)
    expected_bytes = {FORMAT: FMT_TEXT + b"\0"}
    if label == "listener":
        payload = bytearray(full_pattern(STATUS - 7, 110)[7:103])
        payload[:len(formatted)] = formatted
        if case.length_payload is not None:
            middle = case.length_payload + b"\0"
            payload[:len(middle)] = middle
        payload[:len(visible)] = visible
        expected_bytes[STATUS] = bytes(payload)
    for address, (base, expected) in guards.items():
        if address in final_data:
            size, value = final_data[address]
            expected[7:7 + size] = raw(value, size).to_bytes(size, "little")
        if address in expected_bytes:
            data = expected_bytes[address]
            expected[7:7 + len(data)] = data
        assert bytes(cpu.mem_read(base, len(expected))) == expected, (label, case, hex(address))
    return trace, stack, end_state[0]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    exe = args.reference.read_bytes()
    original, placed, private = relocated_programs(exe, args.object.read_bytes())
    ripple, listener = fixtures()
    for label, cases in (("ripple", ripple), ("listener", listener)):
        for case in cases:
            native = replay(label, original, case, exe, False)
            assert replay(label, placed, case, exe, False) == native
            assert replay(label, private, case, exe, True)[:2] == native[:2]
    ripple_calls = sum(ripple_model(case)[-1] for case in ripple)
    print(f"PASS: {len(ripple)} ripple and {len(listener)} listener original/placed/full-private CALL triples")
    print(f"Callbacks: {ripple_calls} ripple; {len(listener)} each of sprintf, strlen and draw per replay kind")
    print("Pinned RET/RET8 stubs, ordered data and stack operations, defined state, owner frame and shadow return")


if __name__ == "__main__":
    main()
