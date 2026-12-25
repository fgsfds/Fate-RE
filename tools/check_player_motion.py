"""Compare the linked player prefix and complete relocated C phases."""
import argparse
from pathlib import Path
from struct import pack, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

import check_player_entry as entry
import check_player_mouse as mouse
import player_move_layout as layout
from le_fixups import pointer_range, read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, TARGET_SHA256,
                           bind_leaf_details, verify_leaf_relocations)
from verify_c_suite import OBJECT_NAMES

START = layout.ENTRY
FRAME = entry.FRAME
STOP = START + layout.LENGTH


def placed(reference, build, pointers):
    """Rebuild every prefix byte and DATA operand independently of the link."""
    prefix = bytearray(layout.LENGTH)
    refs = {}
    covered = set()
    raw = START + 0x25600
    names = list(layout.RETAIN) + [row[0] for row in layout.RUNS]
    for name in names:
        offset, size = LEAVES[name]
        pos = offset - raw
        blob = (build / (OBJECT_NAMES[name] + '.obj')).read_bytes()
        code, sites = bind_leaf_details(blob, name, DATA_OFFSETS, address=START + pos,
                                        functions=FUNCTION_ADDRESSES, code_bindings={})
        assert len(code) == size and code == reference[offset:offset + size], name
        verify_leaf_relocations(code, sites, pointers, START + pos, code_bindings={})
        assert covered.isdisjoint(range(pos, pos + size))
        covered.update(range(pos, pos + size))
        prefix[pos:pos + size] = code
        refs.update({pos + k: target + entry.DS for k, target in sites.items()})
    assert len(names) == 18 and covered == set(range(layout.LENGTH))
    assert len(refs) == 81 and refs == pointer_range(pointers, START, layout.LENGTH)
    return entry.load(prefix, refs)


def relocated(blob, base):
    """Use the complete objects, including stack adjustments and private returns."""
    out = bytearray()
    machine = Cs(CS_ARCH_X86, CS_MODE_32)
    edges = set()
    functions = dict(FUNCTION_ADDRESSES)
    # Route the exceptional exit through a stack check before the shared return.
    functions['finish_player_motion_'] = base + 0x500
    for public, (offset, size, _) in layout.PUBLICS.items():
        assert len(out) == offset
        pc = base + offset
        code, sites = bind_leaf_details(blob, public, DATA_OFFSETS, address=pc,
                                        functions=functions, code_bindings={})
        assert len(code) == size and code[-1] == 0xc3
        code = entry.load(code, {k: value + entry.DS for k, value in sites.items()})
        decoded = list(machine.disasm_lite(code, pc))
        assert sum(n for _, n, _, _ in decoded) == size
        edges.update(addr for addr, _, _, _ in decoded)
        out.extend(code)
    for _, public, _, src, n in layout.RUNS:
        first = base + layout.PUBLICS[public][0] + src
        assert {first, first + n} <= edges
    assert len(out) == 953
    return bytes(out), edges


def replay(memory, prefix, case, base, code, seen):
    first, axes, collision, look = [base + pos for pos, _, _ in layout.PUBLICS.values()]
    deferred = case.get('defer', 0) == 1
    negative = case.get('status', 0) < 0
    end = mouse.EXIT if negative else STOP
    sp, ip = entry.REG['esp'], entry.UC_X86_REG_EIP
    saved = None
    visited = []

    def enter(cpu, target, resume, extra=0):
        nonlocal saved
        assert saved is None and cpu.reg_read(sp) == FRAME
        # The private return replaces a caller home. The entry function
        # first reserves a dword for its own Z pointer spill.
        saved = bytes(cpu.mem_read(FRAME, 4 + extra))
        cpu.mem_write(FRAME + extra, pack('<I', resume))
        cpu.reg_write(sp, FRAME + extra)
        cpu.reg_write(ip, target)
        visited.append(target)

    def leave(cpu, jumped=False):
        nonlocal saved
        assert saved is not None
        assert cpu.reg_read(sp) == (FRAME if jumped else FRAME + len(saved))
        cpu.mem_write(FRAME, saved)
        cpu.reg_write(sp, FRAME)
        saved = None

    def bridge(cpu, pc, calls):
        if base <= pc < base + len(code):
            seen.add(pc)
        elif pc == START + 9:
            cpu.mem_write(base, code)
            enter(cpu, first, START + 0xb2, 4)
        elif pc == START + 0xb2:
            assert not deferred
            leave(cpu)
            enter(cpu, axes, START + 0x273)
        elif pc == START + 0x26c:
            assert deferred
            # Only this spill changes slots. The normal path must not touch it.
            z = bytes(cpu.mem_read(FRAME, 4))
            assert unpack('<I', z)[0] == mouse.ADDR['z'] + case.get('player', 0) * 4
            leave(cpu, jumped=True)
            cpu.mem_write(FRAME + 0x10, z)
        elif pc == START + 0x273:
            if not deferred:
                leave(cpu)
            enter(cpu, collision, START + 0x313)
        elif pc == START + 0x313:
            leave(cpu)
        elif pc == START + 0x3db:
            enter(cpu, look, base + 0x504)
        elif pc in (base + 0x500, base + 0x504):
            assert (pc == base + 0x500) == negative
            leave(cpu, jumped=negative)
            cpu.reg_write(ip, end)
        return False

    result = entry.replay(memory, prefix, case, state_factory=mouse.state, end=end,
                          expected_esi=0 if negative else case.get('player', 0),
                          addresses=mouse.ADDR, callback_handler=bridge)
    expected = [first, collision, look] if deferred else [first, axes, collision, look]
    assert saved is None and visited == expected
    return result


def check(exe, build):
    reference = exe.read_bytes()
    assert entry.checksum(reference) == TARGET_SHA256
    memory = entry.image(reference)
    pointers = read_le_fixups(reference)['pointers']
    original = bytes(memory[START:STOP])
    prefix = placed(reference, build, pointers)
    assert prefix == original
    blob = (build / 'pmotion.obj').read_bytes()
    cases = mouse.cases()
    baseline = [mouse.replay(memory, original, case) for case in cases]
    for base in (entry.PRIVATE, entry.PRIVATE - 0x1000):
        code, edges = relocated(blob, base)
        seen = set()
        for case, expected in zip(cases, baseline):
            assert replay(memory, prefix, case, base, code, seen) == expected, case['name']
        assert seen == edges, (len(seen), len(edges), sorted(edges - seen))
    print(f'PASS: {len(cases)} player paths at two private addresses, '
          f'{len(edges)} instructions, 18 placements and 81 DATA operands')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.exe, args.build)
