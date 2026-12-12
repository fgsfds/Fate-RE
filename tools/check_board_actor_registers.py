"""Guard indexed actor field writes and their live register inputs."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from unicorn import x86_const as x86

import bind_board_actor as group
import check_board_actor_groups as base
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v


# Field base, record stride, multiplier for live EDX, width.
FIELDS = {
    'actor_enabled': (0x7ecb6, 1, 1, 1),
    'actor_board': (0x7eac1, 1, 1, 1),
    'actor_profile': (0x7e8cc, 1, 1, 1),
    'actor_projectile_type': (0x7eeab, 1, 1, 1),
    'actor_mode': (0x7f67f, 1, 1, 1),
    'actor_sequence_initial': (0x7e4e2, 1, 1, 1),
    'actor_z_offset': (0x79214, 4, 1, 4),
    'actor_health': (0x7cefa, 2, 1, 2),
    'saved_actor_lotag': (0x7d6ce, 2, 1, 2),
    'saved_x': (0x772c4, 12, 3, 4),
    'saved_y': (0x772c8, 12, 3, 4),
    'first': (0x78a40, 4, 1, 2),
    'x': (0x729fc, 16, 16, 4),
    'y': (0x72a00, 16, 16, 4),
    'parameter_one': (0x72a04, 16, 16, 4),
    'parameter_two': (0x72a08, 16, 16, 4),
    **{f'tile{i}': (0x7abc0 + 2*i, 18, 9, 2) for i in range(7)},
}


def verify_fields(blob, phases, exe, original, natural, bindings):
    pointers = read_le_fixups(exe)['pointers']
    bind = base._actor_slice_binder(blob, phases[0]['public'], v.DATA_OFFSETS)
    live = {}
    total = 0
    for row in phases:
        addr, store, slot = row['address'], row['store'], row['slot']
        field, stride, index, width = FIELDS[row['field']]
        assert 0 <= slot < 501 and addr <= store and store not in live
        assert 0 <= row['value'] < 1 << (8*width)
        reg = getattr(x86, 'UC_X86_REG_' + row['reg'].upper())
        live[store] = (reg, row['value'], slot*index)
        size = row['end'] - row['begin']
        # Every selected range ends in a memory store with disp32.
        site = size - 4
        raw, data = bind(row['symbol'], addr, {})
        assert data == {site: field}
        assert raw == exe[addr+0x25600:addr+0x25600+size]
        v.verify_leaf_relocations(raw, data, pointers, addr)
        assert bindings[row['begin'] + site] == DS + field
        assert natural[row['begin']:row['end']] == original[addr:addr+size]
        total += size
    assert total == 3917 and len(live) == 469
    return live, total


def check_private(memory, regs, flags, natural, phases):
    model = bytearray(memory[DS:DS+base.DATA_SIZE])
    writes = []
    for row in phases:
        field, stride, _, width = FIELDS[row['field']]
        offset = field + row['slot'] * stride
        # The standalone helper receives one EBP. Production changes it
        # between slices, so the complete initializer checks those values.
        value = regs[6] if row['reg'] == 'ebp' else row['value']
        writes.append((DS+offset, width, value))
        model[offset:offset+width] = value.to_bytes(width, 'little')
    result = base.execute(memory, regs, flags, natural, 0x50000, function=True, full=True)
    assert result[:3] == (bytes(model), writes, (192, *regs[1:]))
    assert result[4] == 20
    # Final SHL of slot 192 by four leaves even parity and a positive result.
    assert result[3] & 0xc5 == 4 and (result[3] ^ flags) & ~0x8d5 == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    blob = (args.build / 'actreg.obj').read_bytes()
    public = 'board_actor_register_context_'
    phases = group.REGISTER_LAYOUT['phases']
    values = {key: DS + value for key, value in v.DATA_OFFSETS.items()}
    natural, bindings = v.bind_leaf_details(blob, public, values, address=0x50000)
    assert len(bindings) == len(phases) == 469
    live, total = verify_fields(blob, phases, exe, original, natural, bindings)
    _, placed, _ = base.bind_production(exe, args.build)
    begin = group.LAYOUT['original_address']
    size = group.LAYOUT['original_size']
    cases = []
    for seed, flags in ((0, 0x202), (7, 0xad7), (0xdeadbeef, 0x202)):
        memory, regs = base.seed(original, seed)
        check_private(memory, regs, flags, natural, phases)
        results = []
        for body in (original[begin:begin+size], placed):
            seen = []

            def watch(cpu, address):
                if address in live:
                    reg, value, index = live[address]
                    assert cpu.reg_read(reg) == value
                    assert cpu.reg_read(x86.UC_X86_REG_EDX) == index
                    seen.append(address)

            results.append(base.execute(memory, regs, flags, body, begin, function=True,
                                        full=True, watch=watch))
            assert seen == list(live)
        assert results[0] == results[1] and len(results[0][1]) == 3079
        cases.append(dict(seed=seed, flags=flags, writes=len(results[0][1])))

    def reject(changed, reason):
        try:
            v.bind_leaf_details(changed, phases[0]['symbol'], v.DATA_OFFSETS)
        except ValueError as error:
            assert reason in str(error), str(error)
        else:
            raise AssertionError(reason)

    for offset in (0, phases[-1]['begin'], len(natural)-1):
        reject(mutate_public_byte(blob, public, offset), 'complete context digest')
    changed, edited = rewrite_fixup(blob, lambda f: f.offset == max(bindings),
                                    lambda f: replace(f, relative=True))
    assert edited
    reject(changed, 'complete fixup records')
    report = dict(status='PASS', placed_c_bytes=total, DATA_sites=len(live), cases=cases)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {total} bytes, {len(live)} register stores, {len(cases)} initializer replays')


if __name__ == '__main__':
    main()
