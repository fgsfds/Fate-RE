"""Use the full polygon clipper around the four compiled stitching paths."""

from placement_gaps import gaps

ENTRY, LENGTH, JUMP = 0x5b230, 3463, 3458
OWNER = 'clpoly'
PUBLICS = {
    OWNER: ('clippoly_', 3464,
            '3c8e971826b5d408564e3b2651da34152c48cacb12de62d92148129c8577b634'),
    'clreturn': ('clip_shared_return_', LENGTH,
                 'b80b9efb9eb98fb1d9bf4386a27692410c7d60853594d91e24a39850ae421ccb'),
}
RECORDS = {
    'clippoly_': '37877e5cb74d00321d961dadaac01fbe4760210513c260bffd63cb02f0220637',
    'clip_shared_return_': 'adf1c5f14a313b780af9c078cc0f0be57a073ac59de4e832a6013e064d43a821',
}


# Each edge has the same sequence of C sign tests and negations. Keep
# their complete instruction spans, including their adjacent C arithmetic.
# All other instructions through ADD ESP come from the ordinary build.
STITCH = ((0, 6), (8, 2), (35, 2), (51, 21), (74, 2), (110, 2),
          (112, 42), (156, 2), (188, 2), (225, 2), (262, 2))
RETAIN = {f'clippoly_stitch_{ENTRY+edge+pos:x}_': (edge+pos, size)
          for edge in (0x252, 0x593, 0x8e0, 0xc23) for pos, size in STITCH}


def placements():
    parts = [(f'clip_polygon_body_{start:04x}_', OWNER, start, start, count)
             for start, count in gaps(RETAIN.values(), JUMP, 'polygon clipper')]
    # Only the symbolic jump to ceilspritescan needs the shared-return build.
    parts.append(('clip_polygon_restore_', 'clreturn', JUMP, JUMP, LENGTH - JUMP))
    return tuple(parts)
