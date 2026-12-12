"""Guard typed slot promotions and scaled indices in the actor initializer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from unicorn import x86_const as x86

import bind_board_actor as group
import check_board_actor_groups as base
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v


# Input and output indices in base.REGS, scale and production count.
HELPERS = {
    'actor_slot_index_': (0, 3, 1, 235),
    'actor_row_index_': (0, 1, 1, 181),
    'actor_destination_offset_': (0, 3, 16, 20),
    'actor_position_index_': (1, 3, 3, 11),
    'actor_tile_index_': (1, 3, 9, 21),
}


def check_private(original, code, src, dst, scale):
    memory, regs = base.seed(original, 7)
    for slot in (0, 1, 500):
        inputs = list(regs)
        inputs[src] = slot if src else 0xbeef0000 | slot
        expected = inputs.copy()
        value = expected[dst] = slot * scale
        flags = 0xad7
        result = base.execute(memory, inputs, flags, code, 0x50000, function=True, full=True)
        assert result[:3] == (bytes(memory[DS:DS+base.DATA_SIZE]), [], tuple(expected))
        assert result[4] == 0
        if scale == 1:
            assert result[3] == flags
        else:
            parity = (value & 255).bit_count() % 2 == 0
            assert result[3] & 0xc5 == (4 * parity | 64 * (value == 0))
            assert (result[3] ^ flags) & ~0x8d5 == 0


def verify_indices(build, exe, original):
    pointers = read_le_fixups(exe)['pointers']
    live = {}
    total = 0
    for layout in group.INDEX_LAYOUTS:
        ctx, phases = layout['context'], layout['phases']
        public = ctx['public']
        src, dst, scale, count = HELPERS[public]
        assert len(phases) == count
        blob = (build / (ctx['object'] + '.obj')).read_bytes()
        code, data = v.bind_leaf_details(blob, public, v.DATA_OFFSETS, address=0x50000)
        assert not data and code[-1] == 0xc3
        check_private(original, code, src, dst, scale)
        for row in phases:
            addr, slot = row['address'], row['slot']
            assert 0 <= slot < 501 and addr not in live
            live[addr] = (base.REGS[src] if src else x86.UC_X86_REG_AX, slot)
            raw, data = v.bind_leaf_details(blob, row['symbol'], v.DATA_OFFSETS, address=addr)
            assert not data and raw == code[:-1] == original[addr:addr+len(raw)]
            v.verify_leaf_relocations(raw, data, pointers, addr)
            total += len(raw)
        for offset in (0, len(code)-1):
            changed = mutate_public_byte(blob, public, offset)
            try:
                v.bind_leaf_details(changed, phases[0]['symbol'], v.DATA_OFFSETS)
            except ValueError as error:
                assert 'complete context digest' in str(error), str(error)
            else:
                raise AssertionError(public)
    assert total == 1592 and len(live) == 468
    return live, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    live, total = verify_indices(args.build, exe, original)
    _, placed, _ = base.bind_production(exe, args.build)
    begin = group.LAYOUT['original_address']
    size = group.LAYOUT['original_size']
    cases = []
    for seed, flags in ((0, 0x202), (7, 0xad7), (0xdeadbeef, 0x202)):
        memory, regs = base.seed(original, seed)
        results = []
        for body in (original[begin:begin+size], placed):
            seen = []

            def watch(cpu, address):
                if address in live:
                    reg, value = live[address]
                    assert cpu.reg_read(reg) == value
                    seen.append(address)

            results.append(base.execute(memory, regs, flags, body, begin, function=True,
                                        full=True, watch=watch))
            assert seen == sorted(live)
        assert results[0] == results[1] and len(results[0][1]) == 3079
        cases.append(dict(seed=seed, flags=flags, writes=len(results[0][1])))

    report = dict(status='PASS', placed_c_bytes=total, index_sites=len(live), cases=cases)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {total} bytes, {len(live)} index computations, {len(cases)} initializer replays')


if __name__ == '__main__':
    main()
