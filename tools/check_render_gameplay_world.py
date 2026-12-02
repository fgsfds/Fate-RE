"""Replay world-renderer placements and private ABI against a scalar model."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into

if not __debug__:
    raise RuntimeError("Run this fixture without Python optimization")

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI,
    UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
)

from bind_render_gameplay_world import DATA, FUNCTIONS, MODEL, SECTIONS, bind_section, verify_context
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations

RAW_BIAS, DATA_BASE = 0x25600, 0x80000
OWNER, OWNER_END = 0x2c48d, 0x2d1bd
OWNER_SHA = "661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971"
ADVANCE, ROUTE, SINGLE, END = 0x2ca24, 0x2ca35, 0x2ca42, 0x2cd2a
VISIBLE_GUARD, SPLIT_DONE = 0x2c7d9, 0x2cefe
PRIVATE, CALLER, STACK = 0x310100, 0x330100, 0x340000
FRAME, SIZE = STACK + 0x800, 84
RETURN = CALLER + 5
CLEANUP = bytes.fromhex("8d642454")  # LEA ESP,[ESP+84]
FLAGS = 0x0ed7
CF, PF, AF, ZF, SF, OF = 1, 4, 0x10, 0x40, 0x80, 0x800
STATUS = CF | PF | AF | ZF | SF | OF
CONTROL = FLAGS & ~STATUS
LOGIC_MASK = 0xffffffff ^ AF
REGS = {
    "eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX,
    "edx": UC_X86_REG_EDX, "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI,
    "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP,
}
INITIAL = {
    "eax": 0xa123dabc, "ebx": 0x12323456, "ecx": 0x23456789, "edx": 0x3456789a,
    "esi": 0x814f00dc, "edi": 0x452376aa, "ebp": 0x98543210, "esp": FRAME,
}
STACK_SEED = bytes((i * 73 + 43) & 0xff for i in range(0x1000))
PLAYER, Z, HORIZON, Y, X, ROW, LEFT_HOME, SECOND_BASE, ANGLE = 0, 8, 12, 16, 20, 0x44, 0x48, 0x4c, 0x50
TILT, SHIFT, LOCK, HANDLE = "world_tilt", "world_scale_shift", "offscreen_tile_lock", "offscreen_tile_handle"
LISTENER, ENABLED, SECTOR, SHADE = "listener_index", "overlay_enabled", "player_sector", "world_sectors"
LEFT, TOP, RIGHT, BOTTOM = "window_left", "window_top", "window_right", "window_bottom"
RANGE, WIDTH, HEIGHT = "viewingrange", "overlay_width", "overlay_height"
UP, DOWN, DELTA = "startumost", "startdmost", "overlay_column_delta"
NEXT = "next_player"
CLIP = (LEFT, TOP, RIGHT, BOTTOM)
BLIT_ORDER = (BOTTOM, RIGHT, TOP, LEFT)
LAYOUT = {
    TILT: (4, 1), SHIFT: (1, 1), LOCK: (1, 1), HANDLE: (4, 1), LISTENER: (2, 1),
    ENABLED: (2, 16), SECTOR: (2, 16), SHADE: (1, 1024), RANGE: (4, 1),
    LEFT: (4, 1), TOP: (4, 1), RIGHT: (4, 1), BOTTOM: (4, 1),
    WIDTH: (2, 1), HEIGHT: (2, 1), UP: (2, 320), DOWN: (2, 320), DELTA: (1, 320), NEXT: (2, 16),
}
UNSIGNED = {SHIFT, LOCK, DELTA}
RETURNS = {
    "allocache_": (0x40f25, "83c4205d5f5e59c3", ("eax", "ebx", "edx")),
    "setviewtotile_": (0x54374, "83c4085d5f5e59c3", ("eax", "ebx", "edx")),
    "drawrooms_": (0x4918a, "5d5f5ec20800", ("eax", "ebx", "ecx", "edx")),
    "update_sprite_view_": (0x2a565, "83c40c5d5f5e595bc3", ("eax", "edx")),
    "drawmasks_": (0x4abc4, "c3", ("eax",)),
    "setviewback_": (0x4abbe, "5d5f5e5a595bc3", ("eax",)),
    "rotatesprite_": (0x573a3, "83c4045d5f5ec22000", ("eax", "ebx", "ecx", "edx")),
}
CALLS = {
    0x2ca7a: "allocache_", 0x2cab5: "setviewtotile_", 0x2cbde: "drawrooms_",
    0x2cbeb: "update_sprite_view_", 0x2cbf0: "drawmasks_", 0x2cc02: "setviewback_",
    0x2cc4d: "rotatesprite_", 0x2cd25: "rotatesprite_",
}
PRIVATE_CALLS = {
    0x059: "allocache_", 0x0a1: "setviewtotile_", 0x1e5: "drawrooms_",
    0x1f2: "update_sprite_view_", 0x1f7: "drawmasks_", 0x209: "setviewback_",
    0x257: "rotatesprite_", 0x336: "rotatesprite_",
}
REG_ARGS = {
    "allocache_": ("eax", "edx", "ebx"),
    "setviewtotile_": ("eax", "edx", "ebx"),
    "drawrooms_": ("eax", "edx", "ebx", "ecx"),
    "update_sprite_view_": ("eax", "edx"),
    "drawmasks_": (), "setviewback_": (),
    "rotatesprite_": ("eax", "edx", "ebx", "ecx"),
}
STACK_ARGS = {"drawrooms_": 2, "rotatesprite_": 8}
STUB_STATUS = CF | OF | SF


@dataclass(frozen=True)
class Case:
    name: str
    tilt: int = 0
    shift: int = 0
    enabled: int = -1
    clip: tuple = (0, 0, 319, 199)
    viewing: int = 65536
    cached: int = 0
    tile_shift: int | None = None
    mask_shift: int | None = None
    late_enable: int | None = None
    shade: int = -128
    width: int = 5


CASES = (
    Case("plain-disabled"),
    Case("overlay-clamp-and-restore", enabled=1, clip=(0, 0, 319, 185)),
    Case("overlay-left-skip", enabled=1, clip=(3, 1, 319, 190), shade=-1),
    Case("overlay-right-skip", enabled=1, clip=(0, 1, 318, 190), shade=127),
    Case("overlay-viewingrange-skip", enabled=1, viewing=65535, shade=0),
    Case("rect-allocate", shift=1, cached=0, mask_shift=0x21),
    Case("rect-cached-masked-shift", tilt=1024, shift=0xe0, cached=0x202122, enabled=1),
    Case("square-band-live-shift", tilt=512, shift=0x21, tile_shift=2, enabled=1),
    Case("negative-tilt-zero-band", tilt=-512, shift=1, tile_shift=31, mask_shift=0x80,
         cached=0x202122),
    Case("square-no-band", tilt=513, shift=5, cached=0x102030),
    Case("overlay-enabled-after-masks", enabled=0, late_enable=1, shade=-1),
    Case("overlay-disabled-after-masks", enabled=1, late_enable=-32768),
    Case("overlay-zero-width", enabled=1, width=0),
)


def unsigned(value, width=4):
    return value & ((1 << (width * 8)) - 1)


def signed(value, width=4):
    sign = 1 << (width * 8 - 1)
    return (value & (sign - 1)) - (value & sign)


def result_flags(value, width=4):
    value = unsigned(value, width)
    return ((ZF if value == 0 else 0) | (SF if value >> (width * 8 - 1) else 0)
            | (PF if (value & 0xff).bit_count() % 2 == 0 else 0))


def cmp_zero_flags(value, width=4):
    return CONTROL | result_flags(value, width)


def add_flags(left, right):
    result = unsigned(left + right)
    return (CONTROL | result_flags(result) | (AF if (left ^ right ^ result) & 0x10 else 0)
            | (CF if left + right > 0xffffffff else 0)
            | (OF if ~(left ^ right) & (left ^ result) & (1 << 31) else 0))


def inc_flags(value):
    return (add_flags(unsigned(value), 1) & ~CF) | (FLAGS & CF)


def address(name, index=0):
    width = LAYOUT[name][0]
    base = DATA_BASE + DATA["_" + name]
    return base + (index * 40 + 28 if name == SHADE else index * width)


DATA_KEYS = {(address(name, index), width): (name, index)
             for name, (width, count) in LAYOUT.items() for index in range(count)}


def seed(case):
    globals_ = {(name, i): 0 for name, (_, count) in LAYOUT.items() for i in range(count)}
    globals_.update({(name, 0): val for name, val in zip(CLIP, case.clip)})
    globals_.update({
        (TILT, 0): case.tilt, (SHIFT, 0): case.shift, (HANDLE, 0): case.cached,
        (LISTENER, 0): 7, (ENABLED, 7): case.enabled, (ENABLED, 15): -8,
        (WIDTH, 0): case.width, (HEIGHT, 0): 11, (RANGE, 0): case.viewing,
        (SECTOR, 3): 13, (SECTOR, 7): 0, (SECTOR, 15): 1023,
        (SHADE, 0): case.shade, (SHADE, 1023): -101, (LOCK, 0): 13,
    })
    for col in range(320):
        globals_[UP, col], globals_[DOWN, col] = -500 + col, 900 + col
        globals_[DELTA, col] = (0, 4, 255, 1, 3)[col % 5]
    frame = bytearray(STACK_SEED[FRAME - STACK:FRAME - STACK + SIZE])
    for offset, val in ((PLAYER, 0xfabe0003), (X, -0x13456789), (Y, 0x65432109),
                        (Z, -0x19348615), (HORIZON, 0x76543210), (ANGLE, 0xbeefff81)):
        pack_into("<I", frame, offset, unsigned(val))
    return globals_, frame


def callback_effects(case, name, args):
    data, homes = [], []
    if name == "allocache_":
        data.append((HANDLE, 0, 0x11223344))
    if name == "setviewtotile_":
        _, width, height = args
        data.extend((name, 0, val) for name, val in zip(CLIP, (0, 0, width - 1, height - 1)))
        if case.tile_shift is not None:
            data.append((SHIFT, 0, case.tile_shift))
    if name == "drawrooms_":
        homes.extend(((Y, -0x10293847), (X, 0x27654013)))
    if name == "update_sprite_view_":
        homes.append((HORIZON, -0x3443))
    if name == "drawmasks_":
        if case.mask_shift is not None:
            data.append((SHIFT, 0, case.mask_shift))
        if case.late_enable is not None:
            data.extend(((LISTENER, 0, 15), (ENABLED, 15, case.late_enable)))
    if name == "setviewback_":
        data.extend((name, 0, val) for name, val in zip(CLIP, case.clip))
    return data, homes


class Scalar:
    def __init__(self, case):
        self.case = case
        self.memory, self.frame = seed(case)
        self.trace, self.calls = [], []

    def data(self, name, index=0):
        value = self.memory[name, index]
        width = LAYOUT[name][0]
        self.trace.append(("read", name, index, width, unsigned(value, width)))
        return value

    def data_store(self, name, index, value, operation="write"):
        width = LAYOUT[name][0]
        value = unsigned(value, width)
        self.memory[name, index] = value if name in UNSIGNED else signed(value, width)
        self.trace.append((operation, name, index, width, value))

    def home(self, offset, width=4):
        value = int.from_bytes(self.frame[offset:offset + width], "little", signed=True)
        self.trace.append(("read", "frame", offset, width, unsigned(value, width)))
        return value

    def home_store(self, offset, value, operation="write"):
        pack_into("<I", self.frame, offset, unsigned(value))
        self.trace.append((operation, "frame", offset, 4, unsigned(value)))

    def callback(self, name, *args):
        self.calls.append((name, tuple(map(unsigned, args))))
        self.trace.append(("call", name))
        data, homes = callback_effects(self.case, name, args)
        for symbol, index, value in data:
            self.data_store(symbol, index, value, "mutate")
        for offset, value in homes:
            self.home_store(offset, value, "mutate")

    def overlay_active(self):
        return self.data(ENABLED, self.data(LISTENER))

    def overlay_geometry(self, tilt):
        return self.data(LEFT) == 0 and self.data(RIGHT) == 319 and self.data(RANGE) == 65536 and tilt == 0

    def evaluate(self):
        tilt = self.data(TILT)
        if tilt or self.data(SHIFT):
            cached = self.data(HANDLE)
            self.data_store(LOCK, 0, 255)
            if cached == 0:
                self.callback("allocache_", address(HANDLE), 0x19000, address(LOCK))
            tilt_code = tilt % 1024
            factor = 1 << (self.data(SHIFT) % 32)
            width = (320 if tilt_code else 200) // factor
            height = 320 // factor
            self.callback("setviewtotile_", 0xffe, width, height)
            if tilt_code == 512:
                factor = 1 << (self.data(SHIFT) % 32)
                self.home_store(SECOND_BASE, 260 // factor)
                for col in reversed(range(60 // factor)):
                    outer = self.home(SECOND_BASE) + col
                    self.data_store(UP, col, 1)
                    self.data_store(DOWN, col, 0)
                    self.data_store(UP, outer, 1)
                    self.data_store(DOWN, outer, 0)
        if self.overlay_active() > 0 and self.overlay_geometry(tilt):
            left = 160 - self.data(WIDTH) // 2
            row = 184 - self.data(HEIGHT) // 2
            self.home_store(LEFT_HOME, left)
            self.home_store(ROW, row)
            row = self.home(ROW)
            col = 0
            while col < self.data(WIDTH):
                limit = signed(self.data(BOTTOM) + 1)
                proposed = signed(row + self.data(DELTA, col))
                self.data_store(DOWN, self.home(LEFT_HOME) + col, min(limit, proposed))
                col += 1

        sector = self.data(SECTOR, self.home(PLAYER, 2))
        horizon, angle = self.home(HORIZON), self.home(ANGLE, 2)
        z, y, x = self.home(Z), self.home(Y), self.home(X)
        self.callback("drawrooms_", x, y, z, angle, horizon, sector)
        y, x = self.home(Y), self.home(X)
        self.callback("update_sprite_view_", x, y)
        self.callback("drawmasks_")
        if tilt or self.data(SHIFT):
            self.callback("setviewback_")
            bottom, right, top, left = (self.data(name) for name in BLIT_ORDER)
            scale = (self.data(SHIFT) + 1) * 65536
            self.callback("rotatesprite_", 160 << 16, 100 << 16, scale, tilt + 512,
                          0xffe, 0, 0, 0x46, left, top, right, bottom)
            self.data_store(LOCK, 0, 1)

        enabled = self.overlay_active()
        if enabled <= 0:
            return cmp_zero_flags(enabled, 2)
        if self.overlay_geometry(tilt):
            left = 160 - self.data(WIDTH) // 2
            row = signed(self.data(BOTTOM) + 1)
            self.home_store(ROW, row)
            self.home_store(LEFT_HOME, left)
            row = self.home(ROW)
            col = 0
            while col < self.data(WIDTH):
                self.data_store(DOWN, self.home(LEFT_HOME) + col, row)
                col += 1
        bottom, right, top = (self.data(name) for name in BLIT_ORDER[:3])
        listener = self.data(LISTENER)
        sector = self.data(SECTOR, listener)
        left = self.data(LEFT)
        shade = self.data(SHADE, sector)
        self.callback("rotatesprite_", 160 << 16, 184 << 16, 65536, 0,
                      0x66, shade, 0, 2, left, top, right, bottom)
        return CONTROL | STUB_STATUS

def executable_code(executable, start, end):
    return executable[RAW_BIAS + start:RAW_BIAS + end]


def direct_target(code, offset, address):
    assert code[offset] == 0xe8
    return address + 5 + int.from_bytes(code[offset + 1:offset + 5], "little", signed=True)


def bind_images(executable, obj):
    assert sha256(executable).hexdigest() == TARGET_SHA256
    owner = executable_code(executable, OWNER, OWNER_END)
    assert len(owner) == 3376 and sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(executable)["pointers"]
    owner_le = dict(pointers.between(OWNER, OWNER_END))
    assert len(owner_le) == 217 and len(pointers.between(ADVANCE, END)) == 49
    assert executable_code(executable, ROUTE, SINGLE).hex() == "85ed0f8d9cfdffffe9bc040000"

    raw, fields = verify_context(obj)
    assert len(raw) == MODEL["size"] == 833 and len(fields) == 57
    assert len(MODEL["branches"]) == 3
    private = bytearray(raw)
    calls = {}
    for site, name, relative, addend in fields:
        if relative:
            calls[site - 1] = name
            pack_into("<i", private, site, FUNCTIONS[name] + signed(addend) - (PRIVATE + site + 4))
        else:
            pack_into("<I", private, site, DATA_BASE + DATA[name] + signed(addend))
    assert calls == PRIVATE_CALLS
    for site, name in calls.items():
        assert direct_target(private, site, PRIVATE + site) == FUNCTIONS[name]

    placed, placed_le, total, count = bytearray(owner), dict(owner_le), 0, 0
    selected = set()
    for symbol, begin, end, dest in SECTIONS:
        section, refs = bind_section(obj, symbol, dest, {})
        verify_leaf_relocations(section, refs, pointers, dest, code_bindings={})
        assert len(section) == end - begin and ADVANCE <= dest < dest + len(section) <= END
        span = set(range(dest, dest + len(section)))
        assert not selected & span
        selected.update(span)
        offset = dest - OWNER
        placed[offset:offset + len(section)] = section
        for site, _ in pointers.between(dest, dest + len(section)):
            del placed_le[site]
        placed_le.update({dest + at: DATA_BASE + target for at, target in refs.items()})
        total += len(section)
        count += len(refs)
    assert (len(SECTIONS), total, count) == (40, 347, 32)
    assert placed == owner and placed_le == owner_le
    for site, name in CALLS.items():
        assert set(range(site, site + 5)) <= selected
        assert direct_target(placed, site - OWNER, site) == FUNCTIONS[name]
        assert not pointers.between(site, site + 5)

    # EDX is the original width home and EBX is the height home. The owner puts
    # 200 and 320 in those homes for rectangular views before applying the shift.
    assert executable_code(executable, 0x2ca86, 0x2ca90).hex() == "bb40010000bac8000000"
    assert executable_code(executable, 0x5d2f8, 0x5d2fd).hex() == "52530fbfd0"
    assert executable_code(executable, 0x5d2fd, 0x5d301).hex() == "8b5c2404"
    assert executable_code(executable, 0x5d309, 0x5d30c).hex() == "8b1c24"

    stubs = {}
    for name, (epilogue, expected_hex, _) in RETURNS.items():
        expected = bytes.fromhex(expected_hex)
        assert executable_code(executable, epilogue, epilogue + len(expected)) == expected
        count = STACK_ARGS.get(name, 0)
        ret_size = 3 if count else 1
        stub = expected[-ret_size:]
        assert stub == (b"\xc2" + pack("<H", count * 4) if count else b"\xc3")
        stubs[FUNCTIONS[name]] = (name, stub)
    assert executable_code(executable, 0x4b026, 0x4b02e).hex() == "83c420e990fbffff"

    original = bytearray(owner)
    for site, target in owner_le.items():
        pack_into("<I", original, site - OWNER, target)
    for site, target in placed_le.items():
        pack_into("<I", placed, site - OWNER, target)
    return bytes(original), bytes(placed), bytes(private), stubs


def compare(actual, expected, label):
    for index, (observed, wanted) in enumerate(zip(actual, expected)):
        assert observed == wanted, (label, index, observed, wanted)
    assert len(actual) == len(expected), (label, len(actual), len(expected))


def state(cpu):
    return {name: cpu.reg_read(register) for name, register in REGS.items()}


def flags(cpu):
    return cpu.reg_read(UC_X86_REG_EFLAGS)


def read(cpu, address, width=4):
    return int.from_bytes(cpu.mem_read(address, width), "little")


def write(cpu, address, value, width=4):
    cpu.mem_write(address, unsigned(value, width).to_bytes(width, "little"))


def setup(image, private, stubs, memory, frame, initial):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(OWNER & ~0xfff, 0x2000)
    cpu.mem_map(DATA_BASE, 0x290000)
    for page in {PRIVATE & ~0xfff, CALLER & ~0xfff, STACK, *(target & ~0xfff for target in stubs)}:
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(PRIVATE if private else OWNER, image)
    cpu.mem_write(STACK, STACK_SEED)
    cpu.mem_write(FRAME, bytes(frame))
    for target, (_, stub) in stubs.items():
        cpu.mem_write(target, stub)
    for (name, index), value in memory.items():
        write(cpu, address(name, index), value, LAYOUT[name][0])
    for register, value in initial.items():
        cpu.reg_write(REGS[register], value)
    cpu.reg_write(UC_X86_REG_EFLAGS, FLAGS)
    return cpu


def call(cpu, entry, cleanup=b""):
    cpu.mem_write(CALLER, b"\xe8" + pack("<i", entry - RETURN) + cleanup)


def finish_cleanup(cpu, regs, expected_flags):
    cpu.emu_start(RETURN, RETURN + len(CLEANUP), count=1)
    assert cpu.reg_read(UC_X86_REG_EIP) == RETURN + len(CLEANUP)
    assert state(cpu) == dict(regs, esp=FRAME + SIZE)
    assert flags(cpu) == expected_flags


def canaries(cpu, stack, lowest):
    assert bytes(cpu.mem_read(STACK, lowest - STACK)) == stack[:lowest - STACK]
    upper = FRAME + SIZE
    assert bytes(cpu.mem_read(upper, STACK + len(stack) - upper)) == stack[upper - STACK:]


def replay_world(image, stubs, case, oracle, expected_flags, *, private):
    memory, frame = seed(case)
    cpu = setup(image, private, stubs, memory, frame, INITIAL)
    body_esp = FRAME - 20 if private else FRAME
    resume_sites = {
        (PRIVATE + site if private else site) + 5: name
        for site, name in (PRIVATE_CALLS if private else CALLS).items()
    }
    if private:
        call(cpu, PRIVATE + 0x1d, CLEANUP)
    clip_pcs = {
        ((PRIVATE + at) if private else at): ("clip-read", key)
        for at, key in zip((0x20e, 0x214, 0x219, 0x21f) if private else
                           (0x2cc07, 0x2cc0e, 0x2cc14, 0x2cc1b), BLIT_ORDER)
    }
    push_pcs = {
        ((PRIVATE + at) if private else at): ("clip-push", key)
        for at, key in zip((0x225, 0x226, 0x227, 0x228) if private else
                           (0x2cc0d, 0x2cc13, 0x2cc1a, 0x2cc21), BLIT_ORDER)
    }
    carriers = dict(zip(BLIT_ORDER, ("ebp", "eax", "edx", "ebx")))
    trace, pcs, actual_calls, snapshots, push_trace, stack_writes, stack_reads = [], [], [], [], [], [], []
    pending = None
    last_pc = None

    def on_code(uc, pc, _size, _):
        nonlocal pending, last_pc
        pcs.append(pc)
        last_pc = pc
        if pending is not None:
            return_pc, regs, f = pending
            assert pc == return_pc and state(uc) == regs and flags(uc) == f, ("callback return", hex(pc))
            pending = None
        if pc not in stubs:
            if private:
                assert pc == CALLER or PRIVATE + 0x1d <= pc < PRIVATE + 0x341, hex(pc)
            else:
                assert SINGLE <= pc < END, hex(pc)
            return

        name, _stub = stubs[pc]
        regs = state(uc)
        stack_count = STACK_ARGS.get(name, 0)
        incoming = regs["esp"]
        assert incoming == body_esp - (stack_count + 1) * 4
        return_pc = read(uc, incoming)
        assert resume_sites[return_pc] == name
        args = tuple(regs[r] for r in REG_ARGS[name])
        args += tuple(read(uc, incoming + (i + 1) * 4) for i in range(stack_count))
        expected_name, expected_args = oracle.calls[len(actual_calls)]
        assert (name, args) == (expected_name, expected_args), (
            name, f"{return_pc:#x}", args, expected_args, "private" if private else "owner")
        actual_calls.append((name, args))
        trace.append(("call", name))
        snapshots.append((name, return_pc, regs, flags(uc)))

        data, homes = callback_effects(case, name, args)
        for symbol, index, value in data:
            width = LAYOUT[symbol][0]
            write(uc, address(symbol, index), value, width)
            trace.append(("mutate", symbol, index, width, unsigned(value, width)))
        for offset, value in homes:
            write(uc, FRAME + offset, value)
            trace.append(("mutate", "frame", offset, 4, unsigned(value)))

        for idx, reg in enumerate(RETURNS[name][2]):
            value = 0x9b000000 | (len(actual_calls) << 16) | 0x6500 | idx
            uc.reg_write(REGS[reg], value)
            regs[reg] = value
        uc.reg_write(UC_X86_REG_EFLAGS, CONTROL | STUB_STATUS)
        pending = (return_pc, dict(regs, esp=body_esp), CONTROL | STUB_STATUS)

    def access(operation, at, width, value):
        value = unsigned(value, width)
        if operation == "read" and last_pc in clip_pcs and at >= DATA_BASE:
            marker, key = clip_pcs[last_pc]
            assert at == address(key) and width == 4
            push_trace.append((marker, key, value))
        if FRAME <= at < FRAME + SIZE:
            assert at + width <= FRAME + SIZE
            key = "frame", at - FRAME
        elif STACK <= at < FRAME:
            is_word_home = private and operation == "read" and width == 2 and (
                (last_pc, at) in ((PRIVATE + 0x1d9, FRAME - 16), (PRIVATE + 0x1e0, FRAME - 20))
            )
            assert (width == 4 or is_word_home) and body_esp - 36 <= at < FRAME, (
                operation, hex(last_pc), hex(at), width
            )
            events = stack_writes if operation == "write" else stack_reads
            events.append((last_pc, at, value))
            if operation == "write" and last_pc in push_pcs:
                marker, key = push_pcs[last_pc]
                assert value == cpu.reg_read(REGS[carriers[key]])
                push_trace.append((marker, key, value))
            return
        else:
            key = DATA_KEYS.get((at, width))
            assert key is not None, ("unexpected memory access", operation, hex(last_pc), hex(at), width)
        trace.append((operation, *key, width, value))

    def on_read(uc, _kind, at, width, _value, _):
        access("read", at, width, read(uc, at, width))

    def on_write(_uc, _kind, at, width, value, _):
        access("write", at, width, value)

    code_hook = cpu.hook_add(UC_HOOK_CODE, on_code)
    cpu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    start, stop = (CALLER, RETURN) if private else (SINGLE, END)
    cpu.emu_start(start, stop, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    regs, actual_flags = state(cpu), flags(cpu)
    # The final original rotatesprite returns directly to the phase boundary.
    if pending is not None:
        assert (stop, regs, actual_flags) == pending
    compare(actual_calls, oracle.calls, "callback order and arguments")
    compare(trace, oracle.trace, "ordered globals and frame operations")
    compare(bytes(cpu.mem_read(FRAME, SIZE)), oracle.frame, "full 84-byte frame")
    for (name, index), value in oracle.memory.items():
        width = LAYOUT[name][0]
        assert read(cpu, address(name, index), width) == unsigned(value, width), (name, index)

    for name, args in oracle.calls:
        if name == "rotatesprite_" and args[4] == 0xffe:
            bottom, right, top, left = reversed(args[-4:])
            reads = [("clip-read", key, v) for key, v in zip(BLIT_ORDER, (bottom, right, top, left))]
            pushes = [("clip-push", key, v) for _, key, v in reads]
            order = reads + pushes if private else [item for pair in zip(reads, pushes) for item in pair]
            compare(push_trace, order, "blit bottom/right/top/left and original push carriers")
            break
    else:
        assert not push_trace

    assert regs["esp"] == FRAME
    if private:
        assert regs["esi"] == INITIAL["esi"] and regs["ebp"] == INITIAL["ebp"]
        assert actual_flags == add_flags(body_esp, 8)
        assert [read(cpu, FRAME + offset) for offset in (-4, -8, -12)] == [
            RETURN, INITIAL["esi"], INITIAL["ebp"],
        ]
        assert signed(read(cpu, FRAME - 20)) == -127
        assert signed(read(cpu, FRAME - 16)) == 13
        cpu.hook_del(code_hook)
        finish_cleanup(cpu, regs, actual_flags)
    else:
        assert regs["esi"] == unsigned(case.tilt) and actual_flags == expected_flags
    lowest = min(at for _, at, _ in stack_writes)
    canaries(cpu, STACK_SEED, lowest)
    return pcs, actual_calls, snapshots, stack_reads, stack_writes, regs, actual_flags

def split_memory(slot, next_slot, count):
    memory, frame = seed(CASES[0])
    memory[NEXT, slot if slot is not None else 0] = next_slot
    pack_into("<I", frame, SECOND_BASE, count)
    stack = bytearray(STACK_SEED)
    stack[FRAME - STACK:FRAME - STACK + SIZE] = frame
    return memory, frame, stack


def replay_split_owner(image, slot, next_slot, count):
    memory, frame, stack = split_memory(slot, next_slot, count)
    initial = dict(INITIAL, ebp=unsigned(slot if slot is not None else next_slot))
    cpu = setup(image, False, {}, memory, frame, initial)
    start = ADVANCE if slot is not None else 0x2c7d4
    stop = VISIBLE_GUARD if next_slot >= 0 else SPLIT_DONE
    advanced = unsigned(count + 1)
    at_route = dict(initial, ebp=unsigned(next_slot))
    at_route_flags = FLAGS
    path, events = [], []
    if slot is not None:
        at_route["ecx"] = advanced
        at_route_flags = inc_flags(count)
        pack_into("<I", frame, SECOND_BASE, advanced)
    stack[FRAME - STACK:FRAME - STACK + SIZE] = frame

    def on_code(uc, pc, _size, _):
        path.append(pc)
        assert pc in (start, ADVANCE + 4, ADVANCE + 5, ADVANCE + 13, ROUTE, ROUTE + 2, ROUTE + 8)
        if pc == ROUTE:
            assert state(uc) == at_route and flags(uc) == at_route_flags

    def on_read(uc, _kind, at, width, _value, _):
        events.append(("read", at, width, read(uc, at, width)))

    def on_write(_uc, _kind, at, width, value, _):
        events.append(("write", at, width, unsigned(value, width)))

    cpu.hook_add(UC_HOOK_CODE, on_code)
    cpu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    cpu.emu_start(start, stop, count=12)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert state(cpu) == at_route
    assert flags(cpu) & LOGIC_MASK == CONTROL | result_flags(next_slot)
    assert bytes(cpu.mem_read(STACK, len(stack))) == stack
    if slot is not None:
        assert events == [("read", FRAME + SECOND_BASE, 4, count),
                          ("read", address(NEXT, slot), 2, unsigned(next_slot, 2)),
                          ("write", FRAME + SECOND_BASE, 4, advanced)]
    else:
        assert not events
    return path, events, state(cpu), flags(cpu)


def replay_split_private(image, slot, next_slot, count, *, advance):
    memory, frame, stack = split_memory(slot, next_slot, count)
    initial = dict(INITIAL, ebp=unsigned(slot if advance else next_slot))
    cpu = setup(image, True, {}, memory, frame, initial)
    call(cpu, PRIVATE if advance else PRIVATE + 0x12, CLEANUP if advance else b"")
    path, events = [], []

    def on_read(uc, _kind, at, width, _value, _):
        events.append(("read", at, width, read(uc, at, width)))

    def on_write(_uc, _kind, at, width, value, _):
        events.append(("write", at, width, unsigned(value, width)))

    cpu.hook_add(UC_HOOK_CODE, lambda _uc, pc, _size, _: path.append(pc))
    cpu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    cpu.emu_start(CALLER, RETURN, count=12)
    assert cpu.reg_read(UC_X86_REG_EIP) == RETURN
    expected_events = [("write", FRAME - 4, 4, RETURN)]
    pack_into("<I", stack, FRAME - STACK - 4, RETURN)
    if advance:
        advanced = unsigned(count + 1)
        expected_events.extend((("read", FRAME + SECOND_BASE, 4, count),
                                ("read", address(NEXT, slot), 2, unsigned(next_slot, 2)),
                                ("write", FRAME + SECOND_BASE, 4, advanced)))
        pack_into("<I", stack, FRAME - STACK + SECOND_BASE, advanced)
        assert path == [CALLER, *(PRIVATE + at for at in (0, 4, 5, 13, 17))]
        regs = dict(initial, ecx=advanced, ebp=unsigned(next_slot))
        mask, expected_flags = 0xffffffff, inc_flags(count)
    else:
        assert path == [CALLER, *(PRIVATE + at for at in (0x12, 0x14, 0x17, 0x1c))]
        regs = dict(initial, eax=int(next_slot >= 0))
        mask, expected_flags = LOGIC_MASK, CONTROL | result_flags(regs["eax"])
    expected_events.append(("read", FRAME - 4, 4, RETURN))
    assert state(cpu) == regs and flags(cpu) & mask == expected_flags
    assert events == expected_events
    if advance:
        finish_cleanup(cpu, regs, flags(cpu))
    assert bytes(cpu.mem_read(STACK, len(stack))) == stack


def check(executable, obj):
    original, placed, private, stubs = bind_images(executable, obj)
    calls_seen = set()
    for case in CASES:
        oracle = Scalar(case)
        expected_flags = oracle.evaluate()
        calls_seen.update(name for name, _ in oracle.calls)
        try:
            before = replay_world(original, stubs, case, oracle, expected_flags, private=False)
            assert replay_world(placed, stubs, case, oracle, expected_flags, private=False) == before
            replay_world(private, stubs, case, oracle, expected_flags, private=True)
        except AssertionError as error:
            raise AssertionError(f"world renderer case {case.name}: {error}") from error
    assert calls_seen == set(RETURNS)
    split_cases = ((0, 15, 0x7fffffff), (7, -3, 0xffffffff), (15, 1, 0), (None, 7, 0),
                   (None, -32768, 0))
    for slot, next_slot, count in split_cases:
        before = replay_split_owner(original, slot, next_slot, count)
        assert replay_split_owner(placed, slot, next_slot, count) == before
        if slot is not None:
            replay_split_private(private, slot, next_slot, count, advance=True)
        replay_split_private(private, slot, next_slot, count, advance=False)
    print("PASS: 347 exact bytes across 40 cuts, 32 DATA LE sites, eight calls and three branches")
    print("PASS: complete 3376-byte owner and 217 LE relocation sites/targets match")
    print(f"PASS: {len(CASES)} world cases each for original, placed and native private CALL/RET")
    print("PASS: five split routes per image and three native private advance calls")
    print("Scope: seven callback targets use their pinned RET, RET 8 or RET 32 with fixture effects.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    check(args.reference.read_bytes(), args.object.read_bytes())
