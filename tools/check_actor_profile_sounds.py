"""Exercise both profiles' sight and action switches through playback."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as x86

from actor_profile_sounds import OWNERS, placements, size
from actor_sound_state import placements as updates
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

RANDOM, PLAY = 0x602d0, 0x34f79
STACK = 0x3ff000
AX, BX, CX, DX = (x86.UC_X86_REG_EAX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_EDX)
SLOTS = ((31, 5), (56, 2), (84, 3), (70, 3))
# Model the original branch destinations independently of the C layout.
SIGHT_STACK = ((0x75, 0xa2, 0xcc, 0xf6), 0x12a)
PATHS = {
    'five': (((0x2b8, 0x2e0, 0x308, 0x330), 0x362),
             ((0x415, 0x43d, 0x45f, 0x481), 0x4ad),
             ((0x569, 0x591, 0x5b3, 0x5d5), 0x601)),
    'four': (((0x76, 0x9e, 0xc6, 0xee), 0x120),
             ((0x20a, 0x232, 0x254, 0x276), 0x2a2),
             ((0x359, 0x381, 0x3a3, 0x3c5), 0x3f1)),
    'three': (SIGHT_STACK, ((0x219, 0x243, 0x265, 0x287), 0x2b3),
              ((0x366, 0x390, 0x3b2, 0x3d4), 0x400)),
    'six': (SIGHT_STACK, ((0x1d4, 0x1fe, 0x220, 0x242), 0x26e),
            ((0x320, 0x34a, 0x36c, 0x38e), 0x3ba)),
}
VALUES = (0, 1, 2, 3, 4, 5, 0x7fff, -7)


def exercise(body, base, mode):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(base, body)
    calls = []

    def record(machine, address, length, data):
        if address == RANDOM:
            calls.append('random')
            machine.reg_write(AX, value & 0xffffffff)
        else:
            calls.append(tuple(machine.reg_read(reg) for reg in (AX, DX, BX, CX)))

    for routine in (RANDOM, PLAY):
        cpu.mem_write(routine, b'\xc3')
        cpu.hook_add(UC_HOOK_CODE, record, begin=routine, end=routine)
    for path, (offsets, end) in enumerate(PATHS[mode]):
        # Test each branch directly as well as via the switch.
        trials = [(slot, offset, None) for slot, offset in enumerate(offsets)]
        entry = offsets[0] - (57 if path else 61)
        tiles = {0x8f8: 0, 0x966: 0, 0x9b8: 1, 0xa02: 2, 0xa70: 3}
        trials.extend((slot, entry, tile) for tile, slot in tiles.items())
        invalid = {0, 0xffff} | {tile + delta for tile in tiles for delta in (-1, 1)}
        for tile in sorted(invalid):
            calls.clear()
            cpu.reg_write(AX, 0xdead0000 | tile)
            cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
            cpu.emu_start(base + entry, base + end, count=20)
            assert not calls and cpu.reg_read(x86.UC_X86_REG_EIP) == base + end
            assert cpu.reg_read(AX) == 0xdead0000 | tile
            assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK
        for slot, offset, tile in trials:
            first, count = SLOTS[slot]
            for value in VALUES:
                index = 123 + slot * 11 + path
                x, y = 0xf0000040 + index, 0x11223344 - index
                cpu.mem_write(DS + 0x2040a0 + index * 44, pack('<II', x, y))
                for reg in (AX, BX, CX, DX, x86.UC_X86_REG_ESI):
                    cpu.reg_write(reg, 0xbaad0000 + reg)
                if tile is not None:
                    cpu.reg_write(AX, 0xdead0000 | tile)
                # Action choices after the first inherit the scaled byte offset.
                scaled = path != 0 and slot != 0
                stacked = mode in ('three', 'six') and not scaled
                di = 0xabcd0000 | (index + 1 if scaled or stacked else index)
                frame = pack('<III', 0xabcdef01, 0xbeef0000 | (index if stacked else index + 2), 123)
                cpu.mem_write(STACK, frame)
                cpu.reg_write(x86.UC_X86_REG_EDI, di)
                if scaled:
                    cpu.reg_write(DX, index * 44)
                cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
                calls.clear()
                cpu.emu_start(base + offset, base + end, count=40)
                remainder = abs(value) % count
                expected = first + (-remainder if value < 0 else remainder)
                assert calls == ['random', (expected, x, y, 4)], (base, path, slot, value, calls)
                assert cpu.reg_read(x86.UC_X86_REG_EIP) == base + end
                assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK
                assert cpu.reg_read(x86.UC_X86_REG_EDI) == di
                assert cpu.mem_read(STACK, len(frame)) == frame


    # Continue through the stores on both the silent path and a played tile.
    extents = {'three': (78, 12, 19), 'four': (74, 19, 19),
               'five': (19, 22, 27), 'six': (7, 12, 12)}
    for path, (offsets, end) in enumerate(PATHS[mode]):
        entry = offsets[0] - (57 if path else 61)
        stop = base + end + extents[mode][path]
        for tile in (0xffff, 0x966):
            for actor, toggle in ((-1, -3), (12, 1), (43, 2)):
                index = 150 + path
                x, y, sector = 0xffff4321, 0x81234567, -7
                cpu.mem_write(DS + 0x2040a0 + index * 44, pack('<II', x, y))
                cpu.mem_write(DS + 0x2040b8 + index * 44, pack('<h', sector))
                cpu.mem_write(DS + 0x2297, pack('<h', toggle))
                stacked = mode in ('three', 'six')
                di = 0x88880000 | (index + 1 if stacked else index)
                frame = pack('<III', 0xaaaa0000 | (actor & 0xffff),
                             0xbbbb0000 | (index if stacked else index + 2), 0x12345678)
                cpu.mem_write(STACK, frame)
                cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
                cpu.reg_write(x86.UC_X86_REG_EDI, di)
                cpu.reg_write(AX, 0xdead0000 | tile)
                value = 3
                calls.clear()
                writes = {}
                if mode in ('three', 'four'):
                    writes[0x7df03] = bytes([0])
                    if mode == 'four' or path != 1:
                        writes[0x7f0a0] = bytes([2])
                    if path == 0:
                        writes.update({0x799e8: pack('<I', x), 0x7a1bc: pack('<I', y),
                                       0x7d2e4: pack('<h', sector)})
                elif mode == 'five':
                    writes[0x7f0a0] = bytes([0])
                    if path:
                        writes[0x7d2e4] = pack('<h', -1)
                elif path:
                    writes[0x7f0a0] = bytes([0])
                guards = {}
                for field, width in ((0x799e8, 4), (0x7a1bc, 4), (0x7d2e4, 2),
                                     (0x7df03, 1), (0x7f0a0, 1)):
                    address = DS + field + actor * width
                    initial = bytes([0x55]) * width
                    cpu.mem_write(address - 1, b'\xaa' + initial + b'\xcc')
                    guards[address - 1] = b'\xaa' + writes.get(field, initial) + b'\xcc'
                cpu.emu_start(base + entry, stop, count=80)
                assert cpu.reg_read(x86.UC_X86_REG_EIP) == stop
                assert calls == ([] if tile == 0xffff else ['random', (34, x, y, 4)])
                if path == 0:
                    assert cpu.reg_read(AX) == toggle & 0xffffffff
                assert cpu.reg_read(x86.UC_X86_REG_EDI) == di
                assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK
                assert cpu.mem_read(STACK, len(frame)) == frame
                for address, expected in guards.items():
                    assert cpu.mem_read(address, len(expected)) == expected, (mode, path, address)


def check(exe, build):
    mapped = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + value for name, value in DATA_OFFSETS.items()}
    for _, mode, base, length in OWNERS:
        original = bytes(mapped[base:base + length])
        restored = bytearray(original)
        total = sites = 0
        choices = [(sym, at, size(public), unit) for sym, at, public, unit in placements()]
        choices.extend((sym, at, n, 'sndstate') for sym, at, n, _ in updates())
        for symbol, address, count, unit in choices:
            if not base <= address < base + length:
                continue
            blob = (build / (unit + '.obj')).read_bytes()
            raw, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES)
            start = address + 0x25600
            assert len(raw) == count and raw == exe[start:start + len(raw)]
            verify_leaf_relocations(raw, refs, pointers, address)
            body, _ = bind_leaf_details(blob, symbol, loaded, address=address, functions=FUNCTION_ADDRESSES)
            restored[address - base:address - base + len(body)] = body
            total += len(body)
            sites += len(refs)
        expected = {'three': (773, 36), 'four': (761, 37), 'five': (717, 30), 'six': (695, 27)}
        assert (total, sites) == expected[mode] and original == restored
        exercise(original, base, mode)
        exercise(bytes(restored), base, mode)
    print('PASS: 5197 exact bytes, 233 LE sites, 672 direct, 1092 switch and 126 state cases on original and restored paths')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
