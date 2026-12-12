"""Board slot copies. The enclosing loops own the sentinel and index setup."""
# Symbol, address, unit, private prefix length. Watcom generates a redundant
# ESI to EAX copy only for the destination context. Neither loop uses RET.
SLOTS = (
    ('destination_slot_', 0x26ccf, 'destslot', 2),
    ('numbered_slot_', 0x27910, 'numslot', 0),
)
SIZE = 168
FIELDS = {
    3: 'player_x', 10: 'player_angle', 18: 'board_state_62f2a',
    25: 'board_state_5ad98', 33: 'board_state_6308a', 39: 'player_y',
    46: 'player_sector', 52: 'player_angle', 60: 'board_state_5acfa',
    68: 'board_state_5acda', 77: 'board_state_5ad58', 84: 'board_state_62ed8',
    90: 'player_x', 98: 'board_state_209fa', 105: 'board_state_2caa8',
    111: 'player_y', 117: 'player_z', 124: 'board_state_2cae8',
    130: 'player_horizon', 137: 'board_state_5ad18', 144: 'board_state_2ca28',
    150: 'board_state_5ae1c', 157: 'board_state_2ca68', 164: 'board_state_2cb28',
}
