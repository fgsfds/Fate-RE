"""Bind the melee CODE group, including its compiler-generated jump table.

Only the observed empty-FLAT, 32-bit external or same-CODE-segment fixups are
accepted. This does not patch resolved branches or synthesize original bytes.
"""
from match_objects import read_object
from omf_fixups import read_externals, read_fixups
from verify_c_leaf import flat_frame_groups

BASE, ENTRY, SIZE = 0x10b6f, 0x10b8f, 459
DATA = {'_melee_enabled': 0x7dee6, '_melee_angle': 0x6308c,
        '_melee_horizon': 0x62f8c, '_melee_sector': 0x5acfc,
        '_melee_mode': 0x5ac8f, '_melee_sound_flag': 0x2297,
        '_melee_sprite_mapping': 0x709dc, '_melee_sines': 0x2300a0,
        '_melee_x': 0x5ad9c, '_melee_y': 0x5ad5c, '_melee_z': 0x5ad1c}
FUNCTIONS = {'melee_hitscan_': 0x50f15, 'melee_distance_': 0x4ca38,
             'melee_random_': 0x602d0, 'melee_sound_': 0x34f79,
             'melee_start_sequence_': 0x11fdd}


def bind(blob, loaded=False, base=BASE):
    return bind_switch_group(blob, base=base, loaded=loaded, symbol='melee_trigger_',
                             prefix_size=32, data_targets=DATA, call_targets=FUNCTIONS)


def bind_switch_group(blob, *, base, loaded, symbol, prefix_size, data_targets, call_targets,
                      word_keys=0, external_code=None):
    """Bind a single Watcom function with a leading same-segment switch table."""
    return bind_switch_groups(blob, base=base, loaded=loaded,
                              tables=((0, prefix_size, None, symbol),),
                              word_keys={0: word_keys} if word_keys else {},
                              data_targets=data_targets, call_targets=call_targets,
                              external_code=external_code)


def bind_menu_dispatch(blob, base, parts, data_targets, call_targets):
    """Bind a menu initializer and its routines up to the final dense switch."""
    alignment, table, dialog = parts[-3:]
    if (alignment[2:4] != (None, 'compiler alignment') or alignment[1] != alignment[0] + 1
            or alignment[1] != table[0] or table[1] != dialog[0]
            or table[2:4] != (None, 'compiler-generated jump table')):
        raise ValueError('Unexpected menu table layout')
    entries = [(start, 0, end, name) for start, end, name, _, _ in parts[:-3]]
    entries.append((table[0], dialog[0] - table[0], dialog[1], dialog[2]))
    result = bind_switch_groups(blob, base=base, loaded=False, tables=entries,
                                data_targets=data_targets, call_targets=call_targets)
    if result[0][alignment[0]:alignment[1]] != b'\x90':
        raise ValueError('Expected compiler NOP before the menu switch')
    return result


