"""Replay all five coordinate products through the owner and a native private CALL."""
from argparse import ArgumentParser
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from random import Random
from struct import pack

from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from le_fixups import read_le_fixups
from bind_render_gameplay_coordinates import DATA, SECTIONS, bind_section, verify_context
from verify_c_leaf import TARGET_SHA256, bind_leaf_details, verify_leaf_relocations

DATA_BASE=0x80000
OWNER,PHASE,RAW_BIAS=(0x2c48d,0x2d1bd),(0x2c4d0,0x2c599),0x25600
OWNER_SHA='661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971'
SHA=TARGET_SHA256
PUBLIC='render_gameplay_coordinates_'
ISLANDS=(0x2c4e6,0x2c50f,0x2c538,0x2c561,0x2c58a)

STACK, F, CALLER, HELPER = 0x3ff000, 0x3ff400, 0x2e46f, 0x2c48d
GPRS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
INPUT = (0xb4ce8d29, 0x9eab72f1, 0x8c4f59d6, 0xf31c72ea, 0x397a1c92, 0xce185b74, 0xa6d8e72c)
FLAGS, ARITH, MASK = 0xed7, 0x8d5, 0xffffffff
COORDS = ("x", "y", "z", "horizon", "zoom")
HOMES = {"x": 0x14, "y": 0x10, "z": 8, "horizon": 0x0c}


def signed(x):
    return ((x & MASK) ^ 0x80000000) - 0x80000000


def word(x):
    return pack("<I", x & MASK)


def add_flags(left, right, before=FLAGS):
    left, right = left & MASK, right & MASK
    total = left + right
    result = total & MASK
    arithmetic = ((1 if total > MASK else 0) |
                  (4 if (result & 255).bit_count() % 2 == 0 else 0) |
                  ((left ^ right ^ result) & 0x10) |
                  (0x40 if result == 0 else 0) |
                  ((result >> 24) & 0x80) |
                  (((~(left ^ right) & (left ^ result)) >> 20) & 0x800))
    return before & ~ARITH | arithmetic


@dataclass(frozen=True)
class Case:
    index: int
    current: tuple[int, ...]
    before: tuple[int, ...]
    after: tuple[int, ...]
    fractions: tuple[int, ...]


def cases():
    limits = (0, 1, 0x7fff, 0x10000, 0xffffffff, 0x80000000, 0x7fffffff, 0x80000001)
    for index in (0, 1, 7, 15):
        for row in range(len(limits)):
            for stride in range(1, 5):
                yield Case(index, *(tuple(limits[(row + k * stride + shift) % len(limits)] for k in range(5))
                                    for shift in (0, 1, 3, 5)))
    rng = Random(0x2c4d0)
    for _ in range(64):
        yield Case(rng.randrange(16), *(tuple(rng.getrandbits(32) for _ in COORDS) for _ in range(4)))


def expected(case):
    """Use arbitrary-precision scalar products and an independent chronological trace."""
    inputs, outputs = {}, {}
    for i, name in enumerate(COORDS):
        current, previous = DATA["_player_" + name] + case.index * 4, DATA["_previous_" + name] + case.index * 4
        inputs["current_" + name] = ("read", current, 4, case.current[i])
        inputs["before_" + name] = ("read", previous, 4, case.before[i])
        inputs["after_" + name] = ("read", previous, 4, case.after[i])
        inputs["fraction_" + name] = ("read", DATA["_smoothratio"], 4, case.fractions[i])
        scaled = ((signed(case.current[i] - case.before[i]) * signed(case.fractions[i])) >> 16) & MASK
        value = (case.after[i] + scaled) & MASK
        outputs[name] = (value, scaled)
        if name in HOMES:
            inputs["store_" + name] = ("write", F + HOMES[name], 4, value)
    order = (
        "current_x before_x fraction_x after_x before_y "
        "current_y fraction_y store_x after_y before_z "
        "current_z fraction_z store_y after_z store_z "
        "current_horizon before_horizon fraction_horizon after_horizon before_zoom "
        "current_zoom fraction_zoom store_horizon after_zoom"
    ).split()
    zoom, scaled_zoom = outputs["zoom"]
    return ([inputs[item] for item in order], scaled_zoom, zoom,
            add_flags(case.after[-1], scaled_zoom))


