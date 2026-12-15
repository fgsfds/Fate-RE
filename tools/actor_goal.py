"""Actor route and direct destination paths, ending at the sight scan."""
PUBLICS = ('follow_route_', 'direct_goal_', 'reversed_goal_')
EXTENTS = (177, 180, 180)
# The route body is contiguous. The direct bodies keep a four-byte
# movsx ebp, word [esp] between tile selection and destination lookup.
STARTS = ((0x16bc5, 0), (0x17239, 1), (0x17884, 2), (0x17ea9, 2),
          (0x184ec, 1), (0x18b54, 0), (0x191a9, 0))


# Hash complete private CODE and ordered compiler records. The linker reads
# the real OMF fixups, including the offsets within each shared record.
CODE = {
    'follow_route_': '23d0e3303ada239dfe44ec8204d3b59fcdeb71ff83ace397ffe79d49016081f9',
    'direct_goal_': '97beda7de004c1e06d88d8de7b83aeba86f109c524dd9b7f2ae05e79675204be',
    'reversed_goal_': 'fd7a9c1f849035aa50acc4f3369036b21238890e2942770d4a8b2ae6c61ec2ec',
}
RECORDS = {
    'follow_route_': '046513cc22803d6482b65cae2b291f35a7533728783f09c5bd60ec6aef74cd44',
    'direct_goal_': '2c1fe228e90fe88d3a9290aaa8049f405941281df8653a1b272a4c1f4a68dd12',
    'reversed_goal_': '2c1fe228e90fe88d3a9290aaa8049f405941281df8653a1b272a4c1f4a68dd12',
}


def placements():
    for at, path in STARTS:
        yield f'actor_goal_{at:x}_', at, 37 if path else 170, path, 3
        if path:
            yield f'actor_goal_{at+41:x}_', at + 41, 136, path, 40
