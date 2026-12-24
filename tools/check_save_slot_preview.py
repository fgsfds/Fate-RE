"""Verify save-preview state and call contracts with rendering stubbed."""
import argparse
from pathlib import Path
from struct import pack, unpack
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from check_map_overlay_traversal import DS, STACK, engine, image
from le_fixups import read_le_fixups
from bind_menus import BASE as UNIT, bind, function_view
from verify_c_leaf import verify_leaf_relocations
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
)
REGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
PRESERVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
CASES = ((False, 0, 0), (True, 0, 0), (True, 32768, 511),
         (True, 65536, 511), (True, 98304, 511), (True, -32768, 511))
ENTRY, SIZE, STOP, RETURN = 0x39a02, 579, 0x70000, 0x39481
CALLS = ((0x27, 0x5d2f4), (0x17f, 0x44796), (0x184, 0x4cc8a),
         (0x1f9, 0x37f95), (0x217, 0x5d46d), (0x23e, RETURN))


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value

def scaled(value, scale):
    return (signed(value) * signed(scale) >> 16) & 0xffffffff

def check(memory, case, entry=ENTRY, group=None, visited=None):
    enabled, scale, tile = case
    cpu = engine(memory)
    shared_return = RETURN + entry - ENTRY
    if group is not None:
        # Exercise the compiler's actual shared epilogue at both load bases.
        cpu.mem_write(UNIT + entry - ENTRY, group)
    if visited is not None:
        def observe(guest, pc, size, context):
            if entry <= pc < entry + SIZE:
                visited.add(pc - entry)
            else:
                assert shared_return <= pc < shared_return + 7 or pc in {address for _, address in CALLS[:-1]}
        cpu.hook_add(UC_HOOK_CODE, observe)
    listener, sprite, sector, slot = 1, 13, 2, 3
    descriptor = DS + 0x180000
    cpu.mem_write(descriptor, bytes([0xa5]) * 24)
    cpu.mem_write(DS + 0x173fc0 + slot * 4, pack("<I", descriptor))
    cpu.mem_write(DS + 0x203c98, pack("<I", int(enabled)))
    cpu.mem_write(DS + 0x3cfa, pack("<h", listener))
    cpu.mem_write(DS + 0x62f2c + listener * 2, pack("<h", sprite))
    cpu.mem_write(DS + 0x5acfc + listener * 2, pack("<h", sector))
    cpu.mem_write(DS + 0x770bc, pack("<i", scale))
    flags = DS + 0x2040ad + sprite * 44
    cpu.mem_write(flags, b"\x21")
    values = ((0x2caac, 0x5ad9c, 100, -500),
              (0x2caec, 0x5ad5c, -200, 850),
              (0x2ca6c, 0x5ad1c, 30000, -21000),
              (0x2ca2c, 0x62f8c, 92, 104),
              (0x2cb2c, 0x5ae1c, 10, 21))
    interpolated = []
    for old_off, new_off, before, after in values:
        cpu.mem_write(DS + old_off + listener * 4, pack("<i", before))
        cpu.mem_write(DS + new_off + listener * 4, pack("<i", after))
        interpolated.append((before + scaled(after - before, scale)) & 0xffffffff)
    old_angle, angle = 2000, 40
    cpu.mem_write(DS + 0x209fc + listener * 2, pack("<h", old_angle))
    cpu.mem_write(DS + 0x6308c + listener * 2, pack("<h", angle))
    angle_delta = ((angle + 1024 - old_angle) & 2047) - 1024
    draw_angle = signed(old_angle + scaled(angle_delta, scale), 16) & 0xffffffff
    cpu.mem_write(DS + 0x2be4, pack("<h", tile))
    cpu.mem_write(DS + 0x7dee8, pack("<hh", -11, 23))
    cpu.mem_write(DS + 0x5ac8c + listener * 5, pack("<bbbH", -2, 1, 4, 0x03ff))
    cpu.mem_write(DS + 0x27c3bc + sector * 40, pack("<b", -12))
    originals = tuple(0x12340000 + i for i in range(len(PRESERVED)))
    for reg, value in zip(PRESERVED, originals):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_X86_REG_EAX, 0x43210000 | slot)
    cpu.mem_write(STACK, pack("<I", STOP))
    callbacks = []
    def capture(emu, address, size, user):
        args = tuple(emu.reg_read(r) for r in REGS)
        sp = emu.reg_read(UC_X86_REG_ESP)
        stack = tuple(unpack("<3I", emu.mem_read(sp, 12)))
        callbacks.append((address, args, stack, emu.mem_read(flags, 1)[0]))
        for reg in REGS:
            emu.reg_write(reg, 0xdead1234)
    for address in (0x5d2f4, 0x44796, 0x4cc8a, 0x37f95, 0x5d46d):
        cpu.mem_write(address, b"\xc2\x08\x00" if address in (0x44796, 0x37f95) else b"\xc3")
        cpu.hook_add(UC_HOOK_CODE, capture, begin=address, end=address)
    cpu.emu_start(entry, STOP, count=1000)
    expected_order = [0x5d2f4, 0x44796, 0x4cc8a] + ([0x37f95] if tile else []) + [0x5d46d] if enabled else []
    if [r[0] for r in callbacks] != expected_order:
        return False
    if enabled:
        if callbacks[0][1][:3] != (4094, 200, 320):
            return False
        room = callbacks[1]
        if room[1] != (interpolated[0], interpolated[1], interpolated[2], draw_angle):
            return False
        if room[2] != (entry + 0x184, interpolated[3], sector) or not room[3] & 128:
            return False
        if tile:
            weapon = callbacks[3]
            if weapon[1] != (tile, (-12) & 0xffffffff, (-2 | 1 | 4) & 0xffffffff, 256):
                return False
            if weapon[2] != (entry + 0x1fe, (-11) & 0xffffffff, 23):
                return False
    expected_descriptor = bytearray([0xa5] * 24)
    if enabled:
        expected_descriptor[7:15] = pack("<II", 4094, 24576)
    return (cpu.reg_read(UC_X86_REG_EIP) == STOP
            and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
            and tuple(cpu.reg_read(r) for r in PRESERVED) == originals
            and bytes(cpu.mem_read(descriptor, 24)) == bytes(expected_descriptor)
            and cpu.mem_read(flags, 1)[0] == 0x21)


