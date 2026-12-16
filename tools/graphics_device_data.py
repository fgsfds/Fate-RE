"""Bind initialized graphics callback tables from Watcom OMF data objects."""
import re
import struct

from match_objects import read_object
from omf_fixups import read_externals, read_fixups

# Callback names encode original loaded CODE addresses. Raw DATA stores
# CODE-relative offsets, which the LE loader relocates.
TABLES = {
    'gfxcgat.obj': ('graphics cga device tables', 0x16d74, 240, '_graphics_cga_devices'),
    'gfxplnr.obj': ('graphics planar device tables', 0x16ec8, 640, '_graphics_planar_devices'),
    'gfxbank.obj': ('graphics banked device tables', 0x171fc, 400, '_graphics_banked_devices'),
    'gfxherc.obj': ('graphics hercules device table', 0x16e70, 80, '_graphics_hercules_device'),
}


def bind_table(name, blob):
    """Return file-form DATA and offset-to-loaded-address relocations."""
    _, _, size, public = TABLES[name]
    segments, publics = read_object(blob)
    nonempty = [(i, s) for i, s in enumerate(segments) if s and s['data']]
    if (len(nonempty) != 1 or nonempty[0][1]['cls'] != 'DATA'
            or len(nonempty[0][1]['data']) != size):
        raise ValueError(f'{name}: unexpected DATA layout')
    segment, data = nonempty[0]
    if publics != [(segment, 0, public)]:
        raise ValueError(f'{name}: unexpected public layout')
    payload = bytearray(data['data'])
    externals = read_externals(blob)
    targets = {}
    for fix in read_fixups(blob):
        off = fix.offset
        if (fix.segment != segment or fix.width != 4 or fix.location != 9 or fix.relative
                or fix.frame != (1, 2) or fix.target[0] != 2 or fix.displacement
                or off % 4 or off + 4 > size or off in targets
                or not 0 < fix.target[1] < len(externals) or payload[off:off+4] != bytes(4)):
            raise ValueError(f'{name}: unsupported callback fixup at {off:#x}')
        symbol = externals[fix.target[1]]
        match = re.fullmatch(r'gfx_cb_([0-9a-f]{5})_', symbol or '')
        target = int(match[1], 16) if match else 0
        if not 0x10000 <= target < 0x10000 + 414639:
            raise ValueError(f'{name}: unknown callback {symbol}')
        targets[off] = target
        struct.pack_into('<I', payload, off, target - 0x10000)
    return bytes(payload), targets
