"""Place the verified C, NASM and library spans into contiguous LE object images."""
import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from code_attribution import DEFAULT_PRECOMPILED_CODE
from compare_exe import TARGET_SHA256
from graphics_font_dependency import GRAPH_LIBRARY, load_fonts
from match_objects import read_object
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES
from leaf_batch import production_binder
from verify_cache_unit import verify_unit_layout
from verify_network_defaults import SCALARS, verify_object
from restoration_registry import switch_groups


CODE_RAW, CODE_SIZE = 0x35600, 414639
DATA_RAW, DATA_SIZE = 0x9b600, 104931
ROOT = Path(__file__).resolve().parents[1]


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def read_inventory(name):
    inventory = json.loads((ROOT / 'tools/data' / (name + '.json')).read_text(encoding='utf-8'))
    if inventory['target_sha256'] != TARGET_SHA256:
        raise ValueError(f'Wrong executable inventory: {name}')
    return inventory['spans'] + inventory.get('non_routine_code_spans', [])


def place(spans, start, size):
    result = bytearray()
    cursor = start
    for address, payload in sorted(spans):
        if address != cursor:
            raise ValueError(f'Gap or overlap at file offset {cursor:#x}: next span starts at {address:#x}')
        result.extend(payload)
        cursor += len(payload)
    if cursor != start + size:
        raise ValueError(f'Object image size differs at file offset {cursor:#x}')
    return result


def checked_slice(payload, row, hash_field):
    offset = row.get('binary_offset', 0)
    value = payload[offset:offset + row['bytes']]
    hashed = payload if 'loaded_bytes' in row else value
    if (len(value) != row['bytes']
            or len(hashed) != row.get('loaded_bytes', row['bytes'])
            or digest(hashed) != row[hash_field]):
        raise ValueError(f'Verified span changed at file offset {row["raw_offset"]}')
    return value


def remaining_slices(address, payload, ranges):
    """Yield the portions of a verified span outside replacement ranges."""
    cursor = address
    end = address + len(payload)
    for start, stop in sorted(ranges):
        if stop <= cursor or start >= end:
            continue
        if start > cursor:
            yield cursor, payload[cursor-address:start-address]
        cursor = min(end, max(cursor, stop))
    if cursor < end:
        yield cursor, payload[cursor-address:]


def code_images(objects, binaries, *, exclude_offsets=(), exclude_ranges=()):
    """Select source owners before reading objects, including whole-unit alternatives."""
    read_blob = lru_cache(maxsize=None)(lambda path: path.read_bytes())
    for row in read_inventory('matching-assembly'):
        if int(row['raw_offset'], 16) in exclude_offsets:
            continue
        address = int(row['raw_offset'], 16)
        payload = checked_slice(read_blob(binaries / row['binary']), row, 'sha256')
        yield from remaining_slices(address, payload, exclude_ranges)
    groups = switch_groups()
    bound_groups = {}
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    for row in read_inventory('matching-routines'):
        address = int(row['raw_offset'], 16)
        name = row['object']
        if address in exclude_offsets:
            continue
        if any(address < stop and address + row['bytes'] > start
               for start, stop in exclude_ranges):
            raise ValueError(f'Runtime replacement overlaps a C owner at {address:#x}')
        blob = read_blob(objects / name)
        if row.get('kind') == 'compiler-placed PCM dispatch':
            from pcm_byte_layout import bind_pcm_dispatch
            payload, _ = bind_pcm_dispatch(name, blob)
            if len(payload) != row['bytes'] or digest(payload) != row['sha256']:
                raise ValueError('Verified PCM dispatch table changed')
            yield address, payload
            continue
        if row.get('kind') == 'compiler-placed x87 dispatch' and name == 'fpudisp.obj':
            from bind_x87_dispatch import bind_x87_dispatch
            code, _ = bind_x87_dispatch(blob)
            start = row['table_offset']
            payload = code[start:start+row['bytes']]
            if len(payload) != row['bytes'] or digest(payload) != row['sha256']:
                raise ValueError('Verified x87 dispatch table changed')
            yield address, payload
            continue
        if row.get('kind') == 'compiler-generated jump table' and name == 'stdrows.obj':
            from bind_banked_graphics import BASE, bind_context
            if address != BASE + 0x25600 or row['bytes'] != 24:
                raise ValueError('Banked graphics table placement differs')
            payload = bind_context(blob)[0][:24]
            if digest(payload) != row['sha256']:
                raise ValueError('Banked graphics table digest differs')
            yield address, payload
            continue
        if 'object_code_segment' in row:
            # Watcom OMF headers embed compiler timestamps, so the complete
            # object digest is not reproducible across clean CI builds. The
            # selected CODE slice below is pinned independently by sha256;
            # that is the payload actually inserted into the executable.
            segments, _ = read_object(blob)
            segment_index = row['object_code_segment']
            start = row['object_code_offset']
            if (type(segment_index) is not int or not 0 <= segment_index < len(segments)
                    or segments[segment_index] is None
                    or segments[segment_index]['cls'].upper() != 'CODE'):
                raise ValueError(f'Expected a CODE segment in {name}')
            if type(start) is not int or start < 0 or start+row['bytes'] > len(segments[segment_index]['data']):
                raise ValueError(f'CODE slice is outside {name} at {address:#x}')
            payload = bytes(segments[segment_index]['data'][start:start+row['bytes']])
            if len(payload) != row['bytes'] or digest(payload) != row['sha256']:
                raise ValueError(f'Verified CODE slice changed in {name} at {address:#x}')
            yield address, payload
            continue
        group = groups.get(name)
        # One object may supply a generated table and separately placed leaves.
        # Route only spans inside the registered contiguous group through it.
        if (group is not None and group[1] + 0x25600 <= address
                and address + row['bytes'] <= group[1] + 0x25600 + group[2]):
            binder, base, *_ = group
            if name not in bound_groups:
                bound_groups[name] = binder(blob)[0]
            code = bound_groups[name]
            local = address - CODE_RAW - (base - 0x10000)
            payload = code[local:local + row['bytes']]
        else:
            payload, _ = bind(blob, row['symbol'], address - 0x25600, {})
        if len(payload) != row['bytes'] or digest(payload) != row['sha256']:
            raise ValueError(f'Verified CODE span differs in {name} at {address:#x}')
        yield address, payload


