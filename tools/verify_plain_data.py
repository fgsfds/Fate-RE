"""Verify complete initialized C tables without pointer fields."""

import hashlib

from check_start_hook import image
from compare_exe import TARGET_SHA256
from le_fixups import read_le_fixups
from match_objects import read_object
from omf_fixups import read_fixups

UNITS = {
    name: (kind, raw, ds, size, publics)
    for kind, name, raw, ds, size, publics in (
        ('Build video strings and renderer diagnostics', 'vidmsgs', 0x9cf44, 0x1944, 696,
         (('_video_dos_allocation_error', 0), ('_map_video_allocate_error', 27),
          ('_map_video_linear_error', 57), ('_map_video_base_error', 93), ('_map_video_limit_error', 125),
          ('_vesa_request_signature', 158), ('_vesa_reply_signature', 163), ('_vesa_not_supported_message', 168),
          ('_vesa_mode_not_found_message', 185), ('_engine_signature_failure', 237), ('_tables_filename', 248),
          ('_palette_filename', 259), ('_engine_signature', 271), ('_unsupported_chained_mode_message', 399),
          ('_out_of_memory_message', 437), ('_screen_allocation_message_0', 452),
          ('_screen_allocation_message_1', 493), ('_screen_allocation_message_2', 534),
          ('_screen_allocation_message_6', 575), ('_screen_allocation_message_7', 616),
          ('_tile_load_message', 657), ('_frame_rate_format', 667))),
        ('graphics vendor mode numbers', 'gfxvmod', 0xb2748, 0x17148, 132,
         (('_graphics_vendor_modes', 0),)),
        ('planar graphics operation and color maps', 'gfxmaps', 0xb24c0, 0x16ec0, 8,
         (('_graphics_planar_maps', 0),)),
        ('Hercules CRT timing registers', 'gfxcrt', 0xb2464, 0x16e64, 12,
         (('_graphics_crt_timing', 0),)),
        ('graphics adapter ROM signatures', 'gfxrom', 0x9d4fc, 0x1efc, 27,
         (('_graphics_rom_signatures', 0),)),
        ('keyboard scan code to ASCII tables', 'keyascii', 0x9f304, 0x3d04, 256,
         (('_keyboard_ascii_tables', 0),)),
        ('runtime static stream defaults', 'strmdefs', 0xaf84e, 0x1424e, 527,
         (('_runtime_stream_initial_state', 0),)),
        ('delimiter bit masks', 'delmask', 0x9d624, 0x2024, 8,
         (('_delimiter_bit_masks', 0),)),
        ('runtime near-heap defaults', 'heapvars', 0xaf7b8, 0x141b8, 12,
         (('_near_heap_head', 0), ('_near_heap_rover', 4), ('_largest_prior_free_block', 8))),
        ('runtime DOS errno mapping', 'errvals', 0xb209c, 0x16a9c, 20,
         (('_dos_errno_values', 0),)),
        ('runtime x87 emulator state', 'x87state', 0xb2a10, 0x17410, 128,
         (('_x87_emulator_state', 0),)),
        ('runtime shell and spawn strings', 'shlstr', 0x9d1fc, 0x1bfc, 78,
         (('_runtime_shell_strings', 0),)),
        ('graphics adapter mode masks', 'gfxmask', 0xb4f5c, 0x1995c, 72,
         (('_adapter_mode_masks', 0),)),
        ('graphics adapter classes and memory sizes', 'gfxclass', 0xb231c, 0x16d1c, 88,
         (('_adapter_class_table', 0), ('_monitor_class_table', 36), ('_video_memory_table', 72))),
        ('graphics EGA palette tables', 'gfxpal', 0xb298c, 0x1738c, 68,
         (('_ega_component_bits', 0), ('_legacy_rgb_palette', 4))),
        ('graphics fill pattern defaults', 'gfxflt', 0xb2284, 0x16c84, 19,
         (('_graphics_fill_defaults', 0),)),
        ('graphics coordinate defaults', 'gfxcoord', 0xb22d5, 0x16cd5, 34,
         (('_graphics_coordinate_defaults', 0),)),
    )
}


def verify(name, exe, blob, loaded=None, pointers=None):
    kind, raw, ds, size, publics = UNITS[name]
    if loaded is None:
        if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
            raise ValueError('Unknown FATE.EXE')
        loaded = image(exe)
    if pointers is None:
        pointers = read_le_fixups(exe)['pointers']
    segments, actual_publics = read_object(blob)
    data = [(i, bytes(seg['data'])) for i, seg in enumerate(segments)
            if seg and seg['cls'] == 'DATA' and seg['data']]
    if (len(data) != 1 or len(data[0][1]) != size
            or any(seg and seg['cls'] == 'CODE' and seg['data'] for seg in segments)
            or read_fixups(blob, allow_unfixed_lidata=True)):
        raise ValueError(f'{kind} object layout differs')
    segment, payload = data[0]
    if tuple((public, offset) for seg, offset, public in actual_publics if seg == segment) != publics:
        raise ValueError(f'{kind} public layout differs')
    address = 0x80000 + ds
    if (payload != exe[raw:raw+size] or payload != loaded[address:address+size]
            or any(address <= site < address+size for site in pointers)):
        raise ValueError(f'{kind} DATA differs')
    return [dict(kind=kind, object=name+'.obj', object_sha256=hashlib.sha256(blob).hexdigest(),
                 bytes=size, raw_offset=hex(raw), ds_offset=hex(ds))]
