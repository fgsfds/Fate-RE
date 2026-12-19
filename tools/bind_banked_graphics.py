"""Bind the Watcom-generated banked graphics switch table and exact code spans."""
from dataclasses import asdict
from hashlib import sha256
from json import dumps

from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, parsed_leaf_object

BASE = 0x70b06
PUBLIC = 'set_banked_graphics_mode_'
RAW_SHA256 = 'ee7b0b50a119918193e49cfebb57890b76d2310ed86a51aab4190c3b6d2ce5f8'
FIXUP_SHA256 = 'ded4bd9c0e2c6f444e8110991690feb794e0aebe07ed7f5f76946ca586636986'
DATA = dict(DATA_OFFSETS, _vendor_mode_numbers=0x16f48,
            _bank_selector_table=0x171c8, _current_graphics_bank=0x289249)
CALLS = dict(FUNCTION_ADDRESSES, set_extended_graphics_mode_=0x70774)
FUNCTIONS = CALLS
SECTIONS = {
    'banked_mode_probe_': (24, 35, 0x70b1e),
    'banked_mode_probe_test_': (24 + 0xb, 24 + 0x10, 0x70b2b),
    'banked_mode_translate_': (24 + 0x18, 24 + 0x36, 0x70b36),
    'banked_mode_extended_': (24 + 0x38, 24 + 0x45, 0x70b5a),
    'banked_mode_dispatch_setup_': (24 + 0x46, 24 + 0x7f, 0x70b67),
    'banked_mode_dispatch_': (24 + 0x7f, 518, 0x70ba0),
}
CASE_OFFSETS = (0x82, 0xc6, 0x10a, 0x14e, 0x173, 0x198)
PRIVATE_CASE_OFFSETS = (0x7f, 0xc3, 0x107, 0x14b, 0x170, 0x195)


def bind_context(blob):
    segments, publics, names, flats, fixups = parsed_leaf_object(bytes(blob))
    matches = [off for seg, off, name in publics if seg == 1 and name == PUBLIC]
    if matches != [3031] or len(segments[1]['data']) != 3525:
        raise ValueError('Banked graphics compiler layout differs')
    start = matches[0] - 24
    code = bytearray(segments[1]['data'][start:])
    if len(code) != 518 or sha256(code).hexdigest() != RAW_SHA256:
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
        placed = next((address + pos - first for first, last, address in SECTIONS.values()
                       if first <= pos < last), BASE + pos)
        if f.location != 9 or f.width != 4 or f.displacement:
            raise ValueError('Unsupported banked graphics fixup')
        addend = int.from_bytes(code[pos:pos + 4], 'little')
        if f.target == (0, 1) and not f.relative and f.frame == (5, None):
            local = addend - start
            if pos < 24:
                if pos % 4 or local != 24 + PRIVATE_CASE_OFFSETS[pos // 4]:
                    raise ValueError('Banked graphics case target differs')
                value = BASE - 0x10000 + CASE_OFFSETS[pos // 4] + 24
            elif pos == 147 and local == 0:
                value = BASE - 0x10000
            else:
                raise ValueError('Unexpected banked graphics CODE reference')
            pointers[pos] = value
        elif f.target[0] == 2:
            name = names[f.target[1]]
            if f.relative:
                value = CALLS[name] - (placed + 4)
                calls[pos] = CALLS[name]
            else:
                value = DATA[name]
                data[pos] = value
        else:
            raise ValueError('Unexpected banked graphics fixup target')
        code[pos:pos + 4] = (value & 0xffffffff).to_bytes(4, 'little')
    if set(pointers) != {0, 4, 8, 12, 16, 20, 147}:
        raise ValueError('Banked graphics switch references differ')
    return bytes(code), data, pointers, calls


def verified_context_tables(blob, routine_rows, table_rows):
    """Pin the small-model table independently of other text-mode placements."""
    from verify_c_leaf import LEAF_CODE_SLICES

    code, data, pointers, _ = bind_context(blob)
    slots = set(data) | set(pointers)

    def check(row, start, end, address):
        if (int(row['raw_offset'], 16) != address + 0x25600
                or row['bytes'] != end - start
                or row['sha256'] != sha256(code[start:end]).hexdigest()
                or row['le_pointers'] != sum(start <= site < end for site in slots)):
            raise ValueError('Banked graphics linked inventory differs')

    selected = [row for row in routine_rows if row['symbol'] in SECTIONS]
    if (len(table_rows) != 1 or len(selected) != len(SECTIONS)
            or {row['symbol'] for row in selected} != SECTIONS.keys()):
        raise ValueError('Incomplete banked graphics switch inventory')
    check(table_rows[0], 0, 24, BASE)
    for row in selected:
        name = row['symbol']
        start, end, address = SECTIONS[name]
        if LEAF_CODE_SLICES[name] != (PUBLIC, start - 24, end - 24, len(code) - 24):
            raise ValueError('Banked graphics slice excludes the table incorrectly')
        check(row, start, end, address)
    # bind_context pins the table directly before the public at offset 3031.
    return ((1, 3031 - 24, 24),)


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
