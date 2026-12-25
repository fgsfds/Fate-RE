"""Watcom 10.5 instruction ranges and the twelve generated sector panning cases."""
BASE, SIZE = 0x11e5e, 48
ENTRY, LENGTH = BASE + SIZE, 262
OWNER = 'sectpan'
PUBLICS = {
    'sectpan': ('update_sector_panning_', 262,
              '563f1609db836887b4e10f6f4a73859a1d35dc3b000f68b2e6bb34cdd317ddfc'),
    'panset': ('pan_clock_setup_', 271,
              '8d63bb843c1bdee65201007e0fafff9d4929a387d23347b83584060a346d15a3'),
    'panguard': ('pan_bounds_', 274,
              'e6e892a6b211bac108891d8cab96962623e9221a81b890de699d38939969da24'),
    'panidx': ('pan_index_', 256,
              'a168abfe8d38852da91c82db1223310fee424f3df20a94efbde07138ef94d6ce'),
}
PREFIXES = {
    'update_sector_panning_': '04e81c2794a71ed55fe61b2c53fef18382d5922abbc81f31dc75041c4553cc1b',
    'pan_clock_setup_': '5a31ee9b464ce4f86ec249c3e4d727e7eb2c0105609c386fa63c91594ab791cc',
    'pan_bounds_': '3f0aaa50fc4fa530ea9df0c808044734e686d3c6c163e1e8c184692a939621eb',
    'pan_index_': '7277a5a6829c6763de1cfa9efd2778dfcd38bd7ca503ba596c48672813b2cfbd',
}
RECORDS = {
    'update_sector_panning_': 'cb09d069f7239f0f5fcb6a56b0893e9581c72cf6d508b2c0680c4ac734f8842b',
    'pan_clock_setup_': 'e13f3ad90a29aeb4e7693214ccaef03174d720f08a400d08433f21aef347a953',
    'pan_bounds_': 'e47e741d43240709228f06ff8ef0b987ceada76c02233a1cb83f2d4887c10a75',
    'pan_index_': 'fd9216ae0fca74289c0185d00fdfb38de4647c76ca3d56b0065f262ead729f26',
}


def bind(blob):
    from switch_context import bind_prefix
    return bind_prefix(blob, PUBLICS[OWNER][0], BASE, SIZE)


def placements():
    # The owner emits all twelve case offsets, the entry and the loop back.
    # The explicit unsigned check reaches the same loop increment from +52.
    # Watcom schedules the independent ESI clear after the clock load in
    # panset. Both precede MOV SI,DX. Keep the demo's instruction order.
    # The panidx dispatch references the table at its native CODE address.
    return (
        ('panning_entry_', OWNER, 0, 0, 18),
        ('panning_sector_tag_', 'panset', 18, 18, 34),
        ('panning_range_check_', 'panguard', 52, 64, 10),
        ('panning_clear_index_', 'panset', 62, 68, 2),
        ('panning_read_clock_', 'panset', 64, 62, 6),
        ('panning_clock_values_', 'panset', 70, 70, 26),
        ('panning_switch_', 'panidx', 96, 96, 8),
        ('panning_cases_', OWNER, 104, 104, 158),
    )
