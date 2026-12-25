"""Verified compiler-local returns for the grouped Build video procedures."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256

UNIT = 'videoun'
SIZE = 12541
CODE = '9415b110c19825e9b5489775e65f9a1dbf665a154ceda4322186c8d48cfb4ded'
RECORDS = 'd0be23023506f33775b134e415574bd372f9eeb433d50c858f4efce2456ceee4'
PUBLICS = (
    'ceilspritescan_', 'ceilspritehline_', 'transmaskvline_', 'transmaskvline2_',
    'initialize_vesa_mode_', 'set_vesa_dac_width_', 'select_vesa_draw_page_',
    'present_regions_', 'wallfront_', 'transmaskwallscan_', 'loadtile_',
    'allocatepermanenttile_', 'load_art_files_', 'readpixel16_', 'screencapture_',
    'drawmaskwall_', 'fillpolygon_',
)
# Two more procedures use the final six bytes of wallscan, which
# remains adjacent to maskwallscan in both the unit and the image.
COLUMN_UNIT = 'walltext'
COLUMN_SIZE = 7200
COLUMN_PUBLICS = ('wallscan_', 'maskwallscan_', 'draw_screen_text_', 'makepalookup_')
COLUMN_CODE = '8aec4fc524aec7859bb177c0c933d4d98f320931e07c9dcd565904c52717641a'
COLUMN_RECORDS = '894b6cedefc3f4de27a03f55b34c9e4ff2bddda7ca6735708d749d2141e881f8'

# Compare all split procedures independently, including the private VBE
# restore and the two separate parts of the old wall order function.
SPLIT = {name: 'split_' + name for name in PUBLICS + ('wallfront_geometry_',)}
COLUMN_SPLIT = {name: 'split_' + name for name in COLUMN_PUBLICS[2:]}


def layout(leaves, publics=PUBLICS, size=SIZE):
    offset, result = 0, []
    for name in publics:
        result.append((1, offset, name))
        offset += leaves[name][1]
    if offset != size:
        raise ValueError('Video public lengths differ')
    return tuple(result)


def decode_returns(code, publics, *, columns=False):
    """Find cross-public edges in the emitted code. Never infer a new destination."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_IMM
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    restores = {
        ('ceilspritescan_', bytes.fromhex('5d5f5e595bc3')): 5,
        ('transmaskvline_', bytes.fromhex('5d5f5e5a595bc3')): 9,
        ('transmaskvline_', bytes.fromhex('5f5e5a595bc3')): 2,
    }
    if columns:
        restores = {('wallscan_', bytes.fromhex('5d5f5ec20800')): 2}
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
            if columns and name == 'maskwallscan_' and 0 <= target < start:
                # The pair is placed as a block. Its local short and near
                # jumps are checked unchanged against the two-scan control.
                continue
            if target not in targets:
                raise ValueError('Unexpected video return destination in ' + name)
            peer, offset, tail = targets[target]
            spec = (peer, offset)
            if ins.size == 6 and ins.bytes[0] == 0x0f and 0x80 <= ins.bytes[1] <= 0x8f:
                spec += (ins.bytes[1],)
            elif ins.size != 5 or ins.bytes[0] != 0xe9:
                raise ValueError('Unexpected video return encoding')
            jumps.setdefault(name, {})[ins.address-start] = spec
            found[peer, tail] += 1
        if pos != end or any(start <= t < end and t not in boundaries for t in targets):
            raise ValueError('Incomplete video instruction stream in ' + name)
    if found != restores:
        raise ValueError('Video return counts differ')
    return jumps


@lru_cache(maxsize=4)
def checked_returns(code, publics, records, expected):
    if (len(code) != SIZE or sha256(code).hexdigest() != CODE or
            publics != expected or records != RECORDS):
        raise ValueError('Video CODE, public layout or symbolic OMF records differ')
    return decode_returns(code, publics)


@lru_cache(maxsize=4)
def column_returns(code, publics, records, leaves_layout):
    if (len(code) != COLUMN_SIZE or sha256(code).hexdigest() != COLUMN_CODE or
            publics != leaves_layout or records != COLUMN_RECORDS):
        raise ValueError('Column CODE, public layout or symbolic OMF records differ')
    return decode_returns(code, publics, columns=True)
