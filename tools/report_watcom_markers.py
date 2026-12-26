"""Attribute exact-build C inventory bytes by checked Watcom marker pairs."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

from build_object_images import CODE_RAW, CODE_SIZE
from compare_exe import TARGET_SHA256
from compare_watcom_markers import compare
from verify_c_leaf import (LEAF_CODE_SLICES,
                           leaf_public_name, leaf_code_bounds)
from match_objects import read_code_object as read_object
from le_fixups import read_le_fixups


def error_reason(error):
    if isinstance(error, KeyError):
        return 'Unresolved local branch or symbol'
    if isinstance(error, StopIteration):
        return 'Inventory symbol is not an object public'
    if isinstance(error, FileNotFoundError):
        return 'Missing ordinary or marker object'
    return str(error).split(':', 1)[0].split(' at ', 1)[0]


def verified_switch_tables(inventory, filename, obj):
    table_rows = [row for row in inventory['non_routine_code_spans']
                  if row['object'] == filename and row['kind'] == 'compiler-generated jump table']
    routine_rows = [row for row in inventory['spans'] if row['object'] == filename]
    import actor_projectile
    import page_presentation
    import sector_panning_layout
    import menu_renderer
    import frame_layout
    for layout in (actor_projectile, page_presentation, sector_panning_layout, menu_renderer, frame_layout):
        if filename in {name + '.obj' for name in layout.PUBLICS}:
            from switch_context import check_tables
            return check_tables(obj, layout, filename, routine_rows, table_rows)
    if filename == 'stdrows.obj':
        from bind_banked_graphics import verified_context_tables
        return verified_context_tables(obj, routine_rows, table_rows)
    if any(leaf_public_name(row['symbol']) == 'setgamemode_dispatch_context_' for row in routine_rows):
        from bind_setgamemode_dispatch import verified_context_tables
        return verified_context_tables(obj, routine_rows, table_rows)
    if not table_rows:
        if any(row['symbol'] == 'setgamemode_display_reset_' for row in routine_rows):
            from bind_setgamemode_display import verified_context_tables
            return verified_context_tables(obj, routine_rows)
        from restoration_registry import section_binders
        registered=section_binders()
        contexts={leaf_public_name(row['symbol']) for row in routine_rows}
        selected=contexts.intersection(registered)
        if selected:
            modules={registered[context] for context in selected}
            if len(modules)!=1 or contexts!=selected:
                raise ValueError('Mixed selected switch contexts in attribution')
            from importlib import import_module
            module = import_module(modules.pop())
            if filename in {'pentry.obj', 'pprefix.obj', 'pgeom.obj', 'pgfields.obj', 'pptail.obj'}:
                # The full comparison fixtures still check all original sections.
                # Marker rows must cover precisely the subset used by the link.
                from player_motion_context import verified_context_tables
                from verify_c_leaf import CONTROL_LEAVES
                placed = tuple(section for section in module.SECTIONS
                               if section[0] not in CONTROL_LEAVES)
                return verified_context_tables(obj, routine_rows, sections=placed,
                                               bind=module.bind_section)
            return module.verified_context_tables(obj, routine_rows)
        return ()
    segments, public_rows = read_object(obj)
    by_name = {name: (seg, offset) for seg, offset, name in public_rows}
    placement = {(by_name[row['symbol']][0], int(row['raw_offset'], 16) - by_name[row['symbol']][1])
                 for row in routine_rows}
    if len(placement) != 1:
        raise ValueError('Switch tables lack a single verified code-section placement')
    segment, base = placement.pop()
    if not segment or segments[segment]['cls'] != 'CODE':
        raise ValueError('Switch tables do not belong to a CODE section')
    keys = {int(row['raw_offset'], 16) + row['bytes']: row['bytes']
            for row in inventory['non_routine_code_spans']
            if row['object'] == filename and row['kind'] == 'compiler-generated switch keys'}
    result = []
    for row in table_rows:
        address = int(row['raw_offset'], 16)
        extent = (segment, address - base, row['bytes'])
        result.append(extent + (keys.pop(address),) if address in keys else extent)
    if keys:
        raise ValueError('Switch keys must immediately precede their table')
    if filename == 'menuunit.obj':
        # The private renderer determines distances between shared returns.
        # Its table is needed to walk the marked object, but mnswitch owns
        # the linked table and the six renderer passes own the instructions.
        import bind_menus as menus
        menus.bind(obj)
        if (segment != 1 or base != menus.UNIT + 0x25600
                or sorted(result) != [(1, menus.PREFIX + start, size)
                                     for start, size, _, _ in menus.TABLES if size]):
            raise ValueError('Menu switch placements differ from the complete context')
        result.insert(0, (1, menus.ROW_TABLE, 28))
    return tuple(result)


# Splitting a marked helper requires guarded full objects and exact slices.
PARTIAL_INLINE_CONTEXTS = frozenset({'nextpage_', 'hitscan_', 'map_view_', 'dorotatesprite_', 'tagcode_',
                                       'render_world_sprite_', 'clippoly_', 'draw2dscreen_'})


# These runtime objects reuse only part of an inline helper. Require exact
# code and relocation records for the enclosing public and recheck each
# placement before intersecting instruction-aligned invocation ranges.
RUNTIME_PARTIALS = frozenset({'select_heap_free_cursor_', 'sbrk_', 'close_descriptor_',
                              'draw_pattern_whole_', 'prepare_pattern_tail_'})
# The complete small-model object is guarded by a digest covering
# the OMF records and is independently bound at the nine original entries.
GROWNEAR_PARTIALS = frozenset({'__FreeDPMIBlocks_', '__ReAllocDPMIBlock_', 'RationalAlloc_'})
PARTIAL_INLINE_CONTEXTS |= RUNTIME_PARTIALS | GROWNEAR_PARTIALS


def runtime_boundaries(original, public, filename, inventory, image, pointers):
    from compare_watcom_markers import decode
    from verify_c_leaf import LEAF_CONTEXT_SHA256, LEAF_CONTEXT_RECORD_SHA256

    if (public not in RUNTIME_PARTIALS or public not in LEAF_CONTEXT_SHA256
            or public not in LEAF_CONTEXT_RECORD_SHA256):
        raise ValueError('Missing complete runtime context guards')
    base = decode(original, public, False)
    placed_public(original, public, filename, inventory, image, pointers, base)
    return frozenset(base.positions)


def checked_slice_boundaries(blob, symbol, image, raw_offset, pointers, *, public_contexts=None):
    public=leaf_public_name(symbol)
    if public not in PARTIAL_INLINE_CONTEXTS or public in RUNTIME_PARTIALS:
        return None
    from verify_c_leaf import (LEAF_CONTEXT_SHA256, LEAF_CONTEXT_FIXUPS,
                              LEAF_CONTEXT_RECORDS, DATA_OFFSETS, FUNCTION_ADDRESSES,
                              bind_leaf_details, verify_leaf_relocations)
    layout = None
    if public in GROWNEAR_PARTIALS:
        from verify_c_leaf import RUNTIME_OBJECTS, CONTROL_LEAVES
        guards = (RUNTIME_OBJECTS, CONTROL_LEAVES)
    elif public == 'draw2dscreen_':
        from verify_c_leaf import LEAF_CONTEXT_RECORD_SHA256
        # The complete public binds at the exact image address. Check every
        # byte and LE field, including all C replacements inside helpers.
        guards = (LEAF_CONTEXT_SHA256, LEAF_CONTEXT_RECORD_SHA256)
    elif public in ('nextpage_', 'hitscan_', 'map_view_', 'dorotatesprite_', 'tagcode_', 'render_world_sprite_', 'clippoly_'):
        from verify_c_leaf import LEAF_CONTEXT_RECORD_SHA256, LEAF_SWITCH_PREFIXES
        guards = (LEAF_CONTEXT_SHA256, LEAF_CONTEXT_RECORD_SHA256)
        if public == 'nextpage_':
            import page_presentation as layout
            guards += (LEAF_SWITCH_PREFIXES,)
        elif public == 'dorotatesprite_':
            import rotation_layout as layout
        elif public == 'render_world_sprite_':
            import world_sprite_layout as layout
        elif public == 'clippoly_':
            import clip_polygon_layout as layout
        elif public == 'tagcode_':
            import board_update_layout as layout
        elif public == 'map_view_':
            import map_view_layout as layout
        else:
            import hitscan_layout as layout
    else:
        guards = (LEAF_CONTEXT_SHA256, LEAF_CONTEXT_FIXUPS, LEAF_CONTEXT_RECORDS)
    if not all(public in guard for guard in guards):
        raise ValueError('Complete context guards required for partial inline attribution')
    address = layout.ENTRY if layout else FUNCTION_ADDRESSES[public]
    # Within this report every slice of the same public shares the same
    # full context. The actual placement and its bindings remain independent.
    context = (blob, public, address)
    if layout and public_contexts is not None and context in public_contexts:
        code, placements = public_contexts[context]
    else:
        codes = {}
        code, refs = bind_leaf_details(blob, public, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES, code_bindings=codes)
        if layout:
            placements = frozenset(layout.placements())
            if public_contexts is not None:
                public_contexts[context] = bytes(code), placements
    start, end = leaf_code_bounds(symbol, len(code))
    if layout:
        # Bind the exact placement as well as the pinned public. A partial
        # helper can only reuse instructions unchanged in the final image.
        key = (symbol, layout.OWNER, raw_offset - layout.ENTRY - 0x25600, start, end - start)
        if key not in placements:
            raise ValueError('Unknown partial inline placement')
        placed_at = raw_offset - 0x25600
        local = {}
        part, fields = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=placed_at,
                                         functions=FUNCTION_ADDRESSES, code_bindings=local)
        if part != code[start:end] or image[raw_offset:raw_offset+len(part)] != part:
            raise ValueError('Inline slice differs from its compiler context or image')
        verify_leaf_relocations(part, fields, pointers, placed_at, code_bindings=local)
    else:
        base = raw_offset - start
        if public in GROWNEAR_PARTIALS and (base, len(code)) != CONTROL_LEAVES[public]:
            raise ValueError('Misplaced near-heap compiler context')
        if base < 0 or image[base:base+len(code)] != code:
            raise ValueError('Entire compiler context differs from image')
        verify_leaf_relocations(code, refs, pointers, address, code_bindings=codes)
    return instruction_boundaries(code)


@lru_cache(maxsize=4)
def instruction_boundaries(code):
    # Hundreds of individually verified slices can share a full public.
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    instructions = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, 0))
    if sum(size for _, size, _, _ in instructions) != len(code):
        raise ValueError('Compiler context has an incomplete instruction stream')
    return frozenset(pc for pc, _, _, _ in instructions) | {len(code)}


def placed_measurement(symbol, length, measurement, invocation_ranges=None, *, instruction_boundaries=None):
    size, inline, ranges, widths, invocations = measurement
    start, end = leaf_code_bounds(symbol, size)
    if end - start != length:
        raise ValueError('Inventory extent does not match object public span')
    if symbol in LEAF_CODE_SLICES:
        invocation_ranges = invocation_ranges or []
        if (len(invocation_ranges) != invocations
                or sum(b - a for a, b in invocation_ranges) != inline
                or any(not 0 <= a < b <= size for a, b in invocation_ranges)):
            raise ValueError('Cannot attribute inline invocations in a sliced public')
        if leaf_public_name(symbol) in PARTIAL_INLINE_CONTEXTS and instruction_boundaries is not None:
            if start not in instruction_boundaries or end not in instruction_boundaries:
                raise ValueError('Partial inline slice must use instruction boundaries')
            if any(not 0<=a<b<=size for a,b in ranges):
                raise ValueError('Inline marker ownership differs from invocations')
            covered={i for a,b in ranges for i in range(a,b)}
            invoked={i for a,b in invocation_ranges for i in range(a,b)}
            if (sum(b-a for a,b in ranges)!=inline or len(covered)!=inline
                    or len(invoked)!=inline or covered!=invoked):
                raise ValueError('Inline marker ownership differs from invocations')
        selected = [(a, b) for a, b in invocation_ranges if a < end and b > start]
        if any(a < start or b > end for a, b in selected):
            if (leaf_public_name(symbol) not in PARTIAL_INLINE_CONTEXTS or instruction_boundaries is None):
                raise ValueError('An inline invocation crosses a selected slice boundary')
            if (start not in instruction_boundaries or end not in instruction_boundaries
                    or any(a not in instruction_boundaries or b not in instruction_boundaries for a,b in selected)):
                raise ValueError('Partial inline slice must use instruction boundaries')
            selected=[(max(a,start),min(b,end)) for a,b in selected]
        placed = [(max(a, start) - start, min(b, end) - start)
                  for a, b in ranges if a < end and b > start]
        inline_bytes = sum(b - a for a, b in placed)
        if inline_bytes != sum(b - a for a, b in selected):
            raise ValueError('Inline byte coverage differs from selected invocations')
        return (length, inline_bytes, placed,
                [(site - start, *details) for site, *details in widths if start <= site < end],
                len(selected))
    if (any(not 0 <= a < b <= size for a, b in ranges)
            or any(not 0 <= site < size for site, *_ in widths)):
        raise ValueError('Marker or changed branch outside the compiler public')
    return measurement


# Diagnostic objects never run. A literal short jump can skip over a
# different object or C slice in the linked image. Show that its unchanged
# bytes reach an instruction in a verified placement before counting it.
LINKED_BRANCH_PUBLICS = frozenset({
    'estimate_heap_scan_', 'find_free_insert_position_',
    'inspect_released_block_', 'merge_next_free_block_', 'merge_previous_free_block_',
    'prepare_heap_split_', 'round_allocation_size_', 'scan_heap_free_block_',
    'scan_physical_free_blocks_', 'select_heap_free_cursor_', 'split_heap_block_',
    'expand_check_limit_', 'expand_return_zero_', 'expand_separate_heap_',
    'scan_two_planes_left_', 'scan_two_planes_right_',
    'select_dos_translation_',
})


def checked_destination(target, owners, image):
    """Require a registered instruction start, including inside a shared tail."""
    from verify_c_leaf import LEAVES
    from verify_assembly_suite import ROUTINES

    matches = [row for row in owners
               if 0 <= target - int(row['raw_offset'], 16) < row['bytes']]
    if len(matches) != 1:
        raise ValueError('Missing or ambiguous linked branch target')
    row, = matches
    raw, size, name = int(row['raw_offset'], 16), row['bytes'], row['symbol']
    if 'object' in row:
        valid = LEAVES.get(name) == (raw, size)
    else:
        valid = any((symbol, address, length) == (name, raw - 0x25600, size)
                    for symbol, _, _, address, length, *_ in ROUTINES)
    code = image[raw:raw + size]
    if (not valid or raw < CODE_RAW or raw + size > CODE_RAW + CODE_SIZE
            or int(row['loaded_address'], 16) != raw - 0x25600 or len(code) != size
            or sha256(code).hexdigest() != row['sha256']
            or target - raw not in instruction_boundaries(code)):
        raise ValueError('Unverified linked branch target')


def placed_public(original, public, filename, inventory, image, pointers, base):
    """Rebind all registered portions of this ordinary object at their real addresses."""
    from verify_c_leaf import (LEAVES, DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
                               verify_leaf_relocations)
    from verify_c_suite import OBJECT_NAMES

    rows = [r for r in inventory['spans'] if leaf_public_name(r['symbol']) == public]
    expected = {s for s in LEAVES if leaf_public_name(s) == public}
    if not expected or len(rows) != len(expected) or {r['symbol'] for r in rows} != expected:
        raise ValueError('Incomplete linked branch placements')
    size = max(base.positions)
    parts = []
    for row in rows:
        symbol = row['symbol']
        raw, length = LEAVES[symbol]
        start, end = leaf_code_bounds(symbol, size)
        address = raw - 0x25600
        if (row['object'] != filename or OBJECT_NAMES[symbol] + '.obj' != filename
                or raw != int(row['raw_offset'], 16) or address != int(row['loaded_address'], 16)
                or row['bytes'] != length or length != end - start or start not in base.positions
                or end not in base.positions or row['object_sha256'] != sha256(original).hexdigest()):
            raise ValueError('Linked branch placement differs')
        codes = {}
        part, fields = bind_leaf_details(original, symbol, DATA_OFFSETS, address=address,
                                         functions=FUNCTION_ADDRESSES, code_bindings=codes)
        if (part != image[raw:raw + length] or len(part) != length
                or sha256(part).hexdigest() != row['sha256']):
            raise ValueError('Linked branch bytes differ')
        verify_leaf_relocations(part, fields, pointers, address, code_bindings=codes)
        parts.append((start, end, raw))

    return parts


def linked_branches(original, marked, public, filename, inventory, assembly, image, pointers):
    """Check all related placements before reusing a public's marker measurement."""
    from compare_watcom_markers import decode, direct_branch
    base, probe = decode(original, public, False), decode(marked, public, True)
    if len(base.instructions) != len(probe.instructions):
        raise ValueError('Linked branch instruction count changed')
    size = max(base.positions)
    owners = inventory['spans'] + assembly['spans']
    parts = placed_public(original, public, filename, inventory, image, pointers, base)
    literals, handoff = {}, {}
    for i, insn in enumerate(base.instructions):
        if (i in base.references or not direct_branch(insn) or insn.size != 2
                or not (0x70 <= insn.bytes[0] <= 0x7f or insn.bytes[0] == 0xeb)):
            continue
        pos = insn.address
        if not probe.inline[i] and insn.operands[0].imm != size:
            continue
        sites = [raw + pos - start for start, end, raw in parts if start <= pos < end]
        if not sites:
            continue
        for site in sites:
            if image[site:site + 2] != insn.bytes:
                raise ValueError('Linked short jump encoding differs')
            destination = site + 2 + int.from_bytes(insn.bytes[1:], 'little', signed=True)
            checked_destination(destination, owners, image)
        if probe.inline[i]:
            literals[pos] = bytes(insn.bytes)
        elif len(parts) == 1 and parts[0][:2] == (0, size):
            handoff['linked_end'] = size
    if literals:
        handoff['linked_literals'] = literals
    return handoff


