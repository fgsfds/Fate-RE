"""Check weapon movement and the complete rotatesprite call at two link addresses."""
import argparse
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE

from check_start_hook import DS, image
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations


ENTRY, SIZE, ROTATE = 0x37f95, 169, 0x57181
STACK, STOP = 0x3f0000, 0x3fff00
OFFSETS = {
    '_weapon_bob_angle': 0x12d84, '_weapon_bob_scale': 0x12d88,
    '_weapon_bob_limit': 0x12d8c, '_weapon_idle': 0x12d90,
    '_sintable': 0x2300a0, '_window_left': 0x286b9c, '_window_top': 0x286b94,
    '_window_right': 0x286b98, '_window_bottom': 0x286b90,
}
DATA = {name: DS + offset for name, offset in OFFSETS.items()}
WINDOW = (-27, -3, 315, 198)


def exercise(entry, body, visited, tile, moving, running, x, y, phase, scale, wave):
    state = DATA['_weapon_bob_limit']
    writable = (Region('limit', state, 4), Region('idle', DATA['_weapon_idle'], 1))
    cpu = Machine(Contract(entry, STOP, STACK, 12, instruction_limit=100), body, writable)
    cpu.add_code(ROTATE, b'\xc2\x20\x00')  # Eight dword arguments, callee cleanup.
    cpu.write(state, b'\xa5' * 5)
    cpu.write(DATA['_weapon_bob_angle'], pack('<ii', phase, scale))
    cpu.write(DATA['_sintable'] + 2 * (phase & 2047), pack('<h', wave))
    for side, value in zip(('left', 'top', 'right', 'bottom'), WINDOW):
        cpu.write(DATA['_window_' + side], pack('<i', value))

    def trace(guest, pc, size, _):
        if pc == ROTATE:
            sp = cpu.register('esp')
            assert sp == STACK - 52
            assert cpu.read(sp, 4) == pack('<I', entry + 0xa0)
            cpu.record('rotate', *(cpu.register(reg) for reg in ('eax', 'edx', 'ebx', 'ecx')),
                       *unpack('<I7i', cpu.read(sp + 4, 32)), cpu.read(state, 5))
        else:
            visited.add(pc - entry)

    cpu.cpu.hook_add(UC_HOOK_CODE, trace)
    result = cpu.run(dict(eax=tile, edx=0x87654321, ebx=moving, ecx=running,
                          esi=0x12345678, edi=0xabcd, ebp=0x33333333), (x, y))
    limit, idle = pack('<i', 144 if running else 64), bytes([not moving])
    assert result.memory == {'limit': limit, 'idle': idle}
    horizontal = (x + (phase >> 8) - 16) & 0xffff
    vertical = (y + scale * (wave >> 11) + 9) & 0xffff
    expected = ('rotate', horizontal << 16, vertical << 16, 65536, 0, tile & 0xffffffff,
                -64, 0, 18, *WINDOW, limit + idle)
    assert result.calls == (expected,), (result.calls, expected)


def check(executable, blob):
    def linked(data, entry):
        return bind_leaf_details(blob, 'draw_weapon_overlay_', data, address=entry,
                                 functions={'rotatesprite_': ROTATE})

    code, refs = linked(OFFSETS, ENTRY)
    raw = ENTRY + 0x25600
    assert len(code) == SIZE and code == executable[raw:raw + SIZE] and len(refs) == 11
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], ENTRY)
    original = image(executable)[ENTRY:ENTRY + SIZE]
    loaded, fields = linked(DATA, ENTRY)
    alternate = 0x340000
    moved, other = linked(DATA, alternate)
    assert loaded == original and len(moved) == SIZE
    assert fields == other == {k: v + DS for k, v in refs.items()}
    assert moved[:0x9c] == loaded[:0x9c] and moved[0xa0:] == loaded[0xa0:]
    cases = (
        # tile, moving, running, x, y, phase, scale, sine sample
        (0, 0, 0, 16, -9, 0, 64, 0),
        (17, 1, 0, 80, 200, 2047, 7, 16384),
        (0x12345678, 0, -1, -30, 0, -1, 20, -1),
        (-1, -1, 1, 0, 30, -2048, -3, -32768),
        (0x8000, 256, 256, 0x7fffffff, -0x80000000, 0x7fffffff, 0x7fffffff, 32767),
        (0x80000000, -256, 0, -0x80000000, 0x7fffffff, -0x80000000, -0x80000000, -2049),
        (0x11110028, 0, 2, -190, -128, 0x107ff, 0x12345, 2047),
    )
    offsets = {pc for pc, _, _, _ in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(original, 0)}
    assert len(offsets) == 51
    for entry, body in ((ENTRY, original), (ENTRY, loaded), (alternate, moved)):
        visited = set()
        for case in cases:
            exercise(entry, body, visited, *case)
        assert visited == offsets
    print(f'PASS: weapon overlay, 169 bytes, 11 LE sites, {len(cases)} cases, all 51 instructions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
