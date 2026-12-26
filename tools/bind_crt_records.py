"""Resolve the runtime initializer records from their OMF pointer fixups."""
import struct

from match_objects import read_object
from omf_fixups import read_externals, read_fixups

TARGETS = (0x63415, 0x60322, 0x6463b, 0x6adc6, 0x67010, 0x6e6b9, 0x60327, 0x6ae3e)

SYMBOLS = (
    'crt_target_63415_', '__init_387_emulator', 'crt_target_6463b_', 'crt_target_6adc6_',
    'crt_target_67010_', 'crt_target_6e6b9_', '__fini_387_emulator', 'crt_target_6ae3e_',
)


def bind_crt_records(blob):
    segments, publics = read_object(blob)
    data = [(i, bytes(s['data'])) for i, s in enumerate(segments) if s and s['data']]
    if (len(data) != 1 or segments[data[0][0]]['cls'] != 'DATA'
            or publics != [(data[0][0], 0, '_crt_initialization_records')]):
        raise ValueError('CRT record object layout differs')
    segment, payload = data[0]
    tables = bytearray(payload)
    externals = read_externals(blob)
    fixups = read_fixups(blob)
    if len(tables) != 48 or len(fixups) != len(TARGETS):
        raise ValueError('CRT record extent differs')
    for i, (fix, target) in enumerate(zip(fixups, TARGETS, strict=True)):
        offset = 6 * i + 2
        if (fix.segment != segment or fix.offset != offset or fix.width != 4
                or fix.location != 9 or fix.relative or fix.frame != (1, 2)
                or fix.target[0] != 2 or not 0 < fix.target[1] < len(externals)
                or externals[fix.target[1]] != SYMBOLS[i]
                or fix.displacement or tables[offset:offset+4] != bytes(4)):
            raise ValueError('CRT record pointer differs')
        struct.pack_into('<I', tables, offset, target - 0x10000)
    return bytes(tables)
