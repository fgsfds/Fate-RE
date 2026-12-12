"""Exercise the dual firing strips, sector hints and movement with modeled Build calls."""
import argparse
from pathlib import Path

import actor_profile_one_ranged as model
from actor_ranged_fixture import TARGET_ACTOR, check


def cases():
    yield dict(kind=3, slot=-1)
    for kind in (3, 4, 5):
        yield dict(kind=kind, target_actor=TARGET_ACTOR)
        yield dict(kind=kind, base_tile=32750)
    for other in (0, TARGET_ACTOR):
        for clock in (0, 1):
            for tile in (159, 160, 165, 166, 170, 171, 179, 180, 185, 186, 190, 191):
                yield dict(tile=tile, clock=clock, target_actor=other)
        for tile in (155, 175):
            for shot in (79, 80, 255):
                for visible in (0, 1, 0xf0010001):
                    yield dict(tile=tile, random=[6, shot, 512, 0], target_actor=other,
                               visible=visible)
            yield dict(tile=tile, fired=1, random=[7, 17, 0, 0, 512, 0], target_actor=other)
        yield dict(tile=155, shot_tile=175, random=[7, 1, 1], target_actor=other)
        for kind in (0, 1, 2, 6):
            for move in (0, 1, 4, 5):
                for roll in (127, 128):
                    yield dict(kind=kind, move_kind=move, target_actor=other, random=[roll])
        for floor_hit in (0xbfff, 0xc000, 0xc005, 0xffffffff):
            yield dict(kind=1, floor_hit=floor_hit, target_actor=other, random=[32767, 0])
        for kind in (0, 1, 2):
            for recovery in (0, 1):
                yield dict(kind=kind, destination_sector=-1, visible=0, recovery=recovery,
                           target_actor=other, candidates=[()])
        yield dict(kind=2, tile=175, recovery=0, target_actor=other)
        yield dict(kind=2, tile=175, recovery=1, target_actor=other)
    # A rejected attempt supplies the next lookup's starting sector.
    for hitag in (None, 1, 2):
        for first in ((), (1,), (2,)):
            yield dict(kind=2, hitag=hitag, candidates=[first, (1, 2)], visibility=[0, 0, 1],
                       seed=-1, random=[512, 0, 0, 1024])
    for seed in (1, 2, -1):
        yield dict(kind=2, seed=seed, visibility=[0, 1], candidates=[(1, 2)],
                   random=[512, 0])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build, model, cases,
          dual=True, data_count=89, call_count=14)
