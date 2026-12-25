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
# Compare all split procedures independently, including the private VBE
# restore and the two separate parts of the old wall order function.
SPLIT = {name: 'split_' + name for name in PUBLICS + ('wallfront_geometry_',)}


def layout(leaves):
    offset, result = 0, []
    for name in PUBLICS:
        result.append((1, offset, name))
        offset += leaves[name][1]
    if offset != SIZE:
        raise ValueError('Video public lengths differ')
    return tuple(result)


def decode_returns(code, publics):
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