# These planar callbacks start one byte into their compiler publics. The
# preceding byte gives the size copied by the graphics fragment builder.
PLANAR_STEPS = {
    'step_planar_right_': ('rol', 'sbb', 0x81),
    'step_planar_left_': ('ror', 'adc', 0x82),
}


def measure_planar_step(ordinary, marked, symbol, image, raw, pointers):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from compare_watcom_markers import object_metadata
    from verify_c_leaf import LEAVES, verify_leaf_relocations

    def body(blob):
        segments, publics, fixups, _ = object_metadata(blob)
        (segment, start), = [(s, pos) for s, pos, key in publics if key == symbol]
        code = segments[segment]
        stop = min((pos for s, pos, _ in publics if s == segment and pos > start),
                   default=len(code['data']))
        if (code['cls'] != 'CODE' or any(f.segment == segment and f.offset < stop
                                        and f.offset + f.width > start for f in fixups)):
            raise ValueError('Unexpected planar fragment layout or fixup')
        return bytes(code['data'][start:stop])

    op, carry, end = PLANAR_STEPS[symbol]
    code = body(ordinary)
    address = raw - 0x25600
    if (LEAVES[symbol] != (raw, 7) or len(code) != 7 or image[raw:raw + 7] != code
            or code[0] != len(code) - 2 or code[-1:] != b'\xc3'
            or not any(site >= 0x80000 and target == address + 1 for site, target in pointers.items())):
        raise ValueError('Planar callback lacks a verified length, entry or return')
    verify_leaf_relocations(code, {}, pointers, address)
    instructions = [(m, s) for _, _, m, s in Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code[1:], 0)]
    if instructions != [(op, 'ch, 1'), (carry, 'edi, 0'), ('ret', '')]:
        raise ValueError('Planar callback instruction sequence differs')
    diagnostic = body(marked)
    if not any(diagnostic == b'\xf1' + code[:-1] + closing + code[-1:]
               for closing in (b'\xf4', bytes((0xcd, end)))):
        raise ValueError('Planar callback marker bytes differ')
    # The literal length belongs to the inline stream. Only RET is native.
    return len(code), len(code) - 1, [(0, len(code) - 1)], [], 1


