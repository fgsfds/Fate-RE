"""Check both shared movement returns against separate objects and relocated callers."""
import argparse
from pathlib import Path

import check_cansee as visibility
import check_preparemirror as mirror
import check_pushmove as push
import check_vertical_range as height
import video_unit as unit
from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import image
from check_video_unit import check_controls, place_group
from verify_c_leaf import LEAVES, parsed_leaf_object, parsed_record_digest
from verify_c_suite import OBJECT_NAMES


def exercise(exe, blob, parsed, base):
    code, targets = place_group(blob, parsed, base, unit.MOVE_SIZE, 235, 43)
    memory = bytearray(image(exe))
    memory[base:base+len(code)] = code
    memory = bytes(memory)

    def body(symbol):
        start = targets[symbol]
        return start, memory[start:start+LEAVES[symbol][1]]

    entry, source = body('cansee_')
    for _, *case in visibility.CASES:
        visibility.check_case(source, memory, *case, entry=entry)
    entry, source = body('pushmove_')
    for name, *case in push.CASES:
        push.check_case(source, memory, *case, expected_queue=push.expected_queue(name), entry=entry)

    restore = targets['clipmove_'] + 867
    entry, source = body('getzrange_')
    height.exercise(entry, source, memory[restore:restore+6], restore=restore)
    entry, source = body('preparemirror_')
    for _, *case in mirror.CASES:
        mirror.run_case(source, memory, *case, entry=entry, restore=restore)


def returns(blob):
    segments, publics, names, groups, fixes = parsed_leaf_object(blob)
    return unit.movement_returns(segments[1]['data'], publics, parsed_record_digest(names, groups, fixes),
                                 unit.layout(LEAVES, unit.MOVE_PUBLICS, unit.MOVE_SIZE))


def check(exe, build):
    blob = (build / (unit.MOVE_UNIT + '.obj')).read_bytes()
    parsed = parsed_leaf_object(blob)
    code = parsed[0][1]['data']
    jumps = returns(blob)
    exits = {
        'cansee_': ('copytilepiece_', 330), 'pushmove_': ('copytilepiece_', 330),
        'getcliplines_': ('clipmove_', 867), 'getzrange_': ('clipmove_', 867),
        'preparemirror_': ('clipmove_', 867),
    }
    assert jumps == {name: {LEAVES[name][1]-5: target} for name, target in exits.items()}
    controls = {name: OBJECT_NAMES[unit.MOVE_SPLIT[name]] for name in unit.MOVE_PUBLICS}
    # The line builder and clipmove already shared a local jump in the controls.
    assert check_controls(build, parsed, jumps, controls) == (6, 4)
    for base in (0x220000, 0x330000):
        exercise(exe, blob, parsed, base)

    def reject(candidate):
        try:
            returns(candidate)
        except ValueError:
            return
        raise AssertionError('Accepted a changed movement jump or operand')

    for _, start, name in parsed[1]:
        if name in exits:
            site = start + LEAVES[name][1] - 4
            reject(mutate_code(blob, site, code[site] ^ 1))
    reject(mutate_external(blob, b'_clipsectnum', b'_clipsectnuX'))
    print(f'PASS: {len(code)} bytes, 235 DATA, 43 calls, 5 shared returns, two placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