def bind_switch_groups(blob, *, base, loaded, tables, data_targets, call_targets, word_keys=None,
                       dense_counts=None, external_code=None):
    """Bind adjacent publics. Optional key or dense table counts use the prefix start."""
    segments, publics = read_object(blob)
    if publics != [(1, start + size, symbol) for start, size, _, symbol in tables]:
        raise ValueError('Unexpected switch-group public layout')
    if len(segments) < 2 or not segments[1] or segments[1]['cls'] != 'CODE' or any(len(s['data']) for s in segments[2:]):
        raise ValueError('Unexpected allocated switch-group segments')
    code = bytearray(segments[1]['data'])
    externals, flats = read_externals(blob), flat_frame_groups(blob)
    occupied, data_refs, code_refs, calls = set(), {}, {}, {}
    external_code = external_code or {}
    if external_code.keys() & (data_targets.keys() | call_targets.keys()):
        raise ValueError('Ambiguous external CODE literal')
    literal_refs = {}
    public_entries = {name: entry for _, entry, name in publics}
    for fix in read_fixups(blob):
        if fix.segment != 1 or fix.location != 9 or fix.width != 4 or fix.frame[0] != 1 or fix.frame[1] not in flats:
            raise ValueError('Unsupported switch-group fixup location/frame')
        off = fix.offset
        if off < 0 or off + 4 > len(code) or occupied.intersection(range(off, off + 4)):
            raise ValueError('Invalid/overlapping switch-group fixup')
        occupied.update(range(off, off + 4))
        addend = int.from_bytes(code[off:off + 4], 'little') + fix.displacement
        if fix.target == (0, 1) and not fix.relative:
            if not 0 <= addend < len(code):
                raise ValueError('Switch CODE target outside group')
            value = addend + base - (0 if loaded else 0x10000)
            code_refs[off] = value
        elif fix.target[0] == 2:
            if not 0 < fix.target[1] < len(externals):
                raise ValueError('Invalid switch-group external index')
            name = externals[fix.target[1]]
            if fix.relative:
                if name in public_entries:
                    if off == 0 or code[off - 1] != 0xe8 or addend != 0:
                        raise ValueError('Unexpected same-segment switch-group call')
                    target = base + public_entries[name]
                elif name in call_targets:
                    target = call_targets[name]
                else:
                    raise ValueError('Unbound switch-group call')
                value = addend + target - (base + off + 4)
                calls[off] = target
            elif name in external_code:
                # These constants live outside this group in the original
                # CODE object. Relocating the group must not move them.
                origin, allowed = external_code[name]
                if addend not in allowed:
                    raise ValueError('Unexpected CODE literal addend')
                value = origin + addend + (0x10000 if loaded else 0)
                literal_refs[off] = value
            else:
                if name not in data_targets:
                    raise ValueError('Unbound switch-group DATA')
                # An indexed array access can start before its symbol. A negative
                # addend is stored in the object as an unsigned 32-bit word.
                # Keep the relocation metadata identical to the emitted operand.
                value = (addend + data_targets[name] + (0x80000 if loaded else 0)) & 0xffffffff
                data_refs[off] = value
        else:
            raise ValueError('Unsupported switch-group target method')
        code[off:off + 4] = (value & 0xffffffff).to_bytes(4, 'little')
    pairs = [(start, size, len(code) if end is None else end) for start, size, end, _ in tables]
    if any(start < 0 or size < 0 or size % 4 or not start + size < end <= len(code)
           for start, size, end in pairs):
        raise ValueError('Invalid switch-group table/function extent')
    pairs = [row for row in pairs if row[1]]
    # A sparse switch scans N word keys followed by N + 1 dword targets.
    # The default is slot zero. The scan and the indirect jump each have a
    # CODE fixup, whereas a dense switch only needs the indirect jump.
    word_keys = word_keys or {}
    dense_counts = dense_counts or {}
    if (word_keys.keys() | dense_counts.keys()) - {start for start, _, _ in pairs}:
        raise ValueError('Unknown switch key table')
    layouts = []
    dispatch_targets = {}
    for start, size, end in pairs:
        count = word_keys.get(start, 0)
        jump = start + 2 * count
        if count and (count < 0 or size != 2 * count + 4 * (count + 1)):
            raise ValueError('Invalid switch key count')
        if occupied.intersection(range(start, jump)):
            raise ValueError('Unexpected fixup in switch keys')
        # One public can own several contiguous dense tables. All slots
        # must land in the function after the *entire* table prefix.
        if start in dense_counts:
            lengths = dense_counts[start]
            if (count or not lengths or any(type(n) is not int or n <= 0 for n in lengths)
                    or sum(lengths) * 4 != size):
                raise ValueError('Invalid dense switch table sizes')
            cursor = start
            targets = []
            for slots in lengths:
                targets.append(cursor)
                cursor += 4 * slots
            dispatch_targets[start] = targets
        else:
            dispatch_targets[start] = sorted({start, jump})
        layouts.append((start, jump, start + size, end))
    table_slots = {site for _, jump, entry, _ in layouts for site in range(jump, entry, 4)}
    expected_refs = len(table_slots) + sum(map(len, dispatch_targets.values()))
    if len(code_refs) != expected_refs or table_slots - code_refs.keys():
        raise ValueError('Expected generated table slots and dispatch pointers')
    internal_base = base - (0 if loaded else 0x10000)
    dispatches = code_refs.keys() - table_slots
    for start, jump, entry, end in layouts:
        if any(not internal_base + entry <= code_refs[site] < internal_base + end
               for site in range(jump, entry, 4)):
            raise ValueError('Switch table target is not inside its function')
        targets = sorted(code_refs[site] - internal_base for site in dispatches if entry <= site < end)
        if targets != dispatch_targets[start]:
            raise ValueError('Switch dispatch does not target its table start')
        if start != jump:
            # Distinguish the scan base in EDI from the jump base indexed by ECX.
            for site in dispatches:
                if entry <= site < end:
                    prefix = b'\xbf' if code_refs[site] == internal_base + start else bytes.fromhex('2e ff 24 8d')
                    if code[site - len(prefix):site] != prefix:
                        raise ValueError('Swapped or malformed switch pointers')
    return bytes(code), data_refs, code_refs | literal_refs, calls
