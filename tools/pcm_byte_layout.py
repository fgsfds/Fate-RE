"""Public order and regression signatures for the complete PCM input object."""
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
EXTERNALS = (None, '_pcm_sample_end', '_pcm_mix_end', '_pcm_fractional_step',
             '_pcm_source_step', '_pcm_left_gain', '_pcm_right_gain')
DATA = {key: DATA_OFFSETS[key] for key in EXTERNALS[1:]}
CODE_SHA256 = '3ed44152e33a329b0889b083b07c2cebad86fb001d7917d567e0562dd8607f8e'
RECORD_SHA256 = 'e4682e04c533ecd4169120dd93d51ce060f8dfa04ff81ac68eeb22f7176ab9d9'


def verify_context(blob):
    """Check the whole object without supplying any placement or fixup data."""
    segments, publics, externals, groups, fixups = parsed_leaf_object(bytes(blob))
    if (len(segments) < 2 or segments[1]['cls'] != 'CODE'
            or any(s and s['data'] for s in segments[2:])):
        raise ValueError('PCM segment layout differs')
    raw = bytes(segments[1]['data'])
    if len(raw) != SIZE or sha256(raw).hexdigest() != CODE_SHA256:
        raise ValueError('PCM code differs')
    expected = []
    end = 0
    for name, (start, size, _) in OWNERS.items():
        if start != end or size <= 0:
            raise ValueError('Incomplete PCM function range')
        expected.append((1, start, name))
        end += size
    if end != SIZE or list(publics) != expected:
        raise ValueError('PCM public order or size differs')
    if tuple(externals) != EXTERNALS or len(fixups) != 480:
        raise ValueError('PCM declarations or fixup count differ')
    if context_record_digest(context_records(externals, groups, fixups)) != RECORD_SHA256:
        raise ValueError('PCM ordered fixups differ')
