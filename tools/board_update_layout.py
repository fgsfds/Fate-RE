"""Use the full board update except for its compiler-generated absolute-value negation."""

from placement_gaps import gaps

ENTRY, LENGTH = 0x2a56e, 3579
OWNER = 'tagcode'
PUBLICS = {
    OWNER: ('tagcode_', LENGTH,
            'c351537052338884de1a86a7ccae1840093ca13e1c638218d0036fafd0b84f51'),
}
RECORDS = {
    'tagcode_': '57e0d4073e3de700f7964f894fdac43d646b5683c84a2bc9f2684a3e5814e687',
}


# The full C context inlines the six-byte Build klabs helper. Its last
# instruction is also generated from ordinary C in the moving-train code.
RETAIN = {'board_late_d18_': (0xd18, 2)}


def placements():
    return tuple((f'tagcode_body_{start:04x}_', OWNER, start, start, count)
                 for start, count in gaps(RETAIN.values(), LENGTH, 'board update'))
