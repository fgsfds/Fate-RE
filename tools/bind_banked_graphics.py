"""Bind the Watcom-generated banked graphics switch table and exact code spans."""
from dataclasses import asdict
from hashlib import sha256
from json import dumps

from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, parsed_leaf_object

BASE = 0x70b06
PUBLIC = 'set_banked_graphics_mode_'
RAW_SHA256 = '2a95783c68844636b964dbffeef7a1035b78713a0a53e257fe92e7a03195e670'
FIXUP_SHA256 = '12080ac3a1d3ec9f15d47e95c39194382694dcacbcb3db5ea6c2c4997bf1d4b7'
DATA = dict(DATA_OFFSETS, _vendor_mode_numbers=0x16f48,
            _bank_selector_table=0x171c8, _current_graphics_bank=0x289249)
CALLS = dict(FUNCTION_ADDRESSES, set_extended_graphics_mode_=0x70774)
FUNCTIONS = CALLS
SECTIONS = {
    'banked_mode_probe_': (24, 37, 0x70b1e),
    'banked_mode_dispatch_': (24 + 0x88, 527, 0x70ba0),
}
CASE_OFFSETS = (0x82, 0xc6, 0x10a, 0x14e, 0x173, 0x198)


def bind_context(blob):
    segments, publics, names, flats, fixups = parsed_leaf_object(bytes(blob))
    matches = [off for seg, off, name in publics if seg == 1 and name == PUBLIC]
    if matches != [3031] or len(segments[1]['data']) != 3534:
        raise ValueError('Banked graphics compiler layout differs')
    start = matches[0] - 24
    code = bytearray(segments[1]['data'][start:])
    if len(code) != 527 or sha256(code).hexdigest() != RAW_SHA256:
        raise ValueError('Banked graphics compiler bytes differ')
    selected = [f for f in fixups if f.segment == 1 and start <= f.offset < start + len(code)]
    forms = [dict(asdict(f), target_name=names[f.target[1]] if f.target[0] == 2 else None)
             for f in selected]
    digest = sha256(dumps(forms, sort_keys=True, separators=(',', ':')).encode('ascii')).hexdigest()
    if len(selected) != 39 or digest != FIXUP_SHA256:
        raise ValueError('Banked graphics compiler fixups differ')
    data, pointers, calls = {}, {}, {}
    for f in selected:
        pos = f.offset - start
        if f.location != 9 or f.width != 4 or f.displacement:
            raise ValueError('Unsupported banked graphics fixup')
        addend = int.from_bytes(code[pos:pos + 4], 'little')
        if f.target == (0, 1) and not f.relative and f.frame == (5, None):
            local = addend - start
            if pos < 24:
                if pos % 4 or local != 24 + CASE_OFFSETS[pos // 4] + 6:
                    raise ValueError('Banked graphics case target differs')
                value = BASE - 0x10000 + CASE_OFFSETS[pos // 4] + 24
            elif pos == 156 and local == 0:
                value = BASE - 0x10000
            else:
                raise ValueError('Unexpected banked graphics CODE reference')
            pointers[pos] = value
        elif f.target[0] == 2:
            name = names[f.target[1]]
            if f.relative:
                # The selected suffix begins six bytes earlier in the original.
                placed = BASE + pos - (6 if pos >= 24 + 0x88 else 0)
                value = CALLS[name] - (placed + 4)
                calls[pos] = CALLS[name]
            else:
                value = DATA[name]
                data[pos] = value
        else:
            raise ValueError('Unexpected banked graphics fixup target')
        code[pos:pos + 4] = (value & 0xffffffff).to_bytes(4, 'little')
    if set(pointers) != {0, 4, 8, 12, 16, 20, 156}:
        raise ValueError('Banked graphics switch references differ')
    return bytes(code), data, pointers, calls


def bind_section(blob, symbol, address=None, code_bindings=None):
    if symbol not in SECTIONS or not isinstance(code_bindings, dict) or code_bindings:
        raise ValueError('Invalid banked graphics section request')
    start, end, expected = SECTIONS[symbol]
    if address != expected:
        raise ValueError('Banked graphics section placement differs')
    code, data, pointers, _ = bind_context(blob)
    code_bindings.update({pos - start: value for pos, value in pointers.items() if start <= pos < end})
    refs = {pos - start: value for pos, value in data.items() if start <= pos < end}
    return code[start:end], refs | code_bindings
