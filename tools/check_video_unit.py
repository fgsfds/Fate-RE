"""Compare the combined display unit with all twelve isolated compiler objects."""
import argparse
from pathlib import Path

import check_view_angle_table as angles
import check_wallfront as wall
import video_unit as unit
from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import DS
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details,
                           parsed_leaf_object, parsed_record_digest)
from verify_c_suite import OBJECT_NAMES


def fields(parsed, start, size):
    """Compare external operands in OMF order, independent of EXTDEF numbering."""
    segments, _, names, groups, fixes = parsed
    for f in fixes:
        if f.segment != 1 or not start <= f.offset < start+size:
            continue
        if (f.target[0] != 2 or f.frame[0] != 1 or f.frame[1] not in groups or
                f.width != 4 or f.location != 9 or f.offset+4 > start+size or f.displacement):
            raise ValueError('Unexpected engine fixup')
        yield (f.offset-start, names[f.target[1]], f.relative,
               segments[1]['data'][f.offset:f.offset+4])


def check_controls(build, parsed, jumps, controls):
    segments, publics, *_ = parsed
    split = {}
    shared = 0
    for _, start, name in publics:
        size = LEAVES[name][1]
        code = segments[1]['data'][start:start+size]
        obj = controls[name]
        if obj not in split:
            split[obj] = parsed_leaf_object((build / (obj + '.obj')).read_bytes())
        prior = split[obj]
        pos, = [off for s, off, n in prior[1] if s == 1 and name == n]
        old = prior[0][1]['data'][pos:pos+size]
        same, skip = [], set()
        local = {pc + (2 if len(spec) == 3 else 1): spec[:2]
                 for pc, spec in jumps.get(name, {}).items()}
        for ref in fields(prior, pos, size):
            at, target, relative, addend = ref
            if at not in local:
                same.append(ref)
                continue
            owner, offset = local[at]
            if (not relative or addend != bytes(4) or
                    FUNCTION_ADDRESSES[target] != FUNCTION_ADDRESSES[owner] + offset):
                raise ValueError('Split exit changed destination in ' + name)
            skip.update(range(at, at+4))
            shared += 1
        if name == 'initialize_vesa_mode_':
            # Its isolated control has five pops and RET in place of the
            # jump. check_vesa_init compares these with the grouped scanner.
            skip.update(range(size-5, size))
        if (same != list(fields(parsed, start, size)) or len(old) != size or
                any(a != b and pc not in skip for pc, (a, b) in enumerate(zip(old, code)))):
            raise ValueError('Changed engine instructions or operands in ' + name)
    return len(split), shared


def place_group(blob, parsed, base, size, absolute, relative):
    # At a contiguous placement the original compiler-local branches must
    # work without a single changed bit. Only OMF operands may differ.
    segments, publics, _, _, fixes = parsed
    targets = FUNCTION_ADDRESSES.copy()
    targets.update({name: base+off for _, off, name in publics})
    data = {name: value+DS for name, value in DATA_OFFSETS.items()}
    result = bytearray()
    for _, start, name in publics:
        assert start == len(result)
        code, refs = bind_leaf_details(blob, name, data, address=base+start, functions=targets)
        assert len(code) == LEAVES[name][1]
        for site, value in refs.items():
            assert code[site:site+4] == value.to_bytes(4, 'little')
        result.extend(code)
    original = segments[1]['data']
    allowed = {i for f in fixes for i in range(f.offset, f.offset+f.width)}
    assert len(result) == len(original) == size
    assert all(a == b or i in allowed for i, (a, b) in enumerate(zip(result, original)))
    assert len(allowed) == 4 * (absolute+relative) and sum(f.relative for f in fixes) == relative
    return bytes(result), targets


def place(blob, parsed, base):
    result, targets = place_group(blob, parsed, base, unit.SIZE, 685, 113)
    entry = targets['rebuild_view_angle_table_']
    restore = targets['transmaskvline_'] + angles.TAIL - FUNCTION_ADDRESSES['transmaskvline_']
    table = result[entry-base:entry-base+angles.SIZE]
    tail = result[restore-base:restore-base+6]
    for case in angles.named_cases():
        observation = angles.exercise(table, case, tail=tail, entry=entry, restore=restore)
        angles.check_reference(case, observation)
    entry = targets['wallfront_']
    restore = targets['ceilspritescan_'] + wall.RESTORE - FUNCTION_ADDRESSES['ceilspritescan_']
    body = bytes(result[entry-base:entry-base+wall.SIZE])
    tail = bytes(result[restore-base:restore-base+6])
    for label, second, camera, expected in wall.CASES:
        assert wall.run_case(body, tail, second, camera, entry=entry, restore=restore) == expected, label


def check(build):
    blob = (build / (unit.UNIT + '.obj')).read_bytes()
    parsed = parsed_leaf_object(blob)
    segments, publics, names, groups, fixes = parsed
    code = segments[1]['data']
    jumps = unit.checked_returns(code, publics, parsed_record_digest(names, groups, fixes), unit.layout(LEAVES))
    controls = {name: OBJECT_NAMES[unit.SPLIT[name]] for name in unit.PUBLICS}
    assert check_controls(build, parsed, jumps, controls) == (12, 14)
    for base in (0x220000, 0x330000):
        place(blob, parsed, base)

    def reject(candidate):
        try:
            bind_leaf_details(candidate, 'wallfront_', DATA_OFFSETS,
                              address=wall.ENTRY, functions=FUNCTION_ADDRESSES)
        except ValueError:
            return
        raise AssertionError('Accepted changed video return or operand')

    for _, start, name in publics:
        for pc, spec in jumps.get(name, {}).items():
            offset = start+pc+(2 if len(spec) == 3 else 1)
            reject(mutate_code(blob, offset, code[offset] ^ 1))
    reject(mutate_external(blob, b'query_vesa_mode_', b'query_vesa_modX_'))
    print(f'PASS: {unit.SIZE} video bytes, {len(publics)} publics, 12 split objects, '
          '685 DATA and 113 relative operands, 17 local returns, two placements')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    check(parser.parse_args().build)