def data_images(objects, binaries, library):
    from verify_initialized_suite import section_verifiers
    modules = {name + '.obj': owner for name, owner in section_verifiers().items()}
    network = {name: offset for name, offset, _, _ in SCALARS}
    for row in read_inventory('matching-initialized'):
        if 'binary' in row:
            payload = checked_slice((binaries / row['binary']).read_bytes(), row, 'payload_sha256')
        else:
            name = row['object']
            blob = (objects / name).read_bytes()
            from graphics_device_data import TABLES, bind_table
            # Graphics tables are verified by their decoded DATA and callback
            # fixups below. Watcom can vary unrelated OMF metadata by host.
            if name not in TABLES:
                from omf_identity import content_digest
                if content_digest(blob) != row['object_content_sha256']:
                    raise ValueError(f'Verified object content changed: {name}')
            if name == 'dosdesc.obj':
                from bind_dos_descriptor_defaults import bind_descriptor_defaults
                payload, targets = bind_descriptor_defaults(blob)
                if len(targets) != row['le_targets'] or digest(payload) != row['payload_sha256']:
                    raise ValueError('Verified descriptor defaults changed')
            elif name in modules:
                verifier = modules[name]
                kind, offset, payload, targets, _ = verifier.sections(name[:-4], blob)[row['object_segment']]
                if (kind != row['kind'] or offset != int(row['ds_offset'], 16)
                        or len(targets) != row['le_targets'] or digest(payload) != row['payload_sha256']):
                    raise ValueError(f'Verified module data changed: {name}')
            elif name == 'keyunit.obj':
                from verify_key_bindings import sections
                anchor, payload, targets = sections(blob)[row['object_segment']]
                if (DATA_OFFSETS[anchor] != int(row['ds_offset'], 16)
                        or len(targets) != row['le_targets'] or digest(payload) != row['payload_sha256']):
                    raise ValueError('Verified keyboard menu data changed')
            elif 'object_data_offset' in row:
                segments, _ = read_object(blob)
                data, = (bytes(s['data']) for s in segments[1:] if s['cls'] == 'DATA' and s['data'])
                offset = row['object_data_offset']
                if type(offset) is not int or offset < 0 or offset + row['bytes'] > len(data):
                    raise ValueError('Initialized DATA slice outside object')
                payload = data[offset:offset + row['bytes']]
                if digest(payload) != row['payload_sha256']:
                    raise ValueError('Verified DATA slice changed')
            elif name == 'crtinitr.obj':
                from bind_crt_records import bind_crt_records
                records = bind_crt_records(blob)
                if digest(records) != row['payload_sha256'] or records[row['bytes']:] != b'\0':
                    raise ValueError('Verified CRT records changed')
                payload = records[:row['bytes']]
            elif name in TABLES:
                payload, targets = bind_table(name, blob)
                if len(targets) != row['le_targets'] or digest(payload) != row['payload_sha256']:
                    raise ValueError(f'Verified graphics callback DATA changed: {name}')
            elif name == 'cacheunt.obj':
                segments, _, chosen = verify_unit_layout(blob)
                payload = bytes(segments[chosen[row['kind'].split()[-1]]]['data'])
            elif name == 'netdefs.obj':
                offset = network[row['symbol']]
                payload = verify_object(blob)[offset:offset + row['bytes']]
            else:
                fills = ('framedat.obj', 'termdata.obj', 'cfgdata.obj', 'actstate.obj', 'sprdefs.obj')
                scalar_size = row['bytes'] if name in fills else None
                segments, _ = read_object(blob, scalar_size=scalar_size)
                payload, = (bytes(s['data']) for s in segments[1:]
                             if s['cls'] == 'DATA' and s['data'])
                if 'payload_sha256' in row and digest(payload) != row['payload_sha256']:
                    raise ValueError(f'Verified DATA payload changed: {name}')
        if len(payload) != row['bytes']:
            raise ValueError(f'Verified DATA span size differs at {row["raw_offset"]}')
        yield int(row['raw_offset'], 16), payload
    for _, _, ds, payload, _ in load_fonts(library):
        yield DATA_RAW + ds, payload


