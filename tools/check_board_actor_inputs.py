"""Guard hoisted field values and split index computations in the actor initializer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from unicorn import x86_const as x86

import bind_board_actor as group
import check_board_actor_groups as base
from check_start_hook import image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v


def verify_inputs(build, exe, original):
    pointers = read_le_fixups(exe)['pointers']
    stores = {p['store']: p for p in group.REGISTER_LAYOUT['phases']}
    checks = {}
    total = values = scales = 0

    def expect(address, register, value):
        checks.setdefault(address, []).append((getattr(x86, 'UC_X86_REG_' + register.upper()), value))

    for layout in group.INPUT_LAYOUTS:
        ctx = layout['context']
        blob = (build / (ctx['object'] + '.obj')).read_bytes()
        bind = base._actor_slice_binder(blob, ctx['public'], v.DATA_OFFSETS)
        for row in layout['phases']:
            addr = row['address']
            raw, data = bind(row['symbol'], addr, {})
            end = addr + len(raw)
            assert not data and raw == original[addr:end]
            v.verify_leaf_relocations(raw, data, pointers, addr)
            total += len(raw)
            if 'consumer' in row:
                values += 1
                consumer = stores[row['consumer']]
                assert end <= consumer['store'] and row['end'] <= consumer['begin']
                if row['kind'] == 'slot':
                    assert row['reg'] == 'eax' and row['value'] == consumer['slot']
                else:
                    assert row['reg'] == consumer['reg'] and row['value'] == consumer['value']
                for where in (end, consumer['store']):
                    expect(where, row['reg'], row['value'])
                continue

            scales += 1
            slot = row['slot']
            assert 0 <= slot < 501
            if ctx['public'] == 'actor_destination_offset_':
                assert (row['begin'], row['end']) == (3, 6)
                expect(addr, 'edx', slot)
                expect(end, 'edx', slot * 16)
            else:
                factor = {'actor_tile_index_': 8, 'actor_position_index_': 4}[ctx['public']]
                result = slot * (9 if factor == 8 else 3)
                before, after = {(0, 2): (None, slot), (2, 5): (slot, slot * factor),
                                 (5, 7): (slot * factor, result)}[row['begin'], row['end']]
                expect(addr, 'ebx', slot)
                if before is not None:
                    expect(addr, 'edx', before)
                expect(end, 'edx', after)
    assert (values, scales, total) == (272, 119, 1153)
    return checks, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    live, total = verify_inputs(args.build, exe, original)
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
                    for reg, value in live[address]:
                        assert cpu.reg_read(reg) == value, (hex(address), reg, value)
                    seen.append(address)

            results.append(base.execute(memory, regs, flags, body, begin, function=True,
                                        full=True, watch=watch))
            assert seen == sorted(live)
        assert results[0] == results[1] and len(results[0][1]) == 3079
        cases.append(dict(seed=seed, flags=flags, writes=len(results[0][1])))

    report = dict(status='PASS', placed_c_bytes=total, input_sites=272, scaling_sites=119, cases=cases)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {total} bytes, 391 setup and scaling instructions, {len(cases)} initializer replays')


if __name__ == '__main__':
    main()