def programs(exe, obj):
    assert sha256(exe).hexdigest() == SHA
    owner = exe[RAW_BIAS + OWNER[0]:RAW_BIAS + OWNER[1]]
    assert sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(exe)["pointers"]
    old_le = dict(pointers.between(*OWNER))
    assert len(old_le) == 217
    verify_context(obj)
    sections=SECTIONS
    def bind(name,address):return bind_section(obj,name,address,{})
    placed, placed_le = bytearray(owner), dict(old_le)
    selected = set()
    for name, lo, hi, dest in sections:
        body, refs = bind(name, dest)
        assert len(body) == hi - lo
        owner_begin, end = dest - OWNER[0], dest + len(body)
        assert not selected.intersection(range(dest, end))
        selected.update(range(dest, end))
        verify_leaf_relocations(body, refs, pointers, dest, code_bindings={})
        for at in tuple(placed_le):
            if dest <= at < end:
                del placed_le[at]
        placed_le.update((dest + at, value + DATA_BASE) for at, value in refs.items())
        placed[owner_begin:owner_begin + len(body)] = body
    assert placed == owner and placed_le == old_le and len(selected) == 162
    private, _ = bind_leaf_details(obj, PUBLIC, DATA, address=HELPER, functions={})
    assert len(private) == 206 and private[:3].hex() == "5789f1" and private[-2:].hex() == "5fc3"
    at = PHASE[0] - OWNER[0]
    stop = PHASE[1] - OWNER[0]
    return owner[at:stop], bytes(placed[at:stop]), private


def caller_bytes(exe):
    machine = Cs(CS_ARCH_X86, CS_MODE_32)
    call = exe[RAW_BIAS + CALLER:RAW_BIAS + CALLER + 5]
    parsed, = machine.disasm(call, CALLER)
    assert parsed.mnemonic == "call" and parsed.op_str == hex(HELPER)
    printf = exe[RAW_BIAS + 0x635bb:RAW_BIAS + 0x635bb + 641]
    cleanup, = (i for i in machine.disasm(printf, 0x635bb) if i.mnemonic == "add" and i.op_str == "esp, 0x4c")
    assert cleanup.bytes.hex() == "83c44c"
    return call + bytes(cleanup.bytes), cleanup.address


