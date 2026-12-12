"""Actor route and direct destination paths, ending at the sight scan."""
PUBLICS = ('follow_route_', 'direct_goal_', 'reversed_goal_')
EXTENTS = (177, 180, 180)
# The route body is contiguous. The direct bodies keep a four-byte
# movsx ebp, word [esp] between tile selection and destination lookup.
STARTS = ((0x16bc5, 0), (0x17239, 1), (0x17884, 2), (0x17ea9, 2),
          (0x184ec, 1), (0x18b54, 0), (0x191a9, 0))


def fixups(path):
    if path == 0:
        sites = (21, 33, 43, 49, 61, 68, 75, 81, 94, 100, 105, 112, 125, 142, 148, 153, 159, 169)
        names = ('_sprite_tile', '_route_current', '_route_x', '_actor_x', '_route_first',
                 '_route_current', '_actor_sector', '_route_y', '_actor_y', '_actor_x',
                 'updatesector_', '_actor_sector', '_actor_kind', '_actor_y', '_actor_x',
                 'move_actor_', '_actor_kind', '_route_current')
    else:
        sites = (16, 36, 52, 58, 64, 69, 75, 81, 95, 107, 113, 118, 125, 138, 161, 167, 172)
        names = ('_sprite_tile', '_sprite_tile', '_goal_x', '_actor_x', '_goal_y', '_actor_sector',
                 '_actor_y', '_goal_arg1', '_goal_arg2', '_actor_y', '_actor_x', 'updatesector_',
                 '_actor_sector', '_actor_kind', '_actor_x', '_actor_y', 'move_actor_')
    return {site: (name, not name.startswith('_')) for site, name in zip(sites, names, strict=True)}


def placements():
    for at, path in STARTS:
        yield f'actor_goal_{at:x}_', at, 37 if path else 170, path, 3
        if path:
            yield f'actor_goal_{at+41:x}_', at + 41, 136, path, 40
