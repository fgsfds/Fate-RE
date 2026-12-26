"""Recount demo CODE and LE sites covered by the independently verified WLINK trials."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from check_collide import COLLIDE
import check_defaults
import check_emulator
import check_runtime_assembly
import check_runtime_io
import check_runtime_heap
import check_runtime_startup
import check_front
import check_hmi
import check_menus
import check_netlink
import check_gamecore
from check_geometry import BLOCK, GEOMETRY
from check_palette import PALETTE
from check_pcm import PCM
import check_render
import check_scripts
import check_streams
import check_strings
import check_syncplay
from check_slopes import SLOPES
from check_unit import EDITOR, MOVEMENT
import check_updates
from verify import DEMO, require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from le_fixups import read_le_fixups
import bind_sprite_routes as route
from restoration_diagram import DEMO_CODE_SITES, LINKED
from verify_c_leaf import FUNCTION_ADDRESSES, LEAVES, SPRITE_PATH_BOARDS


def units(spec):
    return [(start, size, absolute) for size, _, absolute, _, start in spec.values()]


def leaves(names):
    return [(FUNCTION_ADDRESSES[name], LEAVES[name][1], None) for name in names]


def trials():
    # The first trial also owns the height queries used again by three others.
    baseline = ('setinterpolation_', 'stopinterpolation_', 'updateinterpolations_',
                'dointerpolations_', 'restoreinterpolations_', 'ksqrt_', 'krand_')
    yield leaves(baseline) + units({'slphgt': SLOPES.units['slphgt']})
    yield [(FUNCTION_ADDRESSES['printscreeninterrupt_'], EDITOR.size, EDITOR.absolute)]
    yield units(PALETTE.units)
    yield units(SLOPES.units)
    yield units(PCM.units)
    # Interpolation and status adjustment already have their own placements.
    yield units(check_defaults.UNITS)
    movement = leaves(name for group in MOVEMENT.groups.values() for name in group)
    require(sum(size for _, size, _ in movement) == MOVEMENT.size, 'Movement coverage changed')
    yield movement + units(COLLIDE.units)
    yield leaves(SPRITE_PATH_BOARDS) + [(route.BASE, route.SIZE, 176)]
    yield units(BLOCK) + units(GEOMETRY.units)
    yield units(check_netlink.UNITS) + units(check_netlink.DIRECT)
    renderer = [(start, size, absolute) for start, size, absolute, _ in check_render.PARTS.values()]
    yield renderer + units(check_render.GEOMETRY) + units(check_render.LIBRARY)
    yield units(check_render.DRAWING)
    yield units(check_render.RASTER)
    # ksqrt was already counted among the baseline engine primitives.
    yield [(check_gamecore.START, check_gamecore.SIZE, check_gamecore.ABSOLUTE)]
    # Interpolation is already counted per function. The palette and input
    # objects repeat whole ranges. All four loose dependencies were counted earlier.
    yield units({k: v for k, v in check_front.UNITS.items() if k not in ('interp', 'intdraw')})
    yield units(check_menus.PROVEN) + units({n: unit for n, unit in check_menus.CHAIN.items()
                                           if n != 'menuunit'})
    # Recount the shared sprite lists, square root and random generator only once.
    yield units(check_updates.UNITS) + units(check_updates.INPUT)
    yield (units(check_updates.ENTRY) + units(check_updates.SLOTS) + units(check_updates.RECIPROCAL)
           + units({k: check_updates.DIRECT[k] for k in ('ksqrt', 'krand', 'sprlists')}))
    yield units(check_hmi.CODE)
    # syncplay reuses the complete netlink archive and both engine heap entries.
    yield units(check_syncplay.UNITS)
    # Only the continuous playback block and the CRT RNG add new ranges.
    # Keep the four previously checked helpers here to reject partial overlaps.
    yield units(check_updates.PLAYBACK) + units({name: check_updates.DIRECT[name]
                                                for name in ('inpsnap', 'frmtime', 'inside', 'updsect', 'randcrt')})
    # The script harness consumes real point, sector and RNG helpers already counted above.
    yield check_scripts.RANGES + [row[:3] for row in check_scripts.ENGINE.values()]
    yield [(start, size, None) for start, size, _ in map(check_streams.layout, check_streams.CODE)]
    yield [(start, size, None) for start, size, _ in map(check_strings.layout, check_strings.CODE)]
    yield check_emulator.RANGES
    yield check_runtime_io.RANGES
    yield check_runtime_startup.RANGES
    # The stream trial already covers both fill entries in __stos.
    yield check_runtime_assembly.RANGES
    yield check_runtime_heap.RANGES


def verify(image):
    require(sha256(image).hexdigest() == DEMO, 'Unknown reference')
    le = read_le_fixups(image)
    pointers = le['pointers']
    first, limit = 0x10000, 0x10000 + 414639
    require((le['record_count'], len(pointers), len(pointers.between(first, limit))) ==
            (23359, 23350, DEMO_CODE_SITES), 'Unexpected record or site count')

    ranges, occupied, sites = set(), set(), set()
    result = {}
    for (label, expected, count), group in zip(LINKED, trials(), strict=True):
        before, previous = len(occupied), len(sites)
        for start, size, absolute in group:
            end = start + size
            require(first <= start < end <= limit, f'{label} outside CODE')
            fields = pointers.between(start, end)
            require(absolute is None or len(fields) == absolute, f'{label} absolute count at {start:#x}')
            require(all(pos + 4 <= end for pos, _ in fields), f'{label} splits a relocation')
            if (start, end) in ranges:
                continue
            require(occupied.isdisjoint(range(start, end)), f'{label} overlaps a different range')
            ranges.add((start, end))
            occupied.update(range(start, end))
            sites.update(pos for pos, _ in fields)
        added = len(occupied) - before, len(sites) - previous
        require(added == (expected, count), f'{label} adds {added} bytes and sites')
        result[label] = dict(code=added[0], sites=added[1])
    return dict(code=len(occupied), sites=len(sites), available=DEMO_CODE_SITES, trials=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    print(json.dumps(verify(parser.parse_args().reference.read_bytes()), indent=2))
