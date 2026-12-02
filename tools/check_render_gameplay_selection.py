"""Check selected renderer split-view instructions and their private calling convention."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI,
    UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
)

from bind_render_gameplay_selection import DATA, FUNCTIONS, MODEL, SECTIONS, bind_section, verify_context
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations

RAW_BIAS, DATA_BASE = 0x25600, 0x80000
OWNER, OWNER_END = 0x2c48d, 0x2d1bd
OWNER_SHA = "661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971"
PHASE, GUARD, PHASE_END = 0x2c5e0, 0x2c7d9, 0x2c7e6
DISTANCE, DISTANCE_END = 0x2c6a0, 0x2c6b3
MAP_EXIT, SINGLE_EXIT, SPLIT_EXIT, HIDDEN_EXIT = 0x2cefe, 0x2ca42, 0x2ca35, 0x2ca24
PRIVATE, ADAPTER = 0x310100, 0x310000
CALLER, STACK_PAGE = 0x330100, 0x340000
FRAME, FRAME_SIZE = STACK_PAGE + 0x800, 0x54
RETURN = CALLER + 5
CLEANUP = bytes.fromhex("8d642454")  # LEA ESP,[ESP+0x54] preserves the return flags
WINNER, FOCUS_Y, FOCUS_X, ROUNDS = 0x40, 0x44, 0x48, 0x4c
INT_MIN = -(1 << 31)
REGS = {
    "eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX,
    "edx": UC_X86_REG_EDX, "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI,
    "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP,
}
INITIAL = {
    "eax": 0xababcdcd, "ebx": 0x12123456, "ecx": 0x23456789, "edx": 0x3456789a,
    "esi": 0x814f00dc, "edi": 0x452376aa, "ebp": 0x98543210, "esp": FRAME,
}
FLAGS = 0x0ed7
CF, PF, AF, ZF, SF, OF = 0x001, 0x004, 0x010, 0x040, 0x080, 0x800
STATUS = CF | PF | AF | ZF | SF | OF
CONTROL = FLAGS & ~STATUS
LOGIC_MASK, SHIFT_MASK = 0xffffffff ^ AF, 0xffffffff ^ (AF | OF)
AXES = ("x", "y", "z", "angle", "horizon")
COUNT, NETWORK, BACKEND = "player_count", "network_enabled", "video_backend"
FIRST, NEXT = "first_player", "next_player"
VISIBLE, AGE = "player_in_split_view", "viewport_age"
WIDTHS = {COUNT: 2, NETWORK: 1, BACKEND: 1, FIRST: 2, NEXT: 2, VISIBLE: 1, AGE: 4}
WIDTHS.update({kind + "_" + axis: (2 if axis == "angle" else 4)
               for kind in ("player", "previous") for axis in AXES})
SCALARS = {COUNT, NETWORK, BACKEND, FIRST}
GLOBAL_KEYS = {(DATA_BASE + DATA["_" + name] + index * width, width): (name, index)
               for name, width in WIDTHS.items() for index in range(1 if name in SCALARS else 16)}
STACK_SEED = bytes((i * 73 + 43) & 0xff for i in range(0x1000))


@dataclass(frozen=True)
class Case:
    name: str
    links: tuple
    focus: int = 15
    winner: int = 7
    mode: int = 0
    count: int | None = None
    network: int = 0
    backend: int = 2
    terminal: int = -1
    coords: tuple = ()
    ages: tuple = ()
    movements: tuple = ()
    count_again: int | None = None
    late_x: tuple | None = None
    late_age: tuple | None = None


CASES = (
    Case("map-before-count", (15, 2), mode=2, network=0x80),
    Case("negative-count", (15, 2), count=-32768),
    Case("zero-count", (), count=0),
    Case("one-player", (15,)),
    Case("network-short-circuit", (15, 2), network=0x80),
    Case("all-visible", (15, 0, 8, 2), backend=0xff, terminal=-3),
    Case("all-visible-empty", (), count=2, backend=0, terminal=-32768),
    Case("scored-empty-retained", (), count=2, terminal=-32768),
    Case("strict-tie", (15, 5, 9), ages=((5, 1), (9, 1))),
    Case("int-min-retains-incoming-winner", (15, 3), ages=((3, 0x20000),)),
    Case("wrap-coordinate-subtraction", (15, 3, 4), coords=(
        (15, 0x7fffffff, -0x80000000), (3, -0x80000000, 0x7fffffff),
        (4, -0x80000000, -1),
    )),
    Case("distance-motion-age-matrix", (15, 7, 3, 14, 2, 4, 8, 6, 5, 1, 10, 12, 0, 13, 11, 9),
         coords=((7, 511, 0), (3, 512, 0), (14, 516, 0), (2, 8191, 127),
                 (4, 8192, 0), (8, 8192, 64), (6, 1 << 21, 1 << 21),
                 (5, INT_MIN, INT_MIN), (1, 1 << 22, 0)),
         ages=((15, 0x7fffffff), (7, 1), (3, 2), (14, -1), (2, -2), (4, 0x7fffffff),
               (8, -0x7fffffff), (6, -0x1234567), (5, 0x4000), (1, 0x20000), (0, 0)),
         movements=((7, "x"), (3, "y"), (14, "z"), (2, "angle"), (4, "horizon"))),
    Case("live-rereads", (15, 7, 3, 1), count=3, count_again=4,
         coords=((7, 512, 0), (3, 8192, 0), (1, 516, 0)),
         ages=((7, 2), (3, 1), (1, 3), (15, 100)),
         late_x=(7, 40960), late_age=(15, 0x7ffffff0)),
)


def unsigned(value, width=4):
    return value & ((1 << (width * 8)) - 1)


def signed(value, width=4):
    sign = 1 << (width * 8 - 1)
    return (value & (sign - 1)) - (value & sign)


def status(value, width=4):
    value = unsigned(value, width)
    return ((ZF if value == 0 else 0) | (SF if value & (1 << (width * 8 - 1)) else 0)
            | (PF if (value & 0xff).bit_count() % 2 == 0 else 0))


def cmp_flags(left, right, width=4):
    sign = 1 << (width * 8 - 1)
    left, right = unsigned(left, width), unsigned(right, width)
    value = left - right
    return (CONTROL | status(value, width) | (CF if left < right else 0)
            | (AF if (left ^ right ^ value) & 0x10 else 0)
            | (OF if (left ^ right) & (left ^ value) & sign else 0))


def stack_seed(case):
    stack = bytearray(STACK_SEED)
    pack_into("<I", stack, FRAME - STACK_PAGE, 0xfedc0000 | case.focus)
    pack_into("<i", stack, FRAME - STACK_PAGE + WINNER, case.winner)
    return bytes(stack)


def seed_globals(case):
    assert len(set(case.links)) == len(case.links) and all(0 <= i < 16 for i in case.links)
    assert case.terminal < 0 and 0 <= case.focus < 16 and 0 <= case.winner < 16
    values = {
        (COUNT, 0): len(case.links) if case.count is None else case.count,
        (NETWORK, 0): case.network, (BACKEND, 0): case.backend,
        (FIRST, 0): case.links[0] if case.links else case.terminal,
    }
    values.update({(NEXT, slot): -231 for slot in range(16)})
    values.update({(NEXT, slot): link for slot, link in zip(case.links, (*case.links[1:], case.terminal))})
    coords = {slot: (x, y) for slot, x, y in case.coords}
    ages, movements = dict(case.ages), dict(case.movements)
    for slot in range(16):
        values[(VISIBLE, slot)] = (slot * 41 + 0x70) & 0xff
        values[(AGE, slot)] = ages.get(slot, 1)
        x, y = coords.get(slot, (0, 0))
        for axis, value in zip(AXES, (x, y, -18765 + slot * 3, -321 + slot * 2, 200 + slot)):
            values[("player_" + axis, slot)] = value
            previous = value ^ 1 if movements.get(slot) == axis else value
            values[("previous_" + axis, slot)] = previous
    return values


def scalar(case):
    """Ordered effects of the selection algorithm over the fixture's data and frame."""
    memory = seed_globals(case)
    start = FRAME - STACK_PAGE
    frame = bytearray(stack_seed(case)[start:start + FRAME_SIZE])
    trace, distances, scores, shadow = [], [], [], []

    def data(name, index=0):
        value = memory[name, index]
        trace.append(("read", name, index, WIDTHS[name], unsigned(value, WIDTHS[name])))
        return value

    def store(name, index, value, event="write"):
        memory[name, index] = value
        trace.append((event, name, index, WIDTHS[name], unsigned(value, WIDTHS[name])))

    def frame_read(offset, width=4):
        value = int.from_bytes(frame[offset:offset + width], "little", signed=True)
        trace.append(("read", "frame", offset, width, unsigned(value, width)))
        return value

    def frame_write(offset, value):
        pack_into("<I", frame, offset, unsigned(value))
        trace.append(("write", "frame", offset, 4, unsigned(value)))

    def walk():
        slot = data(FIRST)
        while slot >= 0:
            yield slot
            slot = data(NEXT, slot)

    def scored_routes():
        for slot in walk():
            store(VISIBLE, slot, 0)
        focus = frame_read(0, 2)
        store(VISIBLE, focus, 1)
        focus_x = data("player_x", focus)
        frame_write(FOCUS_Y, data("player_y", focus))
        if case.count_again is not None:
            store(COUNT, 0, case.count_again, "mutate")
        count = data(COUNT)
        frame_write(FOCUS_X, focus_x)
        frame_write(ROUNDS, count // 4 + 1)
        late_x, late_age = case.late_x, case.late_age
        while frame_read(ROUNDS) > 0:
            best = INT_MIN
            shadow.append(best)
            for slot in walk():
                if data(VISIBLE, slot):
                    continue
                focus_x, focus_y = frame_read(FOCUS_X), frame_read(FOCUS_Y)
                dy = signed(data("player_y", slot) - focus_y)
                dx = signed(data("player_x", slot) - focus_x)
                distance = signed((dx * dx + dy * dy) >> 12)
                distances.append((slot, dx, dy, distance))
                divisor = max(64, min(16384, distance))
                score = signed((1048576 // divisor) * data(AGE, slot))
                if late_x is not None and slot == late_x[0]:
                    store("player_x", slot, late_x[1], "mutate")
                    late_x = None
                for axis in AXES:
                    if data("player_" + axis, slot) != data("previous_" + axis, slot):
                        score = signed(2 * score)
                        break
                scores.append((slot, score, best))
                if score > best:
                    best = score
                    shadow.append(best)
                    frame_write(WINNER, slot)
            for slot in walk():
                increase = data(AGE, slot) // 8 + 1
                if late_age is not None and slot == late_age[0]:
                    store(AGE, slot, late_age[1], "mutate")
                    late_age = None
                store(AGE, slot, signed(data(AGE, slot) + increase))
            winner, rounds = frame_read(WINNER), frame_read(ROUNDS)
            store(AGE, winner, 0)
            frame_write(ROUNDS, rounds - 1)
            store(VISIBLE, winner, 1)

    if case.mode == 2:
        exit_pc, result, owner_eax, flags, mask = MAP_EXIT, -32769, case.mode, cmp_flags(case.mode, 2), 0xffffffff
    else:
        count = data(COUNT)
        network = data(NETWORK) if count > 1 else None
        if count <= 1 or network:
            cmp = cmp_flags(count, 1) if network is None else cmp_flags(network, 0, 1)
            exit_pc, result, owner_eax, flags, mask = SINGLE_EXIT, -32770, count, cmp, 0xffffffff
        else:
            if data(BACKEND) == 2:
                scored_routes()
            else:
                for slot in walk():
                    store(VISIBLE, slot, 1)
            result = data(FIRST)
            frame_write(ROUNDS, 0)
            exit_pc, owner_eax, flags, mask = SPLIT_EXIT, 0, CONTROL | status(0), LOGIC_MASK
    return exit_pc, result, owner_eax, flags, mask, trace, frame, memory, distances, scores, shadow

def assert_sequence(actual, expected, label):
    for index, (observed, wanted) in enumerate(zip(actual, expected)):
        assert observed == wanted, (label, index, observed, wanted)
    assert len(actual) == len(expected), (label, len(actual), len(expected))


def code(executable, start, end):
    return executable[start + RAW_BIAS:end + RAW_BIAS]


def bind_images(executable, obj):
    assert sha256(executable).hexdigest() == TARGET_SHA256
    owner = code(executable, OWNER, OWNER_END)
    assert len(owner) == 3376 and sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(executable)["pointers"]
    owner_le = dict(pointers.between(OWNER, OWNER_END))
    phase_le = dict(pointers.between(PHASE, PHASE_END))
    assert len(owner_le) == 217 and len(phase_le) == 38
    assert code(executable, SPLIT_EXIT, SPLIT_EXIT + 8).hex() == "85ed0f8d9cfdffff"
    island = code(executable, DISTANCE, DISTANCE_END)
    assert island.hex() == "89f789c3f7eb9689d3f7ef01f011da0facd00c"

    raw, fields = verify_context(obj)
    assert len(raw) == MODEL["size"] == 529 and len(fields) == 39
    assert len(MODEL["branches"]) == 15
    assert FUNCTIONS["selection_squared_distance12_"] == ADAPTER
    private = bytearray(raw)
    relative_sites = []
    for site, name, relative, addend in fields:
        if relative:
            relative_sites.append((site, name))
            pack_into("<i", private, site, FUNCTIONS[name] + signed(addend) - (PRIVATE + site + 4))
        else:
            pack_into("<I", private, site, DATA_BASE + DATA[name] + signed(addend))
    assert relative_sites == [(0xcf, "selection_squared_distance12_")]

    placed, placed_le, selected = bytearray(owner), dict(owner_le), {}
    total = 0
    for symbol, begin, end, dest in SECTIONS:
        section, refs = bind_section(obj, symbol, dest, {})
        verify_leaf_relocations(section, refs, pointers, dest, code_bindings={})
        assert len(section) == end - begin and PHASE <= dest < dest + len(section) <= PHASE_END
        assert dest + len(section) <= DISTANCE or DISTANCE_END <= dest
        total += len(section)
        offset = dest - OWNER
        placed[offset:offset + len(section)] = section
        for site, _ in pointers.between(dest, dest + len(section)):
            del placed_le[site]
        generated = {dest + at: DATA_BASE + target for at, target in refs.items()}
        selected.update(generated)
        placed_le.update(generated)
    assert (len(SECTIONS), total, len(selected)) == (20, 356, 35)
    assert placed == owner and placed_le == owner_le
    original = bytearray(owner)
    for site, target in owner_le.items():
        pack_into("<I", original, site - OWNER, target)
    for site, target in placed_le.items():
        pack_into("<I", placed, site - OWNER, target)
    return bytes(original), bytes(placed), bytes(private), island


def cpu_for(image, *, private, initial, memory, stack, adapter=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(OWNER & ~0xfff, 0x2000)
    cpu.mem_map(DATA_BASE, ADAPTER - DATA_BASE)
    for page in (ADAPTER, CALLER & ~0xfff, STACK_PAGE):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(PRIVATE if private else OWNER, image)
    cpu.mem_write(STACK_PAGE, stack)
    if adapter is not None:
        # The private CALL invokes the pinned owner arithmetic followed by a plain RET.
        cpu.mem_write(ADAPTER, adapter + b"\xc3")
    for (address, width), key in GLOBAL_KEYS.items():
        value = unsigned(memory[key], width)
        cpu.mem_write(address, value.to_bytes(width, "little"))
    for name, value in initial.items():
        cpu.reg_write(REGS[name], value)
    cpu.reg_write(UC_X86_REG_EFLAGS, FLAGS)
    return cpu


def state(cpu):
    return {name: cpu.reg_read(reg) for name, reg in REGS.items()}


def flags(cpu):
    return cpu.reg_read(UC_X86_REG_EFLAGS)


def read(cpu, at, width=4):
    return int.from_bytes(cpu.mem_read(at, width), "little")


def call(cpu, entry):
    cpu.mem_write(CALLER, b"\xe8" + pack("<i", entry - RETURN) + CLEANUP)


def check_distance(entry_regs, exit_regs, entry_flags, exit_flags):
    dx, dy = signed(entry_regs["eax"]), signed(entry_regs["esi"])
    square_x, squared_sum = dx * dx, dx * dx + dy * dy
    reduced = unsigned(squared_sum >> 12)
    expected = dict(entry_regs, eax=reduced, ebx=square_x >> 32, edx=squared_sum >> 32,
                    esi=unsigned(square_x), edi=unsigned(dy))
    assert exit_regs == expected, ("distance clobbers", exit_regs, expected)
    shift_flags = (entry_flags & ~STATUS) | status(reduced) | ((squared_sum >> 11) & CF)
    assert exit_flags & SHIFT_MASK == shift_flags, ("distance flags", exit_flags, shift_flags)
    return entry_regs["ebp"], dx, dy, signed(reduced)


def replay(image, adapter, case, oracle, *, private):
    (exit_pc, result, owner_eax, owner_flags, owner_mask, expected_trace, frame,
     expected_memory, distances, scores, shadow) = oracle
    initial = dict(INITIAL, eax=case.mode, esi=case.focus)
    stack = stack_seed(case)
    cpu = cpu_for(image, private=private, initial=initial, memory=seed_globals(case),
                  stack=stack, adapter=adapter if private else None)
    trace, pc_trace, stack_writes, stack_reads = [], [], [], []
    observations, score_observations = [], []
    start_distance, end_distance = ((ADAPTER, ADAPTER + len(adapter)) if private
                                    else (DISTANCE, DISTANCE_END))
    compare_pc = PRIVATE + 0x155 if private else 0x2c735
    mutation_pcs = (PRIVATE + 0x7b, PRIVATE + 0x109, PRIVATE + 0x186) if private else (
        0x2c650, 0x2c6e9, 0x2c762
    )
    mutations = {at: (name, index, value)
                 for at, name, pair in zip(mutation_pcs, (COUNT, "player_x", AGE),
                                           ((0, case.count_again), case.late_x, case.late_age))
                 if pair is not None
                 for index, value in [pair] if value is not None}
    pending_distance = None

    def on_code(uc, pc, _size, _):
        nonlocal pending_distance
        pc_trace.append(pc)
        in_private = PRIVATE <= pc < PRIVATE + 0x201 or ADAPTER <= pc <= end_distance or pc == CALLER
        assert in_private if private else PHASE <= pc < GUARD, ("unexpected path", hex(pc))
        if pc in mutations:
            name, index, value = mutations[pc]
            if name == COUNT or signed(uc.reg_read(UC_X86_REG_EBP)) == index:
                width = WIDTHS[name]
                at = DATA_BASE + DATA["_" + name] + index * width
                uc.mem_write(at, unsigned(value, width).to_bytes(width, "little"))
                trace.append(("mutate", name, index, width, unsigned(value, width)))
                del mutations[pc]
        if pc == start_distance:
            assert pending_distance is None
            pending_distance = state(uc), flags(uc)
            if private:
                assert pending_distance[0]["esp"] == FRAME - 16
                assert read(uc, FRAME - 16) == PRIVATE + 0xd3
            else:
                assert pending_distance[0]["esp"] == FRAME
        elif pc == end_distance:
            assert pending_distance is not None
            entry_regs, entry_flags = pending_distance
            observations.append(check_distance(entry_regs, state(uc), entry_flags, flags(uc)))
            pending_distance = None
        if pc == compare_pc:
            best = signed(uc.reg_read(UC_X86_REG_ECX))
            if private:
                assert best == signed(read(uc, FRAME - 12))
            score_observations.append((uc.reg_read(UC_X86_REG_EBP),
                                       signed(uc.reg_read(UC_X86_REG_EDX)), best))

    def access(operation, address, size, value):
        value = unsigned(value, size)
        if FRAME <= address < FRAME + FRAME_SIZE:
            assert address + size <= FRAME + FRAME_SIZE
            key = "frame", address - FRAME
        elif STACK_PAGE <= address < STACK_PAGE + len(stack):
            assert private and address in (FRAME - 4, FRAME - 8, FRAME - 12, FRAME - 16)
            assert size == 4
            events = stack_writes if operation == "write" else stack_reads
            events.append((address, value))
            return
        else:
            key = GLOBAL_KEYS.get((address, size))
            assert key is not None, ("unexpected DATA access", hex(address), size)
        trace.append((operation, *key, size, value))

    def on_read(uc, _access, address, size, _value, _):
        access("read", address, size, read(uc, address, size))

    def on_write(_uc, _access, address, size, value, _):
        access("write", address, size, value)

    code_hook = cpu.hook_add(UC_HOOK_CODE, on_code)
    cpu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    if private:
        call(cpu, PRIVATE)
    start, stop = (CALLER, RETURN) if private else (PHASE, exit_pc)
    cpu.emu_start(start, stop, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert not mutations and pending_distance is None
    assert_sequence(trace, expected_trace, "ordered memory trace")
    assert_sequence(observations, distances, "distance inputs and result")
    assert_sequence(score_observations, scores, "signed score and best")
    assert bytes(cpu.mem_read(FRAME, FRAME_SIZE)) == frame
    for (address, width), key in GLOBAL_KEYS.items():
        assert read(cpu, address, width) == unsigned(expected_memory[key], width), key

    regs, exit_flags = state(cpu), flags(cpu)
    if private:
        assert (regs["eax"], regs["ebp"], regs["esp"]) == (unsigned(result), initial["ebp"], FRAME)
        assert exit_flags == CONTROL | status(FRAME - 8)
        for offset, expected in (
            (-4, [RETURN]), (-8, [initial["ebp"]]), (-12, list(map(unsigned, shadow))),
            (-16, [PRIVATE + 0xd3] * len(distances)),
        ):
            assert_sequence([v for at, v in stack_writes if at == FRAME + offset], expected,
                            f"private stack writes at F{offset:+}")
        for offset, expected in (
            (-4, [RETURN]), (-8, [initial["ebp"]]), (-12, [unsigned(best) for _, _, best in scores]),
            (-16, [PRIVATE + 0xd3] * len(distances)),
        ):
            assert_sequence([v for at, v in stack_reads if at == FRAME + offset], expected,
                            f"private stack reads at F{offset:+}")
        cpu.hook_del(code_hook)
        cpu.emu_start(RETURN, RETURN + len(CLEANUP), count=1)
        assert cpu.reg_read(UC_X86_REG_EIP) == RETURN + len(CLEANUP)
        assert state(cpu) == dict(regs, esp=FRAME + FRAME_SIZE) and flags(cpu) == exit_flags
        lowest = FRAME - (16 if distances else 12 if shadow else 8)
    else:
        expected_ebp = unsigned(result) if exit_pc == SPLIT_EXIT else initial["ebp"]
        assert (regs["eax"], regs["ebp"], regs["esp"]) == (unsigned(owner_eax), expected_ebp, FRAME)
        assert exit_flags & owner_mask == owner_flags
        lowest = FRAME
    upper = FRAME + FRAME_SIZE
    assert bytes(cpu.mem_read(STACK_PAGE, lowest - STACK_PAGE)) == stack[:lowest - STACK_PAGE]
    assert bytes(cpu.mem_read(upper, STACK_PAGE + len(stack) - upper)) == stack[upper - STACK_PAGE:]
    return pc_trace, trace, regs, exit_flags


def replay_guard(image, slot, visible, *, private):
    memory = seed_globals(CASES[0])
    if slot >= 0:
        memory[VISIBLE, slot] = visible
    initial = dict(INITIAL, ebp=unsigned(slot))
    cpu = cpu_for(image, private=private, initial=initial, memory=memory, stack=STACK_SEED)
    if private:
        call(cpu, PRIVATE + 0x201)
    start = CALLER if private else SPLIT_EXIT
    stop = RETURN if private else MAP_EXIT if slot < 0 else PHASE_END if visible else HIDDEN_EXIT
    accesses, path = [], []

    def observe(uc, pc, _size, _):
        path.append(pc)
        assert pc in (
            (CALLER, PRIVATE + 0x201, PRIVATE + 0x208, PRIVATE + 0x20b, PRIVATE + 0x210)
            if private else (SPLIT_EXIT, SPLIT_EXIT + 2, SPLIT_EXIT + 8, GUARD, GUARD + 7)
        ), hex(pc)

    def on_read(uc, _access, address, size, _value, _):
        accesses.append(("read", address, size, read(uc, address, size)))

    def on_write(_uc, _access, address, size, value, _):
        accesses.append(("write", address, size, unsigned(value, size)))

    cpu.hook_add(UC_HOOK_CODE, observe)
    cpu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    cpu.emu_start(start, stop, count=12)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    globals_read = [("read", DATA_BASE + DATA["_" + VISIBLE] + slot, 1, visible)] if slot >= 0 else []
    expected_stack = bytearray(STACK_SEED)
    if private:
        assert slot >= 0
        assert path == [CALLER, PRIVATE + 0x201, PRIVATE + 0x208, PRIVATE + 0x20b, PRIVATE + 0x210]
        expected_accesses = [("write", FRAME - 4, 4, RETURN), *globals_read,
                             ("read", FRAME - 4, 4, RETURN)]
        assert state(cpu) == dict(initial, eax=int(bool(visible)))
        assert flags(cpu) & LOGIC_MASK == CONTROL | status(int(bool(visible)))
        pack_into("<I", expected_stack, FRAME - 4 - STACK_PAGE, RETURN)
    else:
        assert path == [SPLIT_EXIT, SPLIT_EXIT + 2, *([SPLIT_EXIT + 8] if slot < 0 else [GUARD, GUARD + 7])]
        expected_accesses = globals_read
        assert state(cpu) == initial
        want_flags, mask = (CONTROL | status(slot), LOGIC_MASK) if slot < 0 else (
            cmp_flags(visible, 0, 1), 0xffffffff
        )
        assert flags(cpu) & mask == want_flags
    assert accesses == expected_accesses
    assert bytes(cpu.mem_read(STACK_PAGE, len(STACK_SEED))) == expected_stack
    return path, accesses, state(cpu), flags(cpu)


def check(executable, obj):
    original, placed, private, island = bind_images(executable, obj)
    distance_count = 0
    coverage = set()
    for case in CASES:
        oracle = scalar(case)
        coverage.update(d for _, _, _, d in oracle[8])
        distance_count += len(oracle[8])
        try:
            before = replay(original, island, case, oracle, private=False)
            assert replay(placed, island, case, oracle, private=False) == before
            replay(private, island, case, oracle, private=True)
        except AssertionError as error:
            raise AssertionError(f"split selection case {case.name}: {error}") from error
    assert {INT_MIN, 0, 63, 64, 65, 16383, 16384, 16385} <= coverage, coverage
    guard_cases = ((0, 0), (7, 1), (15, 0x80), (15, 0xff))
    for slot, visible in (*guard_cases, (-32768, 0)):
        original_guard = replay_guard(original, slot, visible, private=False)
        assert replay_guard(placed, slot, visible, private=False) == original_guard
        if slot >= 0:
            replay_guard(private, slot, visible, private=True)
    print("PASS: 356 exact native bytes in 20 cuts, 35 DATA LE sites, 15 branches")
    print("PASS: complete 3376-byte owner and 217 LE relocation sites/targets match")
    print(f"PASS: {len(CASES)} original/placed/private cases. Pinned distance island ran {distance_count} times per image.")
    print(f"PASS: {len(guard_cases)} visibility guard cases per image plus owner negative iterator.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("This verifier requires assertions; run Python without optimization")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    check(args.reference.read_bytes(), args.object.read_bytes())