def replay(program, case, read_sites, caller, private=False):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x1000, 0x31f000)
    cpu.mem_map(STACK, 0x1000)
    register_inputs = (*INPUT[:4], case.index, *INPUT[5:])
    for reg, value in zip(GPRS, register_inputs):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EFLAGS, FLAGS)
    cpu.reg_write(UC_X86_REG_ESP, F + 8 if private else F)
    # The reference owner's F+0/F+4 values and every other frame byte are guarded.
    stack_pattern = bytearray((i * 29 + 17) & 255 for i in range(0x1000))
    cpu.mem_write(STACK, bytes(stack_pattern))
    trace, scaled, zoom, flags = expected(case)
    observed, shadow, primitive_hits = [], [], []
    read_events = [event for event in trace if event[0] == "read"]
    assert len(read_events) == len(read_sites) == 20
    base = HELPER + 3 if private else PHASE[0]
    wanted_reads = {base + off: event for off, event in zip(read_sites, read_events)}
    island_sites = {base + at - PHASE[0] for at in ISLANDS}
    bounds = (HELPER, CALLER, CALLER + 5) if private else (PHASE[0], PHASE[0], PHASE[1])
    cpu.mem_write(bounds[0], program)
    if private:
        cpu.mem_write(CALLER, caller)

    def snapshot():
        return tuple(cpu.reg_read(reg) for reg in GPRS), cpu.reg_read(UC_X86_REG_EFLAGS)

    addresses = sorted({event[1] for event in read_events})
    guards = {address: bytearray((i * 13 + n * 41 + 3) & 255 for i in range(12))
              for n, address in enumerate(addresses)}
    for address, pattern in guards.items():
        cpu.mem_write(address - 4, bytes(pattern))

    body_exit = []

    def on_code(uc, address, _size, _):
        if address in wanted_reads:
            _, at, _, value = wanted_reads[address]
            uc.mem_write(at, word(value))
            guards[at][4:8] = word(value)
        if address in island_sites:
            primitive_hits.append(address - base)
        if private and address == HELPER + 204:
            assert uc.reg_read(UC_X86_REG_ESP) == F
            body_exit.append(snapshot())

    def on_mem(uc, access, address, size, value, _):
        name = "read" if access == UC_MEM_READ else "write"
        value = int.from_bytes(uc.mem_read(address, size), "little") if name == "read" else value & MASK
        if private and address in (F, F + 4):
            shadow.append((uc.reg_read(UC_X86_REG_EIP), name, address - F, size, value))
        else:
            observed.append((name, address, size, value))

    cpu.hook_add(UC_HOOK_CODE, on_code)
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem)
    cpu.emu_start(bounds[1], bounds[2], count=80)
    assert cpu.reg_read(UC_X86_REG_EIP) == bounds[2]
    after = snapshot()
    terminal = body_exit[0] if private else after
    expected_body = (scaled, case.fractions[-1], case.index if private else INPUT[2], zoom, case.index,
                     case.before[-1], INPUT[6] if private else case.before[2])
    assert terminal[0] == expected_body and terminal[1] == flags
    assert observed == trace and primitive_hits == [at - PHASE[0] for at in ISLANDS]
    for name, at, size, value in trace:
        if name == "write":
            assert size == 4
            stack_pattern[at - STACK:at - STACK + size] = word(value)

    if private:
        assert len(body_exit) == 1 and cpu.reg_read(UC_X86_REG_ESP) == F + 8
        assert after == ((*expected_body[:5], INPUT[5], expected_body[6]), flags)
        assert shadow == [(CALLER, "write", 4, 4, CALLER + 5),
                          (HELPER, "write", 0, 4, INPUT[5]),
                          (HELPER + 204, "read", 0, 4, INPUT[5]),
                          (HELPER + 205, "read", 4, 4, CALLER + 5)]
        stack_pattern[F - STACK:F - STACK + 8] = word(INPUT[5]) + word(CALLER + 5)
        cpu.emu_start(CALLER + 5, CALLER + len(caller), count=1)
        assert cpu.reg_read(UC_X86_REG_EIP) == CALLER + len(caller)
        assert cpu.reg_read(UC_X86_REG_ESP) == F + 0x54
        assert snapshot() == (after[0], add_flags(F + 8, 0x4c, flags))
    else:
        assert cpu.reg_read(UC_X86_REG_ESP) == F and not shadow
    assert bytes(cpu.mem_read(STACK, 0x1000)) == stack_pattern
    assert all(bytes(cpu.mem_read(at - 4, len(pattern))) == pattern for at, pattern in guards.items())
    return observed, terminal


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    exe, obj = args.reference.read_bytes(), args.object.read_bytes()
    original, placed, private = programs(exe, obj)
    pointers = read_le_fixups(exe)["pointers"]
    machine = Cs(CS_ARCH_X86, CS_MODE_32)
    read_sites = [i.address - PHASE[0] for i in machine.disasm(original, PHASE[0])
                  if pointers.between(i.address, i.address + i.size)]
    caller, cleanup_addr = caller_bytes(exe)
    count = 0
    for case in cases():
        baseline = replay(original, case, read_sites, caller)
        assert replay(placed, case, read_sites, caller) == baseline
        assert replay(private, case, read_sites, caller, private=True)[0] == baseline[0]
        count += 1
    assert count == 192
    print("PASS: 192 scalar/original/placed/full private CALL triples; 5 original arithmetic islands per execution.")
    print("20 ordered DATA reads, 4 frame stores, wrapped products and zoom EDX result; guarded native EDI/RET/76-byte cleanup.")



if __name__ == "__main__":
    main()
