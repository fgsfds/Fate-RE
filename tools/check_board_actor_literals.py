"""Verify startup literal placement, live EDX indices and ordered field writes."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX

import bind_board_actor as group
import check_board_actor_groups as base
from check_encounter_actor import rewrite_fixup
from check_ripple_stack import mutate_public_byte
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
import verify_c_leaf as v


# Field address, record stride, multiplier for live EDX, store width.
FIELDS = {
    'saved_x': (0x772c4, 12, 3, 4),
    'saved_y': (0x772c8, 12, 3, 4),
    'first': (0x78a40, 4, 1, 2),
    'x': (0x729fc, 16, 16, 4),
    'y': (0x72a00, 16, 16, 4),
    'parameter_one': (0x72a04, 16, 16, 4),
    'parameter_two': (0x72a08, 16, 16, 4),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    blob = (args.build / 'actlit.obj').read_bytes()
    public = 'board_actor_literal_context_'
    phases = group.LITERAL_LAYOUT['phases']
    assert len(phases) == 101
    values = {key: DS + value for key, value in v.DATA_OFFSETS.items()}
    natural, bindings = v.bind_leaf_details(blob, public, values, address=0x50000)
    assert len(bindings) == len(phases)
    expected = []
    live = {}
    inputs = {}
    total = 0
    for row in phases:
        addr, slot = row['address'], row['slot']
        field, stride, index, width = FIELDS[row['field']]
        prefix = 3 if width == 2 else 7 if stride == 12 else 6
        assert 0 <= slot < 501 and addr not in inputs
        assert row['store'] == addr + prefix
        inputs[addr] = (UC_X86_REG_EBX, 0xffffffff, slot) if stride == 12 else (UC_X86_REG_EAX, 0xffff, slot)
        live[row['store']] = slot * index
        site = prefix + (4 if width == 2 else 3 if stride == 12 else 2)
        size = site + 4 + width
        raw, data = v.bind_leaf_details(blob, row['symbol'], v.DATA_OFFSETS, address=addr)
        assert data == {site: field} and len(raw) == size
        assert raw == exe[addr+0x25600:addr+0x25600+size]
        v.verify_leaf_relocations(raw, data, pointers, addr)
        assert bindings[row['begin'] + site] == DS + field
        assert natural[row['begin']:row['end']] == original[addr:addr+size]
        expected.append((DS + field + stride*slot, width, row['value'] % (1 << (8*width))))
        total += size
    assert total == 1661
    _, placed, _ = base.bind_production(exe, args.build)
    begin = group.LAYOUT['original_address']
    size = group.LAYOUT['original_size']
    cases = []
    for seed, flags in ((0, 0x202), (7, 0xad7), (0xdeadbeef, 0x202)):
        memory, regs = base.seed(original, seed)
        model = bytearray(memory[DS:DS+base.DATA_SIZE])
        for where, width, value in expected:
            model[where-DS:where-DS+width] = value.to_bytes(width, 'little')
        result = base.execute(memory, regs, flags, natural, 0x50000, function=True, full=True)
        # The private C context saves EBX and EDX. EAX holds the final slot.
        # Its last SHL by four defines CF, ZF, SF and PF. AF and OF are undefined.
        assert phases[-1]['slot'] == 189 and phases[-1]['field'] == 'y'
        assert result[:3] == (bytes(model), expected, (189, *regs[1:]))
        assert result[4] == 8
        assert result[3] & 0xc5 == 0  # 189 << 4 is positive, with odd low-byte parity.
        assert (result[3] ^ flags) & ~0x8d5 == 0
        results = []
        for body in (original[begin:begin+size], placed):
            seen, entries = [], []

            def watch(cpu, address):
                if address in inputs:
                    register, mask, slot = inputs[address]
                    assert cpu.reg_read(register) & mask == slot
                    entries.append(address)
                if address in live:
                    assert cpu.reg_read(UC_X86_REG_EDX) == live[address]
                    seen.append(address)

            results.append(base.execute(memory, regs, flags, body, begin, function=True,
                                        full=True, watch=watch))
            assert entries == list(inputs) and seen == list(live)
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
    print(f'PASS: {total} literal bytes, {len(live)} live indices, {len(cases)} initializer replays')


if __name__ == '__main__':
    main()
