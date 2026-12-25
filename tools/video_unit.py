"""Verified compiler-local returns for the grouped Build engine procedures."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256

UNIT = 'videoun'
SIZE = 12664
CODE = 'a6f5eae4c1dbf272650aecd8807489dfdf67639bfccfc40f4c87650295d800dd'
RECORDS = 'b30bf5179fc1a9e8524cab4838f54af665b6ac9cbb26ab58080481eca95a0e86'
PUBLICS = (
    'ceilspritescan_', 'ceilspritehline_', 'transmaskvline_', 'transmaskvline2_',
    'initialize_vesa_mode_', 'set_vesa_dac_width_', 'select_vesa_draw_page_',
    'present_regions_', 'wallfront_', 'transmaskwallscan_', 'loadtile_',
    'allocatepermanenttile_', 'load_art_files_', 'readpixel16_', 'screencapture_',
    'drawmaskwall_', 'fillpolygon_', 'rebuild_view_angle_table_',
)
# Five more procedures use the final six bytes of wallscan, which
# remains adjacent to maskwallscan in both the unit and the image.
COLUMN_UNIT = 'walltext'
COLUMN_SIZE = 8669
COLUMN_PUBLICS = ('wallscan_', 'maskwallscan_', 'draw_screen_text_', 'makepalookup_',
                  'load_build_map_', 'save_build_map_', 'draw_ega_text_')
COLUMN_CODE = 'aeda6d43cf17f6dcc56a19bbd3c507b35beaf1908f1d45ac0aac2529644fe869'
COLUMN_RECORDS = '9de80bc0ad1b8862767511f75ecdafe18135c7c68318b660eeb26e6afa6f0eee'

MOVE_UNIT = 'movegeo'
MOVE_SIZE = 10309
MOVE_PUBLICS = ('copytilepiece_', 'cansee_', 'clipmove_', 'getcliplines_', 'pushmove_',
                'getzrange_', 'preparemirror_')
MOVE_CODE = '16f08db72c6e38f5a1ad833ebae4d9ff98f9b04da8191594aa3f564febf8629f'
MOVE_RECORDS = '2803dffa9ce1847d7f570ebce5a16e8969066fec1bd78e809ba3c2e41195dd16'

# Compare all split procedures independently, including the private VBE
# restore and the two separate parts of the old wall order function.
SPLIT = {name: 'split_' + name for name in PUBLICS + ('wallfront_geometry_',)}
COLUMN_SPLIT = {name: 'split_' + name for name in COLUMN_PUBLICS[2:]}
MOVE_SPLIT = {name: 'split_' + name for name in MOVE_PUBLICS}
CONTROLS = SPLIT | COLUMN_SPLIT | MOVE_SPLIT

# Each key is a procedure and the exact suffix shared with other procedures.
RESTORES = {
    UNIT: {
        ('ceilspritescan_', bytes.fromhex('5d5f5e595bc3')): 5,
        ('transmaskvline_', bytes.fromhex('5d5f5e5a595bc3')): 9,
        ('transmaskvline_', bytes.fromhex('5f5e5a595bc3')): 3,
    },
    COLUMN_UNIT: {('wallscan_', bytes.fromhex('5d5f5ec20800')): 5},
    MOVE_UNIT: {
        ('copytilepiece_', bytes.fromhex('5d5f5ec21000')): 2,
        ('clipmove_', bytes.fromhex('5d5f5ec21800')): 3,
    },
}



def layout(leaves, publics=PUBLICS, size=SIZE):
    offset, result = 0, []
    for name in publics:
        result.append((1, offset, name))
        offset += leaves[name][1]
    if offset != size:
        raise ValueError('Engine public lengths differ')
    return tuple(result)


def decode_returns(code, publics, unit):
    """Find cross-public edges in the emitted code. Never infer a new destination."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_IMM
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    restores = RESTORES[unit]
    ends = [p[1] for p in publics[1:]] + [len(code)]
    targets = {}
    for (_, start, name), end in zip(publics, ends):
        for owner, tail in restores:
            if name == owner and code[start:end].endswith(tail):
                targets[end-len(tail)] = (name, end-start-len(tail), tail)

    found, jumps = Counter(), {}
    for (_, start, name), end in zip(publics, ends):
        pos = start
        boundaries = set()
        for ins in decoder.disasm(code[start:end], start):
            boundaries.add(pos)
            pos += ins.size
            if not ins.mnemonic.startswith('j') or ins.operands[0].type != X86_OP_IMM:
                continue
            target = ins.operands[0].imm
            if start <= target < end:
                continue
            if unit == COLUMN_UNIT and name == 'maskwallscan_' and 0 <= target < start:
                # The pair is placed as a block. Its local short and near
                # jumps are checked unchanged against the two-scan control.
                continue
            if target not in targets:
                raise ValueError('Unexpected engine return destination in ' + name)
            peer, offset, tail = targets[target]
            spec = (peer, offset)
            if ins.size == 6 and ins.bytes[0] == 0x0f and 0x80 <= ins.bytes[1] <= 0x8f:
                spec += (ins.bytes[1],)
            elif ins.size != 5 or ins.bytes[0] != 0xe9:
                raise ValueError('Unexpected engine return encoding')
            jumps.setdefault(name, {})[ins.address-start] = spec
            found[peer, tail] += 1
        if pos != end or any(start <= t < end and t not in boundaries for t in targets):
            raise ValueError('Incomplete engine instruction stream in ' + name)
    if found != restores:
        raise ValueError('Engine return counts differ')
    return jumps


@lru_cache(maxsize=4)
def checked_returns(code, publics, records, expected):
    if (len(code) != SIZE or sha256(code).hexdigest() != CODE or
            publics != expected or records != RECORDS):
        raise ValueError('Video CODE, public layout or symbolic OMF records differ')
    return decode_returns(code, publics, UNIT)


@lru_cache(maxsize=4)
def column_returns(code, publics, records, leaves_layout):
    if (len(code) != COLUMN_SIZE or sha256(code).hexdigest() != COLUMN_CODE or
            publics != leaves_layout or records != COLUMN_RECORDS):
        raise ValueError('Column CODE, public layout or symbolic OMF records differ')
    return decode_returns(code, publics, COLUMN_UNIT)


@lru_cache(maxsize=4)
def movement_returns(code, publics, records, leaves_layout):
    if (len(code) != MOVE_SIZE or sha256(code).hexdigest() != MOVE_CODE or
            publics != leaves_layout or records != MOVE_RECORDS):
        raise ValueError('Movement CODE, public layout or symbolic OMF records differ')
    return decode_returns(code, publics, MOVE_UNIT)
