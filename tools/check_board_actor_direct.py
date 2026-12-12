"""Guard direct startup assignments and noncontiguous register preparation."""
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


from check_board_actor_registers import FIELDS as INDEXED_FIELDS

FIELDS = dict(INDEXED_FIELDS, saved_z=(0x772cc, 12, 3, 4))


def verify_fields(blob, phases, exe, original, natural, bindings):
    pointers = read_le_fixups(exe)['pointers']
    bind = base._actor_slice_binder(blob, phases[0]['public'], v.DATA_OFFSETS)
    live = {}
    stores = {p['store']: p for p in phases if 'store' in p}
    prepared = set()
    total = 0
    for row in phases:
        addr, reg = row['address'], getattr(x86, 'UC_X86_REG_' + row['reg'].upper())
        start, end = row['begin'], row['end']
        raw, data = bind(row['symbol'], addr, {})
        assert raw == exe[addr+0x25600:addr+0x25600+end-start]
        v.verify_leaf_relocations(raw, data, pointers, addr)
        assert natural[start:end] == original[addr:addr+len(raw)]
        if 'consumer' in row:
            store = stores[row['consumer']]
            assert not data and addr < store['address'] and end == store['begin']
            assert row['reg'] == store['reg'] and row['value'] == store['value']
            assert store['address'] not in prepared
            prepared.add(store['address'])
            check = addr + len(raw)
        else:
            field, stride, _, width = FIELDS[row['field']]
            assert row['store'] == addr and 0 <= row['slot'] < 501
            assert 0 <= row['value'] < 1 << (8*width)
            offset = field + stride * row['slot']
            assert data == {len(raw)-4: offset} and bindings[end-4] == DS + offset
            check = addr
        live.setdefault(check, []).append((reg, row['value']))
        total += len(raw)
    assert total == 8647 and len(stores) == 1040 and len(prepared) == 604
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
    assert result[:3] == (bytes(model), writes, (0x1000, *regs[1:]))
    assert result[4] == 20
    # The final byte clear produces zero with even parity.
    assert result[3] & 0x8c5 == 0x44 and (result[3] ^ flags) & ~0x8d5 == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    blob = (args.build / 'actdir.obj').read_bytes()
    public = 'board_actor_direct_context_'
    phases = group.DIRECT_LAYOUT['phases']
    values = {key: DS + value for key, value in v.DATA_OFFSETS.items()}
    natural, bindings = v.bind_leaf_details(blob, public, values, address=0x50000)
    assert len(bindings) == 1040 and len(phases) == 1644
    live, total = verify_fields(blob, phases, exe, original, natural, bindings)
    _, placed, _ = base.bind_production(exe, args.build)
    begin = group.LAYOUT['original_address']
    size = group.LAYOUT['original_size']
    cases = []
    for seed, flags in ((0, 0x202), (7, 0xad7), (0xdeadbeef, 0x202)):
        memory, regs = base.seed(original, seed)
        check_private(memory, regs, flags, natural, [p for p in phases if "store" in p])
        results = []
        for body in (original[begin:begin+size], placed):
            seen = []

            def watch(cpu, address):
                if address in live:
                    for reg, value in live[address]:
                        assert cpu.reg_read(reg) == value
                    seen.append(address)

            results.append(base.execute(memory, regs, flags, body, begin, function=True,
                                        full=True, watch=watch))
            assert seen == sorted(live)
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
    report = dict(status='PASS', placed_c_bytes=total, DATA_sites=len(bindings), loads=604, cases=cases)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {total} bytes, 1040 direct stores, 604 loads, {len(cases)} initializer replays')


if __name__ == '__main__':
    main()
