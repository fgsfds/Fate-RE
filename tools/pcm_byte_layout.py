"""PCM mixer tables and regression signatures for the complete input object."""
from hashlib import sha256
from itertools import product

from verify_c_leaf import (
    LEAVES, DATA_OFFSETS, parsed_leaf_object, context_record_digest, context_records,
)


def names():
    """Physical order of the two banks of 64 mixer functions."""
    for swap, gain, kind, src, dst, bits, bias in product(
        ('', 'swapped_'), ('', 'scaled_'), ('mix', 'resample'), ('mono', 'stereo'),
        ('mono', 'stereo'), (8, 16), ('', 'un')
    ):
        yield f'{kind}_{gain}{swap}{src}_to_{dst}_{bias}signed_{bits}_'


PUBLICS = tuple(names())
BASE = LEAVES[PUBLICS[0]][0]
SIZE = 6976
OWNERS = {name: (LEAVES[name][0] - BASE, LEAVES[name][1], LEAVES[name][0] - 0x25600)
          for name in PUBLICS}
EXTERNALS = (None, *PUBLICS, '_pcm_sample_end', '_pcm_mix_end', '_pcm_fractional_step',
             '_pcm_source_step', '_pcm_left_gain', '_pcm_right_gain')
DATA = {key: DATA_OFFSETS[key] for key in EXTERNALS[len(PUBLICS) + 1:]}
CODE_SHA256 = 'f0d4ffb2add4c10dddf9df3ab03ed3efbbb61746c1a39bc0c1e7c32a0cd998cf'
RECORD_SHA256 = '683256d053f1daa670d95ab2b39b6593dfc5768e003dc4170353648eeb404f1f'


TABLES = {'pcminput.obj': ('input', 128), 'pcmaudio.obj': ('output', 32)}
TABLE_SIZE = 256 * 4


def pcm_region(direction):
    start, size = LEAVES[f'audio_{direction}_region_start_']
    end, _ = LEAVES[f'audio_{direction}_region_end_']
    return start + size - 0x25600, end - 0x25600


def bind_pcm_dispatch(name, blob):
    """Let the ordinary leaf binder resolve the compiler's function pointers."""
    from verify_c_leaf import bind_leaf_details
    direction, count = TABLES[name]
    start, end = pcm_region(direction)
    segments, publics, externals, _, fixups = parsed_leaf_object(blob)
    table = f'_audio_{direction}_dispatch'
    if (len(publics) != count + 1 or publics[0] != (1, 0, table)
            or len(segments[1]['data']) != end - start):
        raise ValueError('PCM dispatch layout differs')
    if any(segments[1]['data'][:TABLE_SIZE]):
        raise ValueError('Nonzero PCM dispatch addend or reserved slot')

    # Every entry points at the next complete public in the same translation unit.
    targets = {}
    cursor = TABLE_SIZE
    for seg, offset, symbol in publics[1:]:
        if seg != 1 or offset != cursor or symbol not in LEAVES:
            raise ValueError('PCM dispatch public order differs')
        raw, size = LEAVES[symbol]
        if raw - 0x25600 != start + offset or size <= 0:
            raise ValueError('PCM function position differs')
        targets[symbol] = start + offset - 0x10000
        cursor += size
    if start + cursor != end:
        raise ValueError('PCM function coverage differs')

    fields = [fix for fix in fixups if fix.segment == 1 and fix.offset < TABLE_SIZE]
    if len(fields) != count:
        raise ValueError('Incomplete PCM dispatch')
    for index, (fix, target) in enumerate(zip(fields, targets, strict=True)):
        if (fix.offset != index * 4 or fix.width != 4 or fix.location != 9 or fix.relative
                or fix.displacement or fix.target[0] != 2 or not 0 < fix.target[1] < len(externals)
                or externals[fix.target[1]] != target):
            raise ValueError(f'Wrong PCM {direction} target at slot {index}')
    codes = {}
    code, refs = bind_leaf_details(blob, table, {}, address=start,
                                   absolute_code=targets, code_bindings=codes)
    if len(code) != TABLE_SIZE or codes != refs or len(codes) != count:
        raise ValueError('Unexpected PCM CODE pointer layout')
    return code, codes


def verify_context(blob):
    """Check the whole object without supplying any placement or fixup data."""
    segments, publics, externals, groups, fixups = parsed_leaf_object(bytes(blob))
    if (len(segments) < 2 or segments[1]['cls'] != 'CODE'
            or any(s and s['data'] for s in segments[2:])):
        raise ValueError('PCM segment layout differs')
    raw = bytes(segments[1]['data'])
    if len(raw) != SIZE + TABLE_SIZE or sha256(raw).hexdigest() != CODE_SHA256:
        raise ValueError('PCM code differs')
    expected = [(1, 0, '_audio_input_dispatch')]
    end = 0
    for name, (start, size, _) in OWNERS.items():
        if start != end or size <= 0:
            raise ValueError('Incomplete PCM function range')
        expected.append((1, TABLE_SIZE + start, name))
        end += size
    if end != SIZE or list(publics) != expected:
        raise ValueError('PCM public order or size differs')
    if tuple(externals) != EXTERNALS or len(fixups) != len(PUBLICS) + 480:
        raise ValueError('PCM declarations or fixup count differ')
    if context_record_digest(context_records(externals, groups, fixups)) != RECORD_SHA256:
        raise ValueError('PCM ordered fixups differ')
