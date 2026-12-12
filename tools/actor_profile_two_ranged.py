"""Profile-two movement and projectile selection from full Watcom functions.

Each build has the original public ABI. The sample and height variants
supply alternate local/register allocation. Offsets select whole, unchanged
instructions. All data and call bindings come from Watcom's OMF FIXUPP.
"""
ENTRY, LENGTH = 0x15e07, 1515
PUBLICS = {
    'act2m2': ('profile_two_mode_two_', 1515,
               'e119f89236748b1e7342791086280bc1cf121aa5f1820df4b0ed3f26979d848e'),
    'act2aim': ('profile_two_sample_', 1516,
                'e4e44ff2df497b4d6b0b77884d57de703e3b63ddc08cf9e79fa4774743b0705d'),
    'act2z': ('profile_two_height_', 1514,
              '0aec5ad5caff57a742da3757adc59adc8ff5b10040e2c6021a77a4f913d8a441'),
}
RECORDS = {
    'profile_two_mode_two_': '92da27b85c16b4159fe0598967c30a2c43815e5d43d525d3908f46049e4a7ea1',
    'profile_two_sample_': '849fea0e712f8ba394bd8981d84700bdd0318162094274f4554b92eab41ebf06',
    'profile_two_height_': 'ed56715bf8dc390fceda5688b67402d701ca8b2596f442cdaf114c2198e20088',
}

# Original offset, compiler offset and unit. A block ends at the next start.
BLOCKS = (
    (0, 0, 'act2m2', 'entry'),
    (14, 14, 'act2aim', 'arguments'),
    (31, 31, 'act2m2', 'reaction'),
    (158, 158, 'act2aim', 'target'),
    (219, 219, 'act2m2', 'attack'),
    (312, 312, 'act2aim', 'shot'),
    (346, 346, 'act2m2', 'finish_attack'),
    (443, 443, 'act2aim', 'visibility'),
    (520, 520, 'act2m2', 'attack_start'),
    (652, 652, 'act2z', 'active'),
    (726, 726, 'act2m2', 'sprite'),
    (741, 741, 'act2z', 'height'),
    (842, 842, 'act2m2', 'retarget'),
    (880, 882, 'act2aim', 'sample'),
    (930, 930, 'act2m2', 'check_x'),
    (935, 937, 'act2aim', 'skip_zero'),
    (941, 941, 'act2m2', 'lookup'),
    (991, 993, 'act2aim', 'distance'),
    (1108, 1108, 'act2m2', 'destination'),
    (1149, 1151, 'act2aim', 'retry'),
    (1167, 1167, 'act2m2', 'movement'),
    (1203, 1205, 'act2aim', 'move'),
    (1241, 1241, 'act2m2', 'finish'),
)


def placements():
    for i, (start, offset, unit, label) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'profile_two_ranged_{label}_', unit, start, offset, end - start
