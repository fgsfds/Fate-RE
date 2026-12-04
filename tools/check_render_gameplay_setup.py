"""Replay the renderer's selected clamp/callback cuts and private setup ABI."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into

from capstone import CS_ARCH_X86, CS_GRP_CALL, CS_GRP_JUMP, CS_GRP_RET, CS_MODE_32, CS_OP_IMM, Cs
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
    UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_GDTR, UC_X86_REG_GS, UC_X86_REG_SS,
)

from bind_render_gameplay_setup import DATA, FUNCTIONS, MODEL, SECTIONS, bind_section, verify_context
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations

RAW_BIAS, DATA_BASE = 0x25600, 0x80000
OWNER, OWNER_END, OWNER_STOP = 0x2c48d, 0x2d1bd, 0x2c4d0
OWNER_SHA = "661fb9b4cec76c90df0fca3a1acfa40ed17a8a15a26bdfb7283c829303f6a971"
PRIVATE = 0x310100
SETUP, GUARD = PRIVATE + 0x105, PRIVATE + 0x4a1
CALLER, STACK_PAGE, FRAME, GDT = 0x330100, 0x340000, 0x340800, 0x350000
RETURN = CALLER + 5
CLEANUP = bytes.fromhex("8d642454")  # LEA ESP,[ESP+0x54], caller discards the frame
FRAME_SIZE = 0x54
CALLBACKS = (
    ("dointerpolations_", 0x345ac, 0x3460a, (0x34609,), bytes.fromhex("5351525657")),
    ("apply_crush_view_kick_", 0x40b49, 0x40b81, (0x40b6c, 0x40b80), b"\x52"),
)
PRIVATE_HELPERS = {"multiply_pair_": PRIVATE, "scale16_": PRIVATE + 0x8f,
                   "squared_distance12_": PRIVATE + 0xb2}
REGS = {
    "eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX,
    "edx": UC_X86_REG_EDX, "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI,
    "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP, "gs": UC_X86_REG_GS,
}
CF, PF, AF, ZF, SF, OF = 0x1, 0x4, 0x10, 0x40, 0x80, 0x800
STATUS = CF | PF | AF | ZF | SF | OF
LOGIC_MASK = 0xffffffff ^ AF
SHIFT_MASK = 0xffffffff ^ (AF | OF)
EAX_AFTER = (0xcafe9876, 0x89abcdef)
FLAGS_AFTER = (CF | AF | SF | OF, PF | ZF)
INITIAL = {
    "ebx": 0x12123456, "ecx": 0x23456789, "esi": 0x81f00dce,
    "edi": 0x452376aa, "ebp": 0x98543210, "esp": FRAME, "gs": 0x10,
}
FRACTIONS = (-0x80000000, -0x7fffffff, -65536, -1, 0, 1, 32768, 65535,
             65536, 65537, 0x7fffffff)
AXES = ("x", "y", "z", "horizon", "zoom", "angle")
FRAME_OFFSETS = (0x14, 0x10, 0x08, 0x0c, 0x04, 0x50)
# Distinct values expose stale ratios/arrays and exercise negative and wrapped deltas.
PREVIOUS = (0x7ffffffa, -91742, 176420, -12, 0x3030303, 2039)
CURRENT = (-0x7ffffff3, 176513, -91272, 253, -0x2525252, 9)


@dataclass(frozen=True)
class Profile:
    carrier: int
    mode: int
    count: int
    network: int
    flags: int
    ratio_bias: int


PROFILES = (
    Profile(0x80000000, 2, 4, 0, 0x0ad7, -0x12345),
    Profile(0xdead0007, 0, 1, 0, 0x0246, 0x6071),
    Profile(0xffff000f, 0, 4, 1, 0x0e83, 0x13874),
)


def uint32(value):
    return value & 0xffffffff


def signed(value, bits=32):
    return (value & ((1 << (bits - 1)) - 1)) - (value & (1 << (bits - 1)))


def address(symbol, index=0, width=1):
    return DATA_BASE + DATA["_" + symbol] + index * width


def result_flags(value):
    bits = uint32(value)
    return ((ZF if bits == 0 else 0) | (SF if bits >> 31 else 0)
            | (PF if (bits & 0xff).bit_count() % 2 == 0 else 0))


def subtraction_flags(left, right):
    left, right = uint32(left), uint32(right)
    value = uint32(left - right)
    return (result_flags(value) | (CF if left < right else 0)
            | (AF if (left ^ right ^ value) & 0x10 else 0)
            | (OF if (left ^ right) & (left ^ value) & 0x80000000 else 0))


def addition_flags(left, right):
    value = uint32(left + right)
    return (result_flags(value) | (CF if left + right > 0xffffffff else 0)
            | (AF if (left ^ right ^ value) & 0x10 else 0)
            | (OF if ~(left ^ right) & (left ^ value) & 0x80000000 else 0))


def executable_code(executable, start, end):
    return executable[RAW_BIAS + start:RAW_BIAS + end]


def verify_callback_returns(executable):
    machine = Cs(CS_ARCH_X86, CS_MODE_32)
    machine.detail = True
    stubs = {}
    for name, start, end, returns, saved in CALLBACKS:
        code = executable_code(executable, start, end)
        instructions = list(machine.disasm(code, start))
        assert sum(i.size for i in instructions) == len(code) and code.startswith(saved)
        assert tuple(i.address for i in instructions if i.group(CS_GRP_RET)) == returns
        assert FUNCTIONS[name] == start
        for i in instructions:
            assert not i.group(CS_GRP_CALL)
            assert "esp" not in i.op_str
            if i.group(CS_GRP_JUMP):
                assert i.operands[0].type == CS_OP_IMM and start <= i.operands[0].imm < end
        for ret in returns:
            assert executable_code(executable, ret, ret + 1) == b"\xc3"
            restore = bytes.fromhex("5f5e5a595b") if len(saved) == 5 else b"\x5a"
            assert executable_code(executable, ret - len(restore), ret) == restore
        stubs[start] = executable_code(executable, returns[0], returns[0] + 1)
    return stubs


def bind_images(executable, obj):
    assert sha256(executable).hexdigest() == TARGET_SHA256
    owner = executable_code(executable, OWNER, OWNER_END)
    assert len(owner) == 3376 and sha256(owner).hexdigest() == OWNER_SHA
    pointers = read_le_fixups(executable)["pointers"]
    owner_le = dict(pointers.between(OWNER, OWNER_END))
    assert len(owner_le) == 217
    assert owner[0x2d1b4 - OWNER:].hex() == "83c4545d5f5e595bc3"
    raw, fields = verify_context(obj)
    assert len(raw) == MODEL["size"] == 1201 and len(fields) == 76
    assert {name: FUNCTIONS[name] for name in PRIVATE_HELPERS} == PRIVATE_HELPERS

    private = bytearray(raw)
    for site, name, relative, addend in fields:
        addend = signed(addend)
        if relative:
            pack_into("<i", private, site, FUNCTIONS[name] + addend - (PRIVATE + site + 4))
        else:
            pack_into("<I", private, site, DATA_BASE + DATA[name] + addend)

    placed, placed_le, total, selected_le = bytearray(owner), dict(owner_le), 0, {}
    for symbol, begin, end, dest in SECTIONS:
        body, refs = bind_section(obj, symbol, dest, {})
        verify_leaf_relocations(body, refs, pointers, dest, code_bindings={})
        total += len(body)
        assert len(body) == end - begin
        offset = dest - OWNER
        placed[offset:offset + len(body)] = body
        for site in pointers.between(dest, dest + len(body)):
            del placed_le[site[0]]
        generated = {dest + at: DATA_BASE + target for at, target in refs.items()}
        selected_le.update(generated)
        placed_le.update(generated)
    assert (len(SECTIONS), total, selected_le) == (6, 48, {0x2c4c2: 0xf70bc})
    assert placed == owner and placed_le == owner_le
    original = bytearray(owner)
    for site, target in owner_le.items():
        pack_into("<I", original, site - OWNER, target)
    for site, target in placed_le.items():
        pack_into("<I", placed, site - OWNER, target)
    for at, target in ((0x2c4c6, CALLBACKS[0][1]), (0x2c4cb, CALLBACKS[1][1])):
        call = placed[at - OWNER:at - OWNER + 5]
        assert call[0] == 0xe8 and at + 5 + int.from_bytes(call[1:], "little", signed=True) == target
    return bytes(original), bytes(placed), bytes(private), verify_callback_returns(executable)


def path_trace(fraction, private):
    """Owner's retained routing and compiler's independently laid-out arms."""
    if private:
        path = [0x112, 0x118] + ([0x11a, 0x11c] if fraction < 65536 else [0x11e])
        path += [0x123, 0x125]
        if fraction <= 0:
            path += [0x127, 0x129]
        else:
            path += [0x12b, 0x131] + ([0x133] if fraction >= 65536 else [])
        return [PRIVATE + at for at in path + [0x138, 0x13d, 0x143, 0x145, 0x148, 0x14d]]
    path = [0x2c496, 0x2c49c] + ([0x2c49e, 0x2c4a0] if fraction < 65536 else [0x2c4a2])
    path += [0x2c4a7, 0x2c4a9]
    if fraction <= 0:
        path += [0x2c4ba]
    else:
        path += [0x2c4ab, 0x2c4b1] + ([0x2c4b3, 0x2c4b8] if fraction >= 65536 else [])
    return path + [0x2c4bc, 0x2c4c0, 0x2c4c6, 0x2c4cb]


def camera_homes(ratio):
    output = []
    for old, now in zip(PREVIOUS[:-1], CURRENT[:-1]):
        delta = signed(uint32(now - old))
        output.append(uint32(old + ((delta * ratio) >> 16)))
    delta = ((CURRENT[-1] - PREVIOUS[-1] + 1024) % 2048) - 1024
    product = delta * ratio
    # The owner assigns DX's low word after SHRD, retaining the high half of EDX.
    output.append(uint32(((product >> 32) & 0xffff0000) + PREVIOUS[-1] + (product >> 16)))
    return output


def replay(image, stubs, fraction, profile, *, private):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(OWNER & ~0xfff, 0x2000)
    for target, stub in stubs.items():
        cpu.mem_map(target & ~0xfff, 0x1000)
        cpu.mem_write(target, stub)
    cpu.mem_map(DATA_BASE, 0x290000)
    for page in (PRIVATE & ~0xfff, CALLER & ~0xfff, STACK_PAGE, GDT):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(GDT, bytes(8) + bytes.fromhex("ffff00000093cf00") * 2)
    cpu.reg_write(UC_X86_REG_GDTR, (0, GDT, 23, 0))
    cpu.reg_write(UC_X86_REG_SS, 8)

    regs = dict(INITIAL, eax=profile.carrier, edx=uint32(fraction))
    for name, value in regs.items():
        cpu.reg_write(REGS[name], value)
    cpu.reg_write(UC_X86_REG_EFLAGS, profile.flags)
    entry = SETUP if private else OWNER
    cpu.mem_write(PRIVATE if private else OWNER, image)
    cpu.mem_write(CALLER, b"\xe8" + pack("<i", entry - RETURN) + CLEANUP)

    stack = bytearray((i * 73 + 43) & 0xff for i in range(0x1000))
    cpu.mem_write(STACK_PAGE, bytes(stack))
    slot = signed(profile.carrier, 16)
    assert 0 <= slot < 16
    ratio_ptr = address("smoothratio")
    cpu.mem_write(ratio_ptr, pack("<I", 0xacdc0319))
    cpu.mem_write(address("player_mode", slot), bytes([profile.mode]))
    cpu.mem_write(address("player_count"), pack("<h", profile.count))
    cpu.mem_write(address("network_enabled"), bytes([profile.network]))

    # Poison every slot so using the upper carrier half or a wrong index is visible.
    arrays = {}
    for kind in ("previous", "player"):
        for axis in AXES:
            width = 2 if axis == "angle" else 4
            name = kind + "_" + axis
            data = b"".join((0x4310 + i * 7).to_bytes(width, "little") for i in range(16))
            arrays[name] = bytearray(data)
            cpu.mem_write(address(name), data)

    read = lambda addr, size: bytes(cpu.mem_read(addr, size))
    word = lambda addr: int.from_bytes(read(addr, 4), "little")
    state = lambda: {name: cpu.reg_read(reg) for name, reg in REGS.items()}
    flags = lambda: cpu.reg_read(UC_X86_REG_EFLAGS)
    trace, writes, callbacks, observations, helpers = [], [], [], {}, []
    clamp_start, store, last = (
        (PRIVATE + 0x112, PRIVATE + 0x13d, PRIVATE + 0x152) if private
        else (0x2c496, 0x2c4c0, OWNER_STOP)
    )
    native_frame = FRAME if private else FRAME - 0x6c
    live_esp = FRAME - 0x20 if private else native_frame
    return_sites = (PRIVATE + 0x14d, PRIVATE + 0x152) if private else (0x2c4cb, OWNER_STOP)
    control_flags = profile.flags & ~STATUS
    stack_writes = []

    def callback_values(index, ratio):
        if index == 0:
            return "previous", PREVIOUS, (ratio >> 1) + 0x1234
        return "player", CURRENT, ratio + profile.ratio_bias

    def on_code(uc, pc, _size, _):
        if clamp_start <= pc < last:
            trace.append(pc)
        if pc == store or pc == last:
            observations[pc] = (state(), flags())
        if pc in PRIVATE_HELPERS.values():
            helpers.append(pc)
        if pc not in stubs:
            return
        index = len(callbacks)
        assert index < len(CALLBACKS) and pc == CALLBACKS[index][1]
        current_state = state()
        stack_at_call = current_state["esp"]
        assert stack_at_call == live_esp - 4 and word(stack_at_call) == return_sites[index]
        assert word(native_frame) == profile.carrier
        ratio = signed(word(ratio_ptr))
        callbacks.append((pc, current_state, flags(), ratio))
        kind, values, new_ratio = callback_values(index, ratio)
        for axis, value in zip(AXES, values):
            width = 2 if axis == "angle" else 4
            name = kind + "_" + axis
            uc.mem_write(address(name, slot, width), value.to_bytes(width, "little", signed=True))
        uc.mem_write(ratio_ptr, pack("<I", uint32(new_ratio)))
        uc.reg_write(UC_X86_REG_EAX, EAX_AFTER[index])
        uc.reg_write(UC_X86_REG_EFLAGS, control_flags | FLAGS_AFTER[index])

    def on_write(_uc, _access, addr, size, value, _):
        if STACK_PAGE <= addr < STACK_PAGE + 0x1000:
            stack_writes.append((addr, size))
            return
        writes.append((addr, size, value))

    cpu.hook_add(UC_HOOK_CODE, on_code)
    cpu.hook_add(UC_HOOK_MEM_WRITE, on_write)
    stop = RETURN if private else OWNER_STOP
    cpu.emu_start(CALLER, stop, count=3000)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert trace == path_trace(fraction, private), trace

    clamped = min(65536, max(0, fraction))
    accumulator = uint32(min(65536, fraction))
    store_regs = dict(regs, eax=accumulator, edx=clamped, esi=slot, esp=live_esp)
    store_flags = control_flags | (result_flags(0) if fraction <= 0 else subtraction_flags(fraction, 65536))
    store_mask = LOGIC_MASK if fraction <= 0 else 0xffffffff
    actual_store, actual_flags = observations[store]
    assert actual_store == store_regs and actual_flags & store_mask == store_flags
    assert writes == [(ratio_ptr, 4, clamped)]
    assert len(callbacks) == 2
    call_regs = dict(store_regs, esp=live_esp - 4)
    call_flags, call_mask = store_flags, store_mask
    if private:
        call_regs["ebx"] = slot * 4
        call_flags, call_mask = control_flags | result_flags(slot * 4), SHIFT_MASK
    after_first = (clamped >> 1) + 0x1234
    expected_calls = (
        (CALLBACKS[0][1], call_regs, call_flags, call_mask, clamped),
        (CALLBACKS[1][1], dict(call_regs, eax=EAX_AFTER[0]),
         control_flags | FLAGS_AFTER[0], 0xffffffff, after_first),
    )
    for (pc, snapshot, ef, ratio), (want_pc, want_regs, want_ef, mask, want_ratio) in zip(callbacks, expected_calls):
        assert (pc, snapshot, ef & mask, ratio) == (want_pc, want_regs, want_ef, want_ratio)

    final_ratio = after_first + profile.ratio_bias
    assert word(ratio_ptr) == uint32(final_ratio)
    for index, seen in enumerate((clamped, after_first)):
        kind, values, _ = callback_values(index, seen)
        for axis, value in zip(AXES, values):
            width = 2 if axis == "angle" else 4
            name = kind + "_" + axis
            arrays[name][slot * width:(slot + 1) * width] = value.to_bytes(width, "little", signed=True)
    for name, expected_array in arrays.items():
        assert read(address(name), len(expected_array)) == expected_array

    fragment_regs = dict(call_regs, eax=EAX_AFTER[1], esp=live_esp)
    fragment_flags = control_flags | FLAGS_AFTER[1]
    frame_offset = native_frame - STACK_PAGE
    expected_frame = bytearray(stack[frame_offset:frame_offset + FRAME_SIZE])
    pack_into("<I", expected_frame, 0, profile.carrier)
    assert word(FRAME - 4) == RETURN
    if private:
        assert observations[last] == (fragment_regs, fragment_flags)
        assert helpers.count(PRIVATE_HELPERS["scale16_"]) == 5
        assert helpers.count(PRIVATE_HELPERS["multiply_pair_"]) == 6 and len(helpers) == 11
        for offset, value in zip(FRAME_OFFSETS, camera_homes(final_ratio)):
            pack_into("<I", expected_frame, offset, value)
        sentinel = uint32(-32769 if profile.mode == 2 else -32770)
        assert state() == dict(regs, eax=sentinel, edx=sentinel)
        assert flags() == control_flags | addition_flags(live_esp, 8)
        assert cpu.reg_read(UC_X86_REG_GS) == regs["gs"]
        assert int.from_bytes(read(FRAME - 24, 2), "little") == regs["gs"]
        save_slots = dict(ebx=-8, ecx=-12, esi=-16, edi=-20)
        lower = FRAME - 84  # deepest SCALE16 -> MULTIPLY_PAIR scratch
        assert all(lower <= at < at + size <= FRAME + FRAME_SIZE for at, size in stack_writes)
        cpu.emu_start(RETURN, RETURN + len(CLEANUP), count=1)
        assert cpu.reg_read(UC_X86_REG_EIP) == RETURN + len(CLEANUP)
        assert state() == dict(regs, eax=sentinel, edx=sentinel, esp=FRAME + FRAME_SIZE)
        assert flags() == control_flags | addition_flags(live_esp, 8)
        upper = FRAME + FRAME_SIZE
    else:
        assert not helpers
        assert state() == fragment_regs and flags() == fragment_flags
        save_slots = dict(ebx=-8, ecx=-12, esi=-16, edi=-20, ebp=-24)
        lower, upper = native_frame - 4, FRAME
        assert all(lower <= at < at + size <= upper for at, size in stack_writes)
    for register, offset in save_slots.items():
        assert word(FRAME + offset) == regs[register]
    assert read(native_frame, FRAME_SIZE) == expected_frame
    assert read(STACK_PAGE, lower - STACK_PAGE) == stack[:lower - STACK_PAGE]
    assert read(upper, STACK_PAGE + len(stack) - upper) == stack[upper - STACK_PAGE:]
    return trace, callbacks, state(), flags(), read(native_frame, FRAME_SIZE), stack_writes


def check(executable, obj):
    original, placed, private, stubs = bind_images(executable, obj)
    for profile in PROFILES:
        for fraction in FRACTIONS:
            try:
                baseline = replay(original, stubs, fraction, profile, private=False)
                assert replay(placed, stubs, fraction, profile, private=False) == baseline
                replay(private, stubs, fraction, profile, private=True)
            except AssertionError as error:
                raise AssertionError(f"renderer case carrier={profile.carrier:#010x}, EDX={fraction}") from error
    count = len(PROFILES) * len(FRACTIONS)
    print("PASS: 48 exact bytes in six cuts, one selected LE DATA relocation and two rel32 calls")
    print("PASS: complete 3376-byte owner and 217 LE relocation sites/targets match")
    print(f"PASS: {count} cases each for original, placed, and native private CALL/RET with 84-byte caller cleanup")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("object", type=Path)
    args = parser.parse_args()
    check(args.reference.read_bytes(), args.object.read_bytes())
