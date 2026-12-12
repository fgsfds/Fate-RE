"""Full Watcom inputs and instruction boundaries for profile two, mode one.

Each alternate uses the same ABI and source. The map selects whole
instructions from those objects. Data references and external calls
come from their symbolic FIXUPP records.
"""
ENTRY, LENGTH = 0x14b50, 2241
PUBLICS = {
    'act2m1': ('profile_two_mode_one_', 2241,
                '3dfe4e8688eaf5f44a00e223fc3d1064514af278fb484ad9972c2bd7584b6ecc'),
    'act2side': ('profile_two_sidestep_', 2237,
                  'ee3dc898a1ffff82e80aa546ee4ccc9e94ab15693a95c5da7769e157a4508401'),
    'act2clk': ('profile_two_clock_', 2230,
                 '425abe9d490a36274ae648556714174ab4ee3e62adc41102b294fe028cb03c90'),
    'act2walk': ('profile_two_walk_', 2225,
                  'fbe2ac79105ad1c86b13895959d92073f59bdc7b702a8aa4dc9d5a9e635ef6fa'),
    'act2ang': ('profile_two_angle_', 2203,
                 '0b5ca97df62a1e114c031c9b9cb8cab5f16c978f0be2ae4bd9e4020900efe75e'),
}
RECORDS = {
    'profile_two_mode_one_': '426d4d81a9182b32932285b7d273581f8046b4197e42d9ef1b588a0b9bf1c72b',
    'profile_two_sidestep_': '79a5f545842a389b675d971beb6e7e7982b2d6ed2a1a7309a7fcdb1e2488600b',
    'profile_two_clock_': 'b197ec8b89354f742d93513fb512bd6fbfeb8cec0aaca6917a5ccd1d04d94cb7',
    'profile_two_walk_': 'cdfe22f928fdde7f1817a6b75b54da940103e4b088c2bd1d375ac89ba6516d15',
    'profile_two_angle_': '409664675c3a71df95f140ac78f5bb41fabe78b983d042d48dfd8ab15375fbaa',
}

# Function offset, compiler offset and object. The next offset ends the run.
BLOCKS = (
    (0, 0, 'act2m1'),
    (10, 10, 'act2side'),
    (23, 25, 'act2clk'),
    (38, 38, 'act2m1'),
    (44, 46, 'act2clk'),
    (52, 52, 'act2side'),
    (78, 78, 'act2m1'),
    (84, 84, 'act2side'),
    (122, 116, 'act2ang'),
    (141, 141, 'act2m1'),
    (155, 149, 'act2ang'),
    (199, 199, 'act2side'),
    (245, 245, 'act2m1'),
    (250, 246, 'act2clk'),
    (265, 265, 'act2m1'),
    (321, 315, 'act2ang'),
    (347, 351, 'act2side'),
    (366, 368, 'act2m1'),
    (380, 380, 'act2ang'),
    (396, 392, 'act2clk'),
    (433, 433, 'act2m1'),
    (437, 433, 'act2clk'),
    (441, 441, 'act2m1'),
    (445, 439, 'act2walk'),
    (454, 454, 'act2m1'),
    (458, 454, 'act2clk'),
    (462, 462, 'act2m1'),
    (466, 460, 'act2walk'),
    (475, 475, 'act2m1'),
    (479, 475, 'act2clk'),
    (491, 491, 'act2m1'),
    (495, 491, 'act2clk'),
    (690, 684, 'act2walk'),
    (721, 721, 'act2m1'),
    (843, 835, 'act2side'),
    (920, 909, 'act2clk'),
    (1024, 1018, 'act2side'),
    (1026, 1018, 'act2m1'),
    (1031, 1025, 'act2side'),
    (1054, 1043, 'act2clk'),
    (1118, 1112, 'act2side'),
    (1123, 1115, 'act2m1'),
    (1161, 1150, 'act2clk'),
    (1379, 1375, 'act2side'),
    (1498, 1471, 'act2ang'),
    (1513, 1513, 'act2walk'),
    (1525, 1509, 'act2side'),
    (1531, 1515, 'act2clk'),
    (1542, 1542, 'act2walk'),
    (1562, 1535, 'act2side'),
    (1565, 1565, 'act2walk'),
    (1581, 1554, 'act2ang'),
    (1583, 1583, 'act2walk'),
    (1587, 1581, 'act2clk'),
    (1592, 1596, 'act2m1'),
    (1663, 1668, 'act2side'),
    (1664, 1650, 'act2ang'),
    (1668, 1668, 'act2walk'),
    (1693, 1701, 'act2m1'),
    (1747, 1743, 'act2side'),
    (1753, 1761, 'act2m1'),
    (1759, 1755, 'act2side'),
    (1878, 1878, 'act2m1'),
    (1996, 1986, 'act2clk'),
    (2028, 2028, 'act2m1'),
    (2081, 2070, 'act2clk'),
)


def placements():
    for i, (start, offset, unit) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'profile_two_move_{start:03x}_', unit, start, offset, end - start
