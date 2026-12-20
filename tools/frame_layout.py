"""Complete bundled frame passes and the viewport dispatch left in assembly."""
from functools import lru_cache
import json
from pathlib import Path

ENTRY, LENGTH = 0x2c48d, 3376
SIZE, BASE = 80, ENTRY - 80
DENSE_COUNTS = (4, 16)
TABLES = ((1, 0, 16), (1, 16, 64))
OWNER = None  # The bundled objects keep both tables as context only.
CAMERA, SELECT, OVERLAY = 'frcamera', 'frselect', 'frover'
INSTRUCTIONS = {CAMERA: 827, SELECT: 836, OVERLAY: 848}
PUBLICS = {
    CAMERA: ('render_camera_pass_', 3339,
             '3120dd8dbe077417664b1d8049c8b9e34a1428e977638bcc54ae30f9b3243605'),
    SELECT: ('render_selection_pass_', 3339,
             '4a7bfd21b8b7fb371808672dba1844aafd0c19e37ea8848749f0443259f90c9c'),
    OVERLAY: ('render_overlay_pass_', 3376,
              '70f7bb279855545d16049b4bdd86e22c26365a31c38456a3f69e182d86cb781b'),
}
RECORDS = {
    'render_camera_pass_': 'd3542c040903fc5c61e3034b7d1fbae3373cc87ad20c6205ad38c9e94c1c10df',
    'render_selection_pass_': '44f6c8d813efb97590009818697e10a5fce8200280b04fe35a5b962911bdef23',
    'render_overlay_pass_': 'd24e008c69cacdb88bb6bb19cf757d9315058e841a086902f26b7140681f711e',
}
PREFIXES = {
    'render_camera_pass_': '28fa3d3d855d6b5a130c641a2fc37207ffa88a570f3120abea7b4337acc769d0',
    'render_selection_pass_': 'c7ea3b7ed942e3843dd3cfed2835f499b4a8ecb27cae86c179d2734d2b3448b1',
    'render_overlay_pass_': '5137d4bd51c9145302ccf8317eb9d5ef6f9c5f0112e28bded301e0357171441a',
}

# Fill only gaps between the previous C spans. The selection pass has a
# three-byte longer angle calculation and a shorter pair of viewport switches.
# No fields or branches are rewritten when selecting these instruction runs.
VIEW_START, VIEW_END = 0x394, 0x515
PASSES = (
    (0x000, CAMERA, 0), (0x147, OVERLAY, 0), (0x1bf, SELECT, 3),
    (0x347, OVERLAY, 0), (VIEW_START, None, 0),
    (VIEW_END, SELECT, -37), (0x5aa, OVERLAY, 0),
    (0x639, SELECT, -37), (0x688, OVERLAY, 0),
    (0xaff, SELECT, -37), (0xb14, OVERLAY, 0), (0xd27, SELECT, -37),
)
MODELS = (
    'render-gameplay-hud', 'render-gameplay-view', 'render-gameplay-view-fields',
    'render-gameplay-viewport', 'viewport-case-values', 'render-gameplay-close-hit',
    'render-gameplay-finish', 'render-gameplay-middle', 'render-gameplay-setup',
    'render-gameplay-coordinates', 'render-camera-z-fields', 'render-gameplay-angle',
    'render-camera-angle-sum', 'render-gameplay-selection', 'render-gameplay-world',
    'render-gameplay-timed', 'render-world-z-field', 'render-player-parameter',
    'render-overlay-clip', 'render-gameplay-weapon', 'render-listener-rank',
    'render-sector-visibility', 'render-listener-finish',
)


def partition(previous, passes=PASSES):
    """Yield only uncovered ranges, splitting a gap when the matching pass changes."""
    starts = [a for a, _, _ in passes]
    if not starts or starts[0] != 0 or starts != sorted(set(starts)) or starts[-1] >= LENGTH:
        raise ValueError('Invalid gameplay pass boundaries')
    cursor = 0
    for start, size in sorted(previous) + [(LENGTH, 0)]:
        if start < cursor or size < 0 or start + size > LENGTH or (not size and start != LENGTH):
            raise ValueError('Invalid gameplay placement')
        for (lo, unit, shift), hi in zip(passes, starts[1:] + [LENGTH]):
            a, b = max(lo, cursor), min(start, hi)
            if b <= a:
                continue
            if unit is None:
                if shift or not VIEW_START <= a < b <= VIEW_END:
                    raise ValueError('Invalid viewport range')
            elif unit not in PUBLICS or not 0 <= a + shift < b + shift <= PUBLICS[unit][1]:
                raise ValueError('Gameplay pass outside compiler output')
            yield unit, a, a + shift, b - a
        cursor = start + size


@lru_cache(maxsize=1)
def ranges():
    previous = []
    for name in MODELS:
        model = json.loads((Path(__file__).parent / 'data' / (name + '.json')).read_bytes())
        previous.extend((at - ENTRY, b - a) for _, a, b, at in model['sections'])
    return tuple(partition(previous))


def placements():
    return tuple((f'frame_pass_{a:04x}_', unit, a, offset, count)
                 for unit, a, offset, count in ranges() if unit is not None)
