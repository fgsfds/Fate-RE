"""Resolve supported Watcom OMF DATA pointers into file-form offsets."""
import hashlib
import struct

from match_objects import read_object
from omf_fixups import read_externals, read_fixups


def bind_initialized_data(blob, public, size, symbols):
    """Bind 32-bit group-relative external pointers using supplied offsets.

    Symbols map OMF names to file-form offsets in the DATA or CODE object.
    The returned relocation map identifies the resolved offsets by site.
    """
    segments, publics = read_object(blob)
    populated = [(i, s) for i, s in enumerate(segments) if s and s['data']]
    if (len(populated) != 1 or populated[0][1]['cls'] != 'DATA'
            or len(populated[0][1]['data']) != size
            or publics != [(populated[0][0], 0, public)]):
        raise ValueError('Unexpected initialized DATA layout')
    segment, data = populated[0]
    return bind_data_fields(segment, data['data'], read_externals(blob),
                            read_fixups(blob, allow_unfixed_lidata=True), symbols)


def bind_data_fields(segment, data, externals, fixups, symbols, *, constants=None):
    """Resolve OMF fields of one DATA segment, including local string references."""
    payload = bytearray(data)
    size = len(payload)
    targets = {}
    occupied = set()
    for fix in fixups:
        off = fix.offset
        if (fix.segment != segment or fix.width != 4 or fix.location != 9 or fix.relative
                or fix.frame != (1, 2) or fix.displacement or not 0 <= off <= size - 4
                or occupied.intersection(range(off, off + 4))):
            raise ValueError(f'Unsupported DATA pointer at {off:#x}')
        addend = struct.unpack_from('<I', payload, off)[0]
        kind, index = fix.target
        if kind == 2 and 0 < index < len(externals):
            symbol = externals[index]
        elif kind == 0 and constants and index in constants:
            symbol, pool = constants[index]
            if addend >= len(pool) or (addend and pool[addend-1]):
                raise ValueError(f'Invalid string start at {off:#x}')
        else:
            raise ValueError(f'Unsupported DATA pointer at {off:#x}')
        if symbol not in symbols:
            raise ValueError(f'Unknown DATA pointer target {symbol}')
        target = symbols[symbol] + addend
        if not 0 <= target <= 0xffffffff:
            raise ValueError('DATA pointer overflow')
        struct.pack_into('<I', payload, off, target)
        targets[off] = target
        occupied.update(range(off, off + 4))
    return bytes(payload), targets


# Opcode, DATA anchor, size and required leading string for local CONST uses.
LOCAL_STRINGS = {
    'run_key_binding_menu_': (0x68, '_key_blank_name', 719, b'\0'),
    'open_audio_detector_': (0xba, '_detector_filename', 11, b'hmidet.386\0'),
    'load_audio_driver_image_': (0xba, '_driver_filename', 11, b'hmidrv.386\0'),
}


def local_string(symbol, segments, fix, instruction):
    """Check a PUSH or MOV of the first string in a compiler constant pool."""
    kind, index = fix.target
    if (symbol not in LOCAL_STRINGS or kind != 0 or not 0 < index < len(segments)
            or fix.relative or fix.width != 4 or fix.location != 9
            or fix.frame != (1, 2) or fix.displacement):
        raise ValueError(f'Unexpected string reference for {symbol}')
    opcode, anchor, size, string = LOCAL_STRINGS[symbol]
    pool = segments[index]
    if (instruction != bytes((opcode, 0, 0, 0, 0)) or not pool or pool['name'] != 'CONST'
            or pool['cls'] != 'DATA' or len(pool['data']) != size or not pool['data'].startswith(string)):
        raise ValueError(f'Unexpected string pool or load for {symbol}')
    return anchor


def verify_data_span(exe, blob, obj, kind, offset, payload, targets, *, code_sites=frozenset(),
                     loaded=None, pointers=None):
    """Check file bytes, every LE target in the span and the loader's result."""
    if loaded is None:
        from check_start_hook import image
        loaded = image(exe)
    if pointers is None:
        from le_fixups import read_le_fixups
        pointers = read_le_fixups(exe)['pointers']
    address = 0x80000 + offset
    raw = 0x9b600 + offset
    size = len(payload)
    if not code_sites <= targets.keys():
        raise ValueError(f'{kind} missing CODE pointer')
    expected = {address + site: (0x10000 if site in code_sites else 0x80000) + value
                for site, value in targets.items()}
    observed = {k: v for k, v in pointers.items() if address <= k < address + size}
    if observed != expected or exe[raw:raw+size] != payload:
        raise ValueError(f'{kind} bytes or LE targets differ')
    relocated = bytearray(payload)
    for site, value in expected.items():
        struct.pack_into('<I', relocated, site - address, value)
    if loaded[address:address+size] != relocated:
        raise ValueError(f'{kind} loaded bytes differ')
    return dict(kind=kind, object=obj, bytes=size,
                object_sha256=hashlib.sha256(blob).hexdigest(),
                payload_sha256=hashlib.sha256(payload).hexdigest(),
                raw_offset=hex(raw), ds_offset=hex(offset), le_targets=len(targets))
