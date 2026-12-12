"""In-place distance checks before each actor's action response."""
# EDX carries the scaled sprite index across the retained X limit check.
# Each triple describes the enclosing assembly span and both axis entry points.
PATHS = (
    (0x16e2a, 0x16e81, 0x16ea4), (0x16fb3, 0x16fcd, 0x16ff0),
    (0x17497, 0x174ea, 0x1750b), (0x17619, 0x1763a, 0x1765b),
    (0x17ae6, 0x17b02, 0x17b23), (0x17c31, 0x17c55, 0x17c76),
    (0x1810b, 0x18127, 0x18148), (0x18256, 0x1827a, 0x1829b),
    (0x1874a, 0x1879d, 0x187be), (0x188cc, 0x188ed, 0x1890e),
    (0x18db9, 0x18e10, 0x18e33), (0x18f42, 0x18f5c, 0x18f7f),
    (0x1940e, 0x1941e, 0x19441), (0x19552, 0x1956c, 0x1958f),
)
LAYOUT = {
    'actdist': (40, (('action_distance_x_', 0), ('action_distance_y_', 23))),
    'actdsts': (25, (('stack_distance_x_', 0),)),
}


def placements():
    for base, x, y in PATHS:
        if y - x == 35:
            yield f'action_x_{x:x}_', x, 24, 'stack_distance_x_', 'actdsts'
        else:
            if y - x != 33:
                raise ValueError('Unexpected actor distance check width')
            yield f'action_x_{x:x}_', x, 22, 'action_distance_x_', 'actdist'
        yield f'action_y_{y:x}_', y, 16, 'action_distance_y_', 'actdist'
