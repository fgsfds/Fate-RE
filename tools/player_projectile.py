"""Complete Watcom objects and exact runs for the player sprite routine.

All operands stay in their original compiler instructions. The linker
uses symbolic FIXUPP records to bind the data and external calls.
"""
ENTRY, LENGTH = 0x124a1, 1347
PUBLICS = {
    'playproj': ('fire_player_projectile_', 1347,
                 '00af6c68adc069b173f9987706447e42af6c33466050e9104f03a7c2f15eeca4'),
    'ppstore': ('player_shot_store_', 1346,
                '0234b1c1d23d92acf6e2089d410c434403ed88a4a89c89ecdd86b6ba0caaba66'),
    'pporig': ('player_shot_origin_', 1348,
               'cc3a356070dde522899f0b416e6e74a1dce6075034738dc35ea3ebeb324696fc'),
    'pptrace': ('player_shot_trace_', 1351,
                '7c33e0d47487d896c31acaafe86ead35af42a8886396abe72e8aefccfc6ac25f'),
    'ppsector': ('player_shot_sector_', 1343,
                 '500c3b2bef111efaacc9882434f7a756eb9d803014a72abf3435217ad2960894'),
    'ppaim': ('player_shot_aim_', 1360,
              'd9cdccbf786e84b98dd38f3db5a7c4d7700013e3f8ac33fc42fd4d7085a6c492'),
}
RECORDS = {
    'fire_player_projectile_': '62763d502f480e5dbe601aff40111e28ef2ec29e3dea0aa346d53fc4a8a23bad',
    'player_shot_store_': 'f2466f8377186039ec71b1c32b1a3ac1ec9c17d094126fbfd3bbec7890f0dc77',
    'player_shot_origin_': 'c3c6d7b163a93310e9a549dab98faeffc43af61f4243f7d90a397f6d2c86e03b',
    'player_shot_trace_': 'ea390babf2ee046cd485c06c6a4d84b25824fb1ac4d1732b853e25b85fb19287',
    'player_shot_sector_': '247a3b9207a49114fdf709fc706f7f9098517bede64aa36fc3e1720840bd7161',
    'player_shot_aim_': 'dcea3beb2254ca9ba236c61a1699324b065d624dc7477573d12b9704c0e26e3d',
}

# Function offset, compiler offset and object. The next offset ends the run.
BLOCKS = (
    (0, 0, 'playproj'),
    (40, 40, 'ppaim'),
    (130, 130, 'pptrace'),
    (156, 156, 'ppaim'),
    (200, 200, 'playproj'),
    (204, 199, 'ppstore'),
    (210, 210, 'playproj'),
    (214, 209, 'pporig'),
    (234, 234, 'ppsector'),
    (267, 262, 'ppstore'),
    (277, 277, 'pptrace'),
    (282, 282, 'ppaim'),
    (305, 305, 'pptrace'),
    (327, 331, 'ppstore'),
    (330, 332, 'pptrace'),
    (336, 463, 'ppaim'),
    (350, 350, 'ppsector'),
    (399, 394, 'ppstore'),
    (403, 403, 'ppstore'),
    (407, 411, 'pptrace'),
    (420, 433, 'pporig'),
    (425, 432, 'playproj'),
    (432, 436, 'pptrace'),
    (441, 449, 'playproj'),
    (445, 433, 'ppstore'),
    (453, 452, 'pporig'),
    (463, 466, 'ppstore'),
    (472, 472, 'ppsector'),
    (491, 491, 'playproj'),
    (550, 550, 'ppsector'),
    (644, 648, 'pptrace'),
    (668, 673, 'ppaim'),
    (692, 696, 'pptrace'),
    (712, 715, 'pporig'),
    (740, 740, 'playproj'),
    (761, 759, 'ppsector'),
    (855, 859, 'pptrace'),
    (879, 884, 'ppaim'),
    (903, 907, 'pptrace'),
    (923, 926, 'pporig'),
    (951, 947, 'ppsector'),
    (1066, 1070, 'pptrace'),
    (1090, 1095, 'ppaim'),
    (1114, 1118, 'pptrace'),
    (1134, 1133, 'ppstore'),
    (1139, 1141, 'ppaim'),
    (1141, 1146, 'ppaim'),
    (1154, 1154, 'playproj'),
    (1164, 1161, 'ppstore'),
    (1172, 1176, 'pptrace'),
    (1182, 1209, 'ppaim'),
    (1187, 1191, 'pptrace'),
    (1207, 1220, 'ppaim'),
    (1220, 1224, 'pptrace'),
    (1244, 1245, 'pporig'),
    (1325, 1329, 'pptrace'),
)


def placements():
    for i, (start, offset, unit) in enumerate(BLOCKS):
        end = BLOCKS[i + 1][0] if i + 1 < len(BLOCKS) else LENGTH
        yield f'player_shot_{start:03x}_', unit, start, offset, end - start