def verified_assembly_entries(inventory, image):
    entries = set()
    for row in inventory['spans']:
        offset = int(row['raw_offset'], 16)
        size = row['bytes']
        if (row.get('public_entry') is not None and row['public_entry'] == row.get('loaded_address')
                and int(row['loaded_address'], 16) == offset - 0x25600
                and 0 < size <= len(image) - offset and offset >= CODE_RAW
                and sha256(image[offset:offset + size]).hexdigest() == row['sha256']):
            entries.add(offset)
    return entries


class ComparisonCache:
    """Reuse comparisons only. Always recheck actual placements and linked handoffs."""
    def __init__(self, build):
        from development_cache import fingerprint, read_record
        from restoration_build import digest, TOOLS
        import capstone
        import sys
        self.path = build / 'marker-comparisons.json'
        self.version = fingerprint([sys.version, capstone.cs_version(), capstone.__version__,
                                    {p.name: digest(p) for p in TOOLS.glob('*.py')},
                                    {p.name: digest(p) for p in (TOOLS / 'data').glob('*.json')}])
        self.old = read_record(self.path)
        self.rows = {}
        self.hits = 0

    def measure(self, original, marked, public, tables, handoff):
        from development_cache import fingerprint
        key = fingerprint([self.version, sha256(original).hexdigest(),
                           sha256(marked).hexdigest(), public, tables, handoff])
        row = self.old.get(key)
        if isinstance(row, dict) and row.get('digest') == fingerprint([key, row.get('data')]):
            self.hits += 1
            self.rows[key] = row
            # JSON arrays lose tuple identity. Mode X checks these ranges
            # against the exact (start, end) pairs decoded from the object.
            result, invocations = row['data']
            return result, [tuple(span) for span in invocations]
        invocations = []
        result = compare(original, marked, public, tables, invocation_ranges=invocations, **handoff)
        data = [result, invocations]
        self.rows[key] = dict(data=data, digest=fingerprint([key, data]))
        return data

    def save(self):
        from restoration_build import write_json
        write_json(self.path, self.rows)
        print(f'Marker comparisons reused: {self.hits} of {len(self.rows)}')


