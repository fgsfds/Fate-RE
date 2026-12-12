"""Full Watcom inputs and instruction boundaries for the destination board loader.

Each alternate uses the same ABI and source. The map selects whole
instructions from those objects. Data references and external calls
come from their symbolic FIXUPP records.
"""
ENTRY, LENGTH = 0x26a2a, 3259
PUBLICS = {
    'destload': ('initialize_destination_', 3258,
                  '06633db20afbad69fe8184e4ba8508441cf776956bf14357a2c0ef56bb12fb52'),
    'destavg': ('destination_door_center_', 3271,
                 'bf8470447d9bd3c95d6c143d3ee43643632682c719be0bd35a3aba8274065ec4'),
    'destaxis': ('destination_pivot_', 3268,
                  '936c45f187c49e01b35f7cda140384e80abf49a14347ab0fcf0928d86a8d94e5'),
    'destcopy': ('destination_players_', 3255,
                  'b00813c0e105571bafc66699896e6a48f981742bb11763bf174c30d48f803695'),
    'desttags': ('destination_tags_', 3271,
                  '537652a904502fe8aac83f191980c1833c7472bb93d44922e3026840e6d7bca6'),
}
RECORDS = {
    'initialize_destination_': '14189549e1fb9ec49d2ccc66d76bfd223a91664d11b0a8f23752a9272606c55f',
    'destination_door_center_': '5039dbbd0c63b706dfb657fc7c4aeb748ae128905c07bb6e816c56dc70f135df',
    'destination_pivot_': '51691b384edb48dda321653973d0fb3037acb110a7bc447fba9b2fa4c65e030f',
    'destination_players_': '32e6760bb1ab08b3087f8c576df278964ae06d9d8806ebb74c0d76c9b3ac5b66',
    'destination_tags_': 'e9daf9d77697d3706998377eb4e50914d89f8d6d75e73e6ecb9b79f1aa630933',
}

# Function offset, compiler offset and object. The next offset ends the run.
BLOCKS = (
    (0, 0, 'destaxis'),
    (12, 12, 'destavg'),
    (204, 204, 'destaxis'),
    (262, 262, 'destavg'),
    (278, 278, 'destaxis'),
    (672, 672, 'destcopy'),
    (1139, 1140, 'destload'),
    (1152, 1152, 'destcopy'),
    (1158, 1159, 'destload'),
    (1251, 1250, 'destavg'),
    (1257, 1258, 'destload'),
    (1261, 1260, 'destavg'),
    (1267, 1268, 'destload'),
    (1271, 1271, 'destcopy'),
    (1282, 1283, 'destload'),
    (1292, 1292, 'destcopy'),
    (1298, 1299, 'destload'),
    (1359, 1360, 'destaxis'),
    (1451, 1452, 'destavg'),
    (1462, 1463, 'destaxis'),
    (1493, 1495, 'destcopy'),
    (1498, 1499, 'destaxis'),
    (1558, 1558, 'destcopy'),
    (1661, 1658, 'destload'),
    (1677, 1678, 'destload'),
    (1681, 1676, 'destaxis'),
    (1685, 1691, 'destavg'),
    (1691, 1693, 'destcopy'),
    (1703, 1698, 'destaxis'),
    (1946, 1943, 'destavg'),
    (2049, 2051, 'destcopy'),
    (2061, 2058, 'destload'),
    (2170, 2177, 'desttags'),
    (2172, 2169, 'destload'),
    (2178, 2185, 'desttags'),
    (2205, 2202, 'destload'),
    (2207, 2214, 'desttags'),
    (2213, 2210, 'destload'),
    (2404, 2399, 'destaxis'),
    (2462, 2459, 'destload'),
    (2502, 2502, 'destcopy'),
    (2521, 2518, 'destload'),
    (2523, 2518, 'destavg'),
    (2529, 2526, 'destload'),
    (2577, 2579, 'destcopy'),
    (2584, 2589, 'desttags'),
    (2615, 2610, 'destload'),
    (2621, 2626, 'desttags'),
    (2641, 2645, 'destaxis'),
    (2784, 2784, 'destcopy'),
    (2891, 2905, 'desttags'),
    (3068, 3067, 'destload'),
    (3097, 3095, 'destcopy'),
    (3180, 3179, 'destload'),
)


def placements():
    for i, (start, offset, unit) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'destination_load_{start:03x}_', unit, start, offset, end - start