def add_code_option(parser):
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--precompiled-code', action='store_true',
                         help='Compare against the former build using selected Watcom library CODE.')
    options.add_argument('--no-precompiled-code', dest='precompiled_code', action='store_false',
                         help='Require source CODE (default). GRAPH.LIB still supplies font DATA.')
    parser.set_defaults(precompiled_code=None)


def build(objects, binaries, library, runtime_library=None, vendor_libraries=None, *, precompiled_code=None):
    # Passing an explicit historical archive still requests its comparison.
    archives = runtime_library is not None or bool(vendor_libraries)
    if precompiled_code is None:
        precompiled_code = archives or DEFAULT_PRECOMPILED_CODE
    if not precompiled_code:
        if archives:
            raise ValueError('Cannot select library CODE with --no-precompiled-code')
        code = code_images(objects, binaries)
    else:
        # The optional older CRT replaces the bundled CRT selections.
        directory = ROOT / 'tools/inputs/watcom/lib386/dos'
        vendor_libraries = {**(vendor_libraries or {}), 'graphics105': library,
                            'emu387': (directory / 'EMU387.LIB').read_bytes()}
        if runtime_library is None:
            vendor_libraries['clib105'] = (directory / 'CLIB3R.LIB').read_bytes()
        from historical_crt import bind_members, inventory, selected_ranges, RAW_BIAS
        import historical_vendor
        members = []
        inventories = []
        if runtime_library is not None:
            members.extend(bind_members(runtime_library))
            inventories.extend(inventory())
        for kind, library_bytes in sorted(vendor_libraries.items()):
            members.extend(historical_vendor.bind_members(kind, library_bytes))
            inventories.extend(historical_vendor.inventory(kind))
        assembly = read_inventory('matching-assembly')
        ranges = []
        for member in inventories:
            start = member['address'] + RAW_BIAS
            end = start + member['size']
            owners = sorted([int(r['raw_offset'], 16), r['bytes']] for r in assembly
                            if int(r['raw_offset'], 16) < end
                            and int(r['raw_offset'], 16) + r['bytes'] > start)
            if owners != member['owners']:
                raise ValueError(f"Runtime source ownership changed: {member['name']}")
            for offset, size in selected_ranges(member):
                first, last = start + offset, start + offset + size
                covered = sum(max(0, min(last, pos + length) - max(first, pos))
                              for pos, length in owners)
                if covered != size or any(first < stop and last > begin for begin, stop in ranges):
                    raise ValueError(f"Invalid runtime ownership: {member['name']}")
                ranges.append((first, last))
        code = (*code_images(objects, binaries, exclude_ranges=ranges), *members)
    return (place(code, CODE_RAW, CODE_SIZE),
            place(data_images(objects, binaries, library), DATA_RAW, DATA_SIZE))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('objects', type=Path)
    parser.add_argument('binaries', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--graph-library', type=Path, default=ROOT / GRAPH_LIBRARY)
    add_code_option(parser)
    args = parser.parse_args()
    code, data = build(args.objects, args.binaries, args.graph_library.read_bytes(),
                       precompiled_code=args.precompiled_code)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'code.bin').write_bytes(code)
    (args.output / 'data.bin').write_bytes(data)
    print(f'CODE: {len(code)} bytes, SHA-256 {digest(code)}')
    print(f'DATA: {len(data)} bytes, SHA-256 {digest(data)}')