def report(build, marker_dir, retry_dir=None, *, incremental=False):
    cache = ComparisonCache(build) if incremental else None
    inventory_file = build / 'c.json'
    inventory = json.loads(inventory_file.read_text(encoding='utf-8'))
    image = (build / 'FATE.EXE').read_bytes()
    image_digest = sha256(image).hexdigest()
    context_pointers = None
    for directory in (marker_dir, retry_dir):
        if directory and (directory / 'done.txt').read_text(encoding='ascii').strip() != 'DONE':
            raise ValueError(f'Marker compilation did not complete in {directory}')
    if image_digest != TARGET_SHA256 or image_digest != inventory['target_sha256']:
        raise ValueError('Inventory executable hash differs')
    assembly = json.loads((build / 'assembly.json').read_text(encoding='utf-8'))
    if assembly['target_sha256'] != image_digest:
        raise ValueError('Assembly inventory executable hash differs')
    assembly_entries = verified_assembly_entries(assembly, image)
    input_spans = inventory['spans'] + inventory['non_routine_code_spans']
    if sum(row['bytes'] for row in input_spans) != inventory['unique_code_bytes']:
        raise ValueError('Inventory span total differs')

    files = {}
    marked_files = {}
    by_object = defaultdict(lambda: {'spans': [], 'non_routine_code_spans': []})
    for kind in ('spans', 'non_routine_code_spans'):
        for entry in inventory[kind]:
            by_object[entry['object']][kind].append(entry)
    table_contexts = {}
    public_measurements = {}
    public_contexts = {}
    runtime_checked = {}
    result = []
    spans = []
    errors = defaultdict(lambda: {'routines': 0, 'bytes': 0})
    totals = Counter()
    for row in input_spans:
        offset = int(row['raw_offset'], 16)
        length = row['bytes']
        exe_span = image[offset:offset + length]
        if len(exe_span) != length or sha256(exe_span).hexdigest() != row['sha256']:
            raise ValueError(f'Inventory executable span differs at {offset:#x}')
        spans.append((offset, offset + length))
        filename = row['object']
        seen_digest, original = files.get(filename, (None, None))
        if original is None:
            original = (build / filename).read_bytes()
            seen_digest = sha256(original).hexdigest()
            files[filename] = seen_digest, original
        if seen_digest != row['object_sha256']:
            raise ValueError(f'Inventory ordinary object digest differs: {filename}')
        if 'symbol' not in row:
            totals['non_routine_code_bytes'] += length
            continue
        symbol = row['symbol']
        identity = {'symbol': symbol, 'object': filename, 'raw_offset': row['raw_offset'], 'bytes': length}
        def measure(directory):
            nonlocal context_pointers
            path = directory / filename
            # Recheck the diagnostic on every placement, even on a public cache hit.
            try:
                log = path.with_suffix('.log').read_text(encoding='ascii', errors='replace')
            except FileNotFoundError as exc:
                raise ValueError('No diagnostic compiler log') from exc
            if re.search(r'\bError!', log) or not re.search(r',\s*0 errors', log):
                detail = next((line.strip() for line in log.splitlines() if 'Error!' in line), log[:120])
                raise ValueError('Diagnostic compile failed: '+detail)
            if path not in marked_files:
                marked_files[path] = path.read_bytes()
            # Inputs are immutable report-local snapshots. Cache successful
            # full-public checks only; per-placement checks still run below.
            if filename not in table_contexts:
                table_contexts[filename] = verified_switch_tables(by_object[filename], filename, original)
            public = leaf_public_name(symbol)
            if public in PLANAR_STEPS:
                if symbol != public or length != 7 or table_contexts[filename]:
                    raise ValueError('Unexpected planar step span')
                if context_pointers is None:
                    context_pointers = read_le_fixups(image)['pointers']
                return measure_planar_step(original, marked_files[path], public, image,
                                           offset, context_pointers)
            handoff = {}
            if filename == 'stdrows.obj':
                handoff['target_frame'] = True
            if public == symbol and offset + length in assembly_entries:
                handoff['linked_end'] = length
            key = (filename, path, public, handoff.get('linked_end'))
            if key not in public_measurements:
                if public in LINKED_BRANCH_PUBLICS:
                    if table_contexts[filename]:
                        raise ValueError('Unexpected switch context for linked short jump')
                    if context_pointers is None:
                        context_pointers = read_le_fixups(image)['pointers']
                    handoff.update(linked_branches(
                        original, marked_files[path], public, filename,
                        inventory, assembly, image, context_pointers))
                args = original, marked_files[path], public, table_contexts[filename]
                if cache is not None and not handoff and not table_contexts[filename]:
                    public_measurements[key] = cache.measure(*args, handoff)
                else:
                    invocation_ranges = []
                    measured = compare(*args, invocation_ranges=invocation_ranges, **handoff)
                    public_measurements[key] = measured, invocation_ranges
            measurement, invocation_ranges = public_measurements[key]
            if symbol == 'setxmode_':
                from measure_port_markers import verify_mode_x
                verify_mode_x(original, invocation_ranges)
            boundaries=None
            if leaf_public_name(symbol) in PARTIAL_INLINE_CONTEXTS:
                if context_pointers is None:
                    context_pointers=read_le_fixups(image)['pointers']
                if public in RUNTIME_PARTIALS:
                    context = (filename, public)
                    if context not in runtime_checked:
                        runtime_checked[context] = runtime_boundaries(
                            original, public, filename, inventory, image, context_pointers)
                    boundaries = runtime_checked[context]
                else:
                    boundaries = checked_slice_boundaries(original, symbol, image, offset, context_pointers,
                                                          public_contexts=public_contexts)
            return placed_measurement(symbol, length, measurement, invocation_ranges,
                                      instruction_boundaries=boundaries)

        exceptions = (ValueError, KeyError, StopIteration, OSError)
        try:
            try:
                measurement = measure(marker_dir)
            except exceptions as primary:
                if not retry_dir or not (retry_dir / filename).is_file():
                    raise
                try:
                    measurement = measure(retry_dir)
                except exceptions as retry_failure:
                    raise primary from retry_failure
        except exceptions as error:
            reason = error_reason(error)
            result.append(identity | {'status': 'unknown', 'reason': reason, 'detail': str(error)})
            errors[reason]['routines'] += 1
            errors[reason]['bytes'] += length
        else:
            _, inline, inline_ranges, branch_changes, invocations = measurement
            totals['measured_routines'] += 1
            totals['inline_bytes'] += inline
            totals['native_generated_bytes'] += length - inline
            totals['changed_branch_widths'] += len(branch_changes)
            result.append(identity | {
                'status': 'measured', 'inline_bytes': inline, 'native_generated_bytes': length - inline,
                'inline_invocations': invocations, 'inline_offsets': inline_ranges,
                'branch_width_changes': branch_changes,
            })
    spans.sort()
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        raise ValueError('Inventory span overlap')
    totals['unknown_routines'] = sum(row['routines'] for row in errors.values())
    totals['unknown_bytes'] = sum(row['bytes'] for row in errors.values())
    totals['target_routines'] = inventory['routines']
    totals['target_c_code_bytes'] = inventory['unique_code_bytes']
    accounted = sum(totals[k] for k in ('inline_bytes', 'native_generated_bytes',
                                         'unknown_bytes', 'non_routine_code_bytes'))
    if accounted != inventory['unique_code_bytes']:
        raise ValueError('Classified bytes do not sum to verified coverage')
    for row in assembly['spans'] + assembly['non_routine_code_spans']:
        offset, length = int(row['raw_offset'], 16), row['bytes']
        spans.append((offset, offset + length))
    spans.sort()
    if (not spans or spans[0][0] != CODE_RAW or spans[-1][1] != CODE_RAW + CODE_SIZE
            or any(a[1] != b[0] for a, b in zip(spans, spans[1:]))):
        raise ValueError('Inventories do not partition the CODE segment')
    categories = {
        'compiler_generated': totals['native_generated_bytes'],
        'inline_assembly': totals['inline_bytes'],
        'standalone_assembly': assembly['unique_code_bytes'],
        'unattributed': totals['unknown_bytes'] + totals['non_routine_code_bytes'],
    }
    if sum(categories.values()) != CODE_SIZE:
        raise ValueError('Classification does not cover the CODE segment')
    if cache is not None:
        cache.save()
    return {
        'code_segment': {key: {'bytes': count, 'percent': 100 * count / CODE_SIZE}
                         for key, count in categories.items()},
        'target_sha256': image_digest,
        'inventory_sha256': sha256(inventory_file.read_bytes()).hexdigest(),
        'totals': dict(totals),
        'unknown_by_reason': dict(sorted(errors.items(), key=lambda item: -item[1]['bytes'])),
        'routines': result,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('marker_dir', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--retry-marker-dir', type=Path,
                        help='Retry failures with a targeted distinct-end build')
    parser.add_argument('--incremental', action='store_true', help='Reuse unchanged object comparisons locally')
    args = parser.parse_args()
    result = report(args.build, args.marker_dir, args.retry_marker_dir, incremental=args.incremental)
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    # Keep the saved marker evidence independent of the provider selected at link time.
    from code_attribution import default_library_counts, marker_progress
    libraries, _ = default_library_counts(Path(__file__).resolve().parent / 'data')
    display = marker_progress(result['code_segment'], CODE_SIZE, sum(n for _, n in libraries))
    print(json.dumps(display, indent=2))
    for section in ('totals', 'unknown_by_reason'):
        print(json.dumps(result[section], indent=2))