def verify(executable, blob):
    memory = image(executable)
    name = 'render_save_slot_preview_'
    code, refs, local, _ = function_view(bind(blob), name)
    assert not local
    raw = ENTRY + 0x25600
    assert len(code) == SIZE and code == executable[raw:raw + SIZE] and len(refs) == 51
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    original = memory[ENTRY:ENTRY + SIZE]
    assert memory[RETURN:RETURN + 7] == bytes.fromhex('5d 5f 5e 5a 59 5b c3')
    offsets = {pc for pc, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(original, 0)}
    assert len(offsets) == 127
    relative = {i for offset, _ in CALLS[:-1] for i in range(offset + 1, offset + 5)}
    for entry in (ENTRY, 0x340000):
        group = bind(blob, loaded=True, base=UNIT + entry - ENTRY)
        body, fields, _, _ = function_view(group, name)
        assert group[0][RETURN-UNIT:RETURN-UNIT+7] == memory[RETURN:RETURN+7]
        assert fields == {k: DS + value for k, value in refs.items()}
        assert len(body) == SIZE
        assert all(x == y or i in relative for i, (x, y) in enumerate(zip(original, body)))
        for offset, target in CALLS:
            assert body[offset] == (0xe9 if target == RETURN else 0xe8)
            delta, = unpack('<i', body[offset + 1:offset + 5])
            assert entry + offset + 5 + delta == target + (entry - ENTRY if target == RETURN else 0)
        if entry == ENTRY:
            assert body == original
        visited = set()
        for case in CASES:
            assert check(memory, case, entry, group[0], visited), (hex(entry), case)
        assert visited == offsets, (offsets - visited, visited - offsets)
    for address, before, after in ((0x39a1b, 0x40, 0x41), (0x39c3a, 0x60, 0x61), (0x39b44, 0x07, 0x03)):
        assert memory[address] == before, (hex(address), memory[address])
        altered = memory[:address] + bytes([after]) + memory[address+1:]
        assert not check(altered, CASES[3]), hex(address)
    print("PASS: 579 bytes, 51 LE sites, 127 instructions, six cases at two addresses and three mutations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--object", type=Path, required=True)
    args = parser.parse_args()
    verify(args.exe.read_bytes(), args.object.read_bytes())


if __name__ == "__main__":
    main()
