"""Actor line-of-sight calls, active timers and scanning angles."""
# Path order matches the compiler units. Bounds exclude private frames and
# instructions using EDI where the original keeps scratch values in EBP.
PUBLICS = ('active_stack_', 'active_stack_alt_', 'active_late_', 'active_early_',
           'scan_stack_', 'scan_register_', 'scan_alternate_')
EXTENTS = (116, 116, 107, 107, 128, 114, 146)
PREFIX = (7, 7, 0, 0, 7, 0, 0)
LENGTH = (98, 98, 99, 99, 107, 113, 145)
GAPS = {
    2: ((53, 59), (61, 63)),
    3: ((21, 28), (53, 59), (61, 63)),
    5: ((28, 35),),
    6: ((28, 35),),
}
# Original cansee calls in the active and scanning halves of each profile.
CALLS = (
    (0x16b4a, 0x16cac, 0, 4), (0x171be, 0x17326, 2, 5),
    (0x17809, 0x17971, 3, 6), (0x17e2e, 0x17f96, 3, 6),
    (0x18471, 0x185d9, 2, 5), (0x18ad9, 0x18c3b, 0, 4),
    (0x1912e, 0x19290, 1, 4),
)
FIELDS = (
    (10, 25, 32, 39, 47, 53, 59, 65, 70, 82, 92, 101, 108),
    (10, 25, 32, 39, 47, 53, 59, 65, 70, 82, 92, 101, 108),
    (3, 9, 16, 29, 37, 43, 49, 55, 64, 76, 86, 95, 102),
    (9, 16, 23, 29, 37, 43, 49, 55, 64, 76, 86, 95, 102),
    (18, 24, 31, 38, 46, 52, 58, 64, 69, 75, 83, 89, 94, 103, 110),
    (3, 10, 17, 30, 38, 44, 50, 56, 61, 69, 74, 82, 89, 96, 103),
    (3, 10, 17, 30, 38, 44, 50, 56, 61, 69, 74, 82, 89, 96, 103, 118),
)


def fixups(path):
    names = ['_player_sector', '_player_z', '_player_y', '_player_x',
             '_sprite_sector', '_sprite_z_base', '_sprite_y', '_sprite_x', 'cansee_']
    if path < 4:
        names.extend(('_actor_visibility_timer', '_advance_clock',
                      '_actor_visibility_timer', '_actor_visibility_timer'))
    else:
        names.extend(('_player_y', '_sprite_y') if path == 4 else ('_sprite_y', '_player_y'))
        names.extend(('_sprite_x', '_player_x', 'getangle_', '_sprite_angle'))
        if path == 6:
            names.append('absolute_int_')
    return {site: (name, not name.startswith('_')) for site, name in zip(FIELDS[path], names, strict=True)}


def paths():
    for active, scan, first, second in CALLS:
        for call, path in ((active, first), (scan, second)):
            yield call - FIELDS[path][8] + 1 + PREFIX[path], path


def placements():
    for address, path in paths():
        cursor = 0
        for start, end in (*GAPS.get(path, ()), (LENGTH[path], LENGTH[path])):
            at = address + cursor
            yield f'actor_sight_{at:x}_', at, start - cursor, path, PREFIX[path] + cursor
            cursor = end
