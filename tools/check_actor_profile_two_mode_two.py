"""Check profile-two targeting, the attack strip and candidate selection."""
import argparse
from pathlib import Path

import actor_profile_two_ranged as model
from actor_ranged_fixture import SLOT, TARGET_ACTOR, branches, check, run

CASES = [
    {"name": "dead", "kind": 3},
    {"name": "inactive actor has no sprite slot", "kind": 3, "slot": -1},
    {"name": "first reaction", "kind": 4},
    {"name": "second reaction", "kind": 5},
    {"name": "frozen attack animation", "tile": 132, "clock": 0},
    {"name": "advance attack animation", "tile": 132},
    {"name": "shot at caller coordinates", "tile": 135},
    {"name": "shot at actor eye height", "tile": 135, "target_actor": TARGET_ACTOR},
    {"name": "shot callback modifies the next frame", "tile": 135, "shot_tile": 149},
    {"name": "attack animation wraps to idle", "tile": 140},
    {"name": "idle without a clock tick", "clock": 0, "tile": 125},
    {"name": "visible idle starts attack", "tile": 125, "random": [2, 11]},
    {"name": "visible idle exceeds attack threshold", "tile": 125, "random": [2, 80]},
    {"name": "visible idle samples after prior fire", "tile": 125, "fired": 1, "random": [7, 98, 512, 0]},
    {"name": "idle without stored destination", "destination_sector": -1, "random": [5, 512, 0]},
    {"name": "active keeps ordinary floor", "kind": 2, "floor_hit": 0x4001},
    {"name": "active keeps current sprite floor", "kind": 2, "floor_hit": 0xc000 + SLOT},
    {"name": "active rejects another sprite floor", "kind": 2, "floor_hit": 0xc000 + SLOT + 1},
    {"name": "movement updates active frame twice", "kind": 2, "move_kind": 1},
    {"name": "movement updates active frame during recovery", "kind": 2, "move_kind": 1, "recovery": 3},
    {"name": "skip zero offsets and reject hitag", "kind": 2, "visible": 0, "random": [0, 0, 512, 0],
     "candidates": [(2,)], "hitag": 2},
    {"name": "rejected hint persists into retry", "kind": 2, "visible": 0, "random": [512, 0, 0, 512],
     "candidates": [(2,), (1, 2)], "hitag": 2, "seed": 1},
    {"name": "lookup finds no sector", "kind": 2, "visible": 0, "candidates": [(), ()]},
    {"name": "first candidate farther than existing location", "kind": 2, "visible": 0, "player_x": 1000},
    {"name": "reaction preserves high coordinate bits", "kind": 4, "sprite_x": 0xfffffff0},
    {"name": "reaction tile addition wraps its signed word", "kind": 5, "base_tile": 32750},
    {"name": "signed coordinate boundary wrap", "kind": 2, "visible": 0,
     "sprite_x": 0x7ffffff0, "player_x": 0x80000090},
    {"name": "negative sampled offset", "kind": 2, "visible": 0, "random": [32767, 0], "player_x": -900},
    {"name": "overlap preserves low seed 1", "kind": 2, "visible": 0, "seed": 1, "candidates": [(1, 2)]},
    {"name": "overlap preserves low seed 2", "kind": 2, "visible": 0, "seed": 2, "candidates": [(1, 2)]},
    {"name": "overlap falls back for negative seed", "kind": 2, "visible": 0, "seed": -1, "candidates": [(1, 2)]},
]


def cases():
    for target in (0, TARGET_ACTOR):
        for clock in (0, 1):
            for tile in (124, 125, 129, 130, 134, 135, 136, 140, 141):
                yield dict(tile=tile, clock=clock, target_actor=target)
        for kind in (0, 1, 2, 6):
            for move in (0, 1, 4, 5):
                yield dict(kind=kind, target_actor=target, move_kind=move)
            for destination in (-1, 1):
                for recovery in (0, 1):
                    yield dict(kind=kind, target_actor=target, destination_sector=destination,
                               visible=0, recovery=recovery, candidates=[()])
        for fired in (0, 1):
            for visible in (0, 1, 0xf0010001):
                for roll in (79, 80, 255):
                    yield dict(tile=125, visible=visible, fired=fired, random=[7, roll, 512, 0],
                               target_actor=target)
        for floor in (0xbfff, 0xc000, 0xc004, 0xc005, 0xc006, 0xffffffff):
            yield dict(kind=1, floor_hit=floor, target_actor=target, random=[512, 0])
        for tile in (129, 135, 140, 141):
            yield dict(tile=135, shot_tile=tile, target_actor=target)
    # A step of 128 units can shorten, tie or increase the current distance.
    for player in (1063, 1064, 1065, 0x80000000, 0xffffffff):
        for dx, dy in ((512, 0), (0, 512), (32767, 512)):
            yield dict(kind=2, visible=0, player_x=player, player_y=2000, random=[dx, dy])
    for first in ((), (1,), (2,)):
        for hitag in (None, 1, 2):
            yield dict(kind=2, visible=0, candidates=[first, (1, 2)], seed=1,
                       random=[512, 0, 0, 512], hitag=hitag)
    yield from CASES


def mutations(blocks):
    # Deliberately corrupt independent arithmetic and the inherited stack
    # hint in memory. No object or produced executable is modified.
    name, code, mapping = blocks[2]
    assert name == 'act2m2'
    jumps = branches(code, model.ENTRY)

    def replay(case, body):
        return run(case, body, mapping, jumps, entry=model.ENTRY, dual=False)[0]

    for case, at, old, new in ((dict(tile=132), 284, 5, 6),
                               (dict(kind=2, visible=0, random=[512, 0]), 905, 0x80, 0)):
        altered = bytearray(code)
        assert altered[at] == old
        altered[at] = new
        assert replay(case, bytes(altered)) != replay(case, code)
    altered = bytearray(code)
    assert altered[974] == 0x20
    altered[974] = 0x24
    try:
        replay(CASES[-3], bytes(altered))
    except AssertionError as exc:
        assert str(exc) == 'sector hint slot'
    else:
        raise AssertionError('Different sector hint slot was accepted')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build, model, cases,
          dual=False, data_count=83, call_count=12, mutations=mutations)
