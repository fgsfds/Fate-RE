"""Full Watcom inputs and instruction boundaries for the destination board loader.

Each alternate uses the same ABI and source. The map selects whole
instructions from those objects. Data references and external calls
come from their symbolic FIXUPP records.
"""
ENTRY, LENGTH = 0x26a2a, 3259
PUBLICS = {
    'destload': ('initialize_destination_', 3258,
                  'ff3211940adfc0a5cde917aba85bf2fd1672dba94549b7f31408ab28c09f242b'),
    'destavg': ('destination_door_center_', 3271,
                 '2b6589262cf76f6747af4a322353ddab821c1d0cb1705c2abbb176bc20e708db'),
    'destaxis': ('destination_pivot_', 3268,
                  '074895967c72e5fafa5f115614d2b7861da535a639cfec73525b4f2617ce6852'),
    'destcopy': ('destination_players_', 3255,
                  'f222286ef19d6aa9767b7aef08a083dedd3b2b689c5ad7c3d0a36674adbce5b2'),
    'desttags': ('destination_tags_', 3271,
                  '29cbf4b110a19bc0e685efd4765d3eed45f48e7ba800e341cb9e6944dd672d82'),
}
RECORDS = {
    'initialize_destination_': '1a3250a702cb9e92e92653d2190439551af39a61d4da224ebd7942d9fc2c0b06',
    'destination_door_center_': '8c9fc0c06c34198ced586e479a1dc3736753cc433832b8b4de425fdcecad92f8',
    'destination_pivot_': '2ccb1df7cb6a2ae3917578188d98ccb2d6a7aa6ebdabfae631fcd7c90aa50526',
    'destination_players_': '2ce9ea030c8e169dd26de00616e79efa4f56492edc677e131a76bf46905e75ef',
    'destination_tags_': '7a15882c09a96531418dddf217c2bace07a06a6563fb9dcc8e3ea7cf0246a96c',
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
