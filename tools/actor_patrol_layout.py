"""Watcom 10.5 compiler contexts for seven patrol functions."""
from functools import lru_cache

from placement_gaps import gaps


class Patrol:
    def __init__(self, pair, entry):
        self.pair = pair
        self.ENTRY = entry
        self.main = 'ptrl' + pair
        self.timer = 'ptim' + pair
        units = [self.main]
        if pair[1] == '4':
            units.append(self.timer)
        self.PUBLICS = {unit: PINS[unit][:3] for unit in units}
        self.COUNTS = {unit: PINS[unit][3:] for unit in units}
        self.symbol, self.LENGTH, _ = self.PUBLICS[self.main]
        self.earlier, self.gap_count, self.shape, self.frame = MODES[pair[1]]

    @lru_cache(maxsize=None)
    def placements(self):
        from verify_c_leaf import LEAVES
        base = self.ENTRY + 0x25600
        spans = [(raw - base, n) for name, (raw, n) in LEAVES.items()
                 if base <= raw < base + self.LENGTH and not name.startswith('patrol_run_')]
        if (len(spans), sum(n for _, n in spans)) != self.earlier:
            raise ValueError(f'Unexpected prior placements in {self.symbol}')
        missing = list(gaps(spans, self.LENGTH, self.symbol))
        if len(missing) != self.gap_count:
            raise ValueError(f'Unexpected patrol boundaries for {self.symbol}')
        result = []
        for start, count in missing:
            # All compiler offsets equal the destination offsets. Mode four
            # uses another build for the timer index, comparison and reset.
            parts = [(start, self.main)]
            if self.pair[1] == '4' and start == 0xc7:
                parts = [(start, self.timer), (0xd2, self.main),
                         (0xda, self.timer), (0xe0, self.main)]
            for (lo, unit), (hi, _) in zip(parts, parts[1:] + [(start + count, None)]):
                if hi <= lo:
                    raise ValueError(f'Invalid timer boundary for {self.symbol}')
                result.append((f'patrol_run_{self.pair}_{lo:03x}_', unit, lo, lo, hi - lo))
        for unit, (count, _) in self.COUNTS.items():
            if sum(n for _, key, _, _, n in result if key == unit) != count:
                raise ValueError(f'Incomplete placements for {unit}')
        return tuple(result)


# Earlier C spans and bytes, gap count, direct control graph and frame sizes.
MODES = {
    '3': ((17, 1366), 10, (98, 88), (8, 8)),
    '4': ((21, 1336), 14, (95, 87), (9, 9)),
    '5': ((22, 1291), 15, (95, 87), (9, 9)),
    '6': ((17, 1289), 10, (96, 88), (8, 8)),
}

# Public, complete length and CODE digest, placed bytes and complete DATA count.
PINS = {
    'ptrl13': ('profile_one_mode_three_', 1651,
               'a4eb01976a68e5ea6c68aca6f84477c38d782a6766cd50057a661fa1fedc2d1a', 285, 106),
    'ptrl14': ('profile_one_mode_four_', 1641,
               'f8088e1b902c661699717f933d489ee713518b0547d9c3c0526782b443c203fc', 288, 106),
    'ptim14': ('profile_one_timer_', 1653,
               '17cf0c3da94eb794c3e3520eab6f4b67e0f2f19c92a091016f502242b6d5ff96', 17, 108),
    'ptrl15': ('profile_one_mode_five_', 1573,
               'a344a5a56d98224d68ab20e831195084f35254bc2d6a8164403df7b2147d7d44', 282, 95),
    'ptrl16': ('profile_one_mode_six_', 1544,
               '1497381eff01ff9c664c722f2ea6b314509c89db3a2b79d7c9694fa3ceb3bfd7', 255, 93),
    'ptrl23': ('profile_two_mode_three_', 1651,
               '9a14321ec683260483f160fa28d7f67031d331928f7f64636a0322e4ad598535', 285, 106),
    'ptrl24': ('profile_two_mode_four_', 1641,
               '574c9f898b8c302ee59f68f2099d7098199ea5d8a6506ba7d9370838d0542738', 288, 106),
    'ptim24': ('profile_two_timer_', 1653,
               '51b4a68b2269b44101a0ae04af236fba086e97acc724e3bafefd1ab63e48f125', 17, 108),
    'ptrl25': ('profile_two_mode_five_', 1573,
               'd89369318b1ab28e1944f5a4ba590a2937e916ab006fe9799207c9c2b6159583', 282, 95),
}
RECORDS = {
    'profile_one_mode_three_': 'fde73b67af034c7da921f7af912836b3caca8d57db882d9c0ebc1298a313aebc',
    'profile_one_mode_four_': '5f07dba524354e5edbf9b2d9b0dc2c5cc05e0522894e684c5d92cc840d921826',
    'profile_one_timer_': '1b968b7c7c8dd0eefabd5fef678662042b2b3d2c25a204a7fb8fb43c6c744fa5',
    'profile_one_mode_five_': '83a89a4e37bffc114aadda1b64e1550d5b0c2436926d8d42daec0ac346662d80',
    'profile_one_mode_six_': '0468a89ac48a300bf264d9e7d6bcd766cc1b141604d19301a9912c7bb0a52e88',
    'profile_two_mode_three_': '49ce4788a1124de41a43c26da66f8fb8d1a0a027d209d1a6f514f7882e2e1ef6',
    'profile_two_mode_four_': 'a33aed1a83084872561129ef90a6d2f43354b614edab118b182fdddc68703bb9',
    'profile_two_timer_': '8698a62e24db79463ea2d58a8b4a4eabda4d5c3e6f3bf03813f0ac5eaad8da13',
    'profile_two_mode_five_': '610a8c09ec5aed52083a088d12078b1997a404a07d929a47b6afacc86074cea8',
}
CONTEXTS = (
    Patrol('13', 0x18a37),
    Patrol('14', 0x183ce),
    Patrol('15', 0x17da9),
    Patrol('16', 0x190aa),
    Patrol('23', 0x16aa8),
    Patrol('24', 0x1711b),
    Patrol('25', 0x17784),
)
PATROLS = {context.symbol: context for context in CONTEXTS}
