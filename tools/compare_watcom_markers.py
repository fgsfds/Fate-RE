"""Compare diagnostic marker objects with ordinary Watcom leaf objects."""
import argparse
from dataclasses import dataclass
from bisect import bisect_left, bisect_right
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from capstone import (CS_ARCH_X86, CS_MODE_32, CS_GRP_CALL, CS_GRP_JUMP,
                      CS_GRP_BRANCH_RELATIVE, Cs)
from capstone.x86_const import (X86_INS_JMP, X86_OP_IMM, X86_OP_MEM, X86_REG_CS,
                                X86_REG_DS, X86_REG_EBP, X86_REG_ES)

from bind_initialized_data import LOCAL_STRINGS, local_string
from leaf_batch import actor_slice_binder
from match_objects import read_code_object as read_object
from omf_fixups import read_externals, read_fixups
from verify_c_leaf import (flat_frame_groups, read_code_fixups, LEAF_CONTEXT_LITERALS,
                           LEAF_CODE_SLICES, LEAVES, DATA_OFFSETS,
                           FUNCTION_ADDRESSES, CODE_OFFSETS, bind_leaf_details)

# These literal short branches cross linked routine boundaries. The exact
# linker verifies their final displacements. Marker objects keep the same
# encoded operands, since their code sections are never linked or executed.
FIXED_SHORT_BRANCHES = {
    # Truncation branches enter other spans at fixed executable addresses.
    'truncate_float_': {2: bytes.fromhex('79 08')},
    'truncate_magnitude_': {2: bytes.fromhex('74 35'), 11: bytes.fromhex('72 2c'),
                            23: bytes.fromhex('73 13'), 28: bytes.fromhex('73 07')},
    # The signed wrapper tail-transfers to the adjacent unsigned entry.
    'i32_to_float_': {2: bytes.fromhex('79 d1')},
    'env_scan_strings_': {19: b'\x74\x13'},
    'env_allocate_and_copy_': {43: b'\x74\x54', 64: b'\x74\x1a'},
    'env_finish_vector_': {35: b'\xeb\x07'},
}

MARK_BEGIN, MARK_END = b'\xf1', b'\xf4'


@dataclass(frozen=True)
class Span:
    instructions: list
    positions: dict
    inline: list
    references: dict
    invocations: list
    offset: int
    publics: tuple
    overrides: frozenset = frozenset()


@dataclass(frozen=True)
class JumpTable:
    segment: int
    offset: int
    dispatch_field: int
    targets: tuple
    key_field: int | None = None
    keys: bytes = b''
    target_frame: bool = False


def switch_prefix_size(code, field):
    """Length before the disp32 in a Watcom CS-relative jump table dispatch."""
    if field < 3 or field + 4 > len(code):
        return 0
    # jmp dword cs:[index*4+disp32]
    if field >= 4 and code[field-4:field-1] == b'\x2e\xff\x24':
        sib = code[field-1]
        if sib & 0xc7 == 0x85 and (sib >> 3) & 7 != 4:
            return 4
    # The compiler can share a pre-scaled offset across several switches.
    # jmp dword cs:[reg+disp32]. An ESP base would require another SIB.
    if code[field-3:field-1] == b'\x2e\xff' and code[field-1] & 0xf8 == 0xa0 and code[field-1] != 0xa4:
        return 3
    return 0


def switch_layout(blob, verified_sizes, expected_offsets=None, *, key_sizes=None, target_frame=False):
    """Verify switches in the declared OMF frame and their optional word keys."""
    segments, publics = read_object(blob)
    flat = flat_frame_groups(blob)
    fixes = read_fixups(blob)

    def local_dword(fix):
        frame_ok = (fix.frame == (5, None) if target_frame else
                    fix.frame[0] == 1 and fix.frame[1] in flat)
        return (fix.location == 9 and fix.width == 4 and not fix.relative
                and not fix.displacement and frame_ok
                and fix.target == (0, fix.segment) and segments[fix.segment]['cls'] == 'CODE')

    def word(segment, site):
        return int.from_bytes(segments[segment]['data'][site:site + 4], 'little')

    # Accept only a typed local field in a recognized jump encoding.
    # The caller subsequently proves each dispatch is an instruction boundary.
    dispatches = []
    for fix in fixes:
        if local_dword(fix) and switch_prefix_size(segments[fix.segment]['data'], fix.offset):
            dispatches.append((fix.segment, fix.offset, word(fix.segment, fix.offset)))
    dispatches.sort()
    if len(dispatches) != len(verified_sizes):
        raise ValueError('Switch dispatch count differs from verified table inventory')
    if expected_offsets is not None:
        if tuple(sorted((seg, off) for seg, _, off in dispatches)) != tuple(sorted(expected_offsets)):
            raise ValueError('Switch dispatch targets differ from verified table inventory')
        verified_sizes = tuple(verified_sizes[(seg, off)] for seg, _, off in dispatches)
        key_sizes = tuple((key_sizes or {}).get((seg, off), 0) for seg, _, off in dispatches)

    extents={(segment,offset):size for (segment,_,offset),size in zip(dispatches,verified_sizes)}
    if len(extents)!=len(dispatches):raise ValueError('Duplicate switch table dispatch')
    tables = []
    for i, ((segment, field, offset), size) in enumerate(zip(dispatches, verified_sizes)):
        # Watcom's packed small-model table can start at an odd address.
        # All entries and the dispatch operand still require identical fixup classes.
        if (size <= 0 or size % 4 or (not target_frame and offset % 4)
                or offset + size > len(segments[segment]['data'])):
            raise ValueError('Invalid switch table extent')
        following_public = min((off for seg, off, _ in publics if seg == segment and off >= offset),
                               default=None)
        end=offset+size
        # A compiler may place several contiguous tables before one public.
        # Every intervening byte must belong to another verified table.
        while end!=following_public and (segment,end) in extents:
            next_size=extents[(segment,end)]
            if next_size<=0 or next_size%4:raise ValueError('Invalid switch table extent')
            end+=next_size
        if following_public != end:
            raise ValueError('Switch table does not end at its following public')
        table_fixes = [fix for fix in fixes if fix.segment == segment
                       and fix.offset < offset + size and fix.offset + fix.width > offset]
        if (sorted(fix.offset for fix in table_fixes) != list(range(offset, offset + size, 4))
                or not all(local_dword(fix) for fix in table_fixes)):
            raise ValueError('Switch table relocation fields differ')
        targets = tuple(word(segment, site) for site in range(offset, offset + size, 4))
        key_size = key_sizes[i] if key_sizes else 0
        key_field, keys = None, b''
        if key_size:
            # mov ecx,N+1 / mov edi,keys / mov ax,[...] / repne scasw /
            # jmp cs:[ecx*4+targets]. Slot zero is the default.
            code = segments[segment]['data']
            start = offset - key_size
            if (key_size != 2 * (len(targets) - 1) or start < 0 or
                    code[field - 7:field] != bytes.fromhex('f2 66 af 2e ff 24 8d')):
                raise ValueError('Invalid word-key switch scan')
            if any(f.segment == segment and f.offset < offset and f.offset + f.width > start
                   for f in fixes):
                raise ValueError('Relocation in switch keys')
            loads = [f.offset for f in fixes if f.segment == segment and local_dword(f)
                     and offset + size < f.offset < field - 7 and word(segment, f.offset) == start
                     and code[f.offset - 6:f.offset] == b'\xb9' + len(targets).to_bytes(4, 'little') + b'\xbf']
            if len(loads) != 1:
                raise ValueError('Expected one load of the switch keys')
            key_field, keys = loads[0], bytes(code[start:offset])
        tables.append(JumpTable(segment, offset, field, targets, key_field, keys, target_frame))

    intervals = sorted((t.segment, t.offset - len(t.keys), t.offset + 4 * len(t.targets)) for t in tables)
    if any(a[0] == b[0] and a[2] > b[1] for a, b in zip(intervals, intervals[1:])):
        raise ValueError('Switch tables overlap')
    if any(t.segment == seg and t.offset - len(t.keys) <= field < t.offset + 4 * len(t.targets)
           for t in tables for seg, field, _ in dispatches):
        raise ValueError('Switch dispatch field overlaps table data')
    return tuple(tables)


@lru_cache(maxsize=256)
def object_metadata(blob):
    """Reuse parsed immutable object snapshots across public measurements.

    Callers must treat the returned segments and publics as read-only.
    The cache is keyed by full object bytes, including fixups.
    """
    segments, publics = read_object(blob)
    return segments, publics, tuple(read_code_fixups(blob, publics)), tuple(read_externals(blob))


@lru_cache(maxsize=256)
def object_index(blob):
    """Index public and relocation offsets for repeated routine lookups."""
    _, publics, fixups, _ = object_metadata(blob)
    names, public_offsets, relocations = {}, {}, {}
    for segment, offset, name in publics:
        names.setdefault(name, (segment, offset))
        public_offsets.setdefault(segment, set()).add(offset)
    for fixup in fixups:
        relocations.setdefault(fixup.segment, []).append(fixup)
    public_offsets = {seg: tuple(sorted(values)) for seg, values in public_offsets.items()}
    relocations = {seg: tuple(sorted(values, key=lambda f: f.offset))
                   for seg, values in relocations.items()}
    relocation_offsets = {seg: tuple(f.offset for f in values)
                          for seg, values in relocations.items()}
    return names, public_offsets, relocations, relocation_offsets


@lru_cache(maxsize=256)
def cached_flat_groups(blob):
    return frozenset(flat_frame_groups(blob))


SEGMENT_OVERRIDES = {b'\x26': X86_REG_ES, b'\x2e': X86_REG_CS, b'\x3e': X86_REG_DS}


def split_prefix(opcode):
    """A single segment override prefixes the closing marker in the probe."""
    if opcode[:1] not in SEGMENT_OVERRIDES:
        return False
    return opcode[1:] == MARK_END or (len(opcode) == 3 and opcode[1] == 0xcd and opcode[2] >= 0x80)


def prefixed_memory(decoder, prefix, following):
    # Decode a view ending at the original physical boundary. No fixup
    # may point at the synthetic first byte (the probe's closing marker).
    if following is None:
        raise ValueError('Missing instruction after inline segment override')
    data = prefix + bytes(following.bytes)
    insn = next(decoder.disasm(data, following.address - 1, count=1), None)
    override = SEGMENT_OVERRIDES[prefix]
    if (insn is None or insn.size != len(data) or insn.mnemonic in ('lea', 'nop')
            or following.prefix[1] or insn.mnemonic != following.mnemonic
            or [op.mem.segment for op in insn.operands if op.type == X86_OP_MEM] != [override]):
        raise ValueError('Ambiguous inline segment override')
    return insn


# A marker pair inside a guarded public shifts its later FIXUPPs and the
# branches crossing the invocation. Only the instrumented object gets these
# independent digests. The ordinary object must still pass every slice binder.
MARKED_LITERAL_CONTEXTS = {
    'encounter_spawn_context_': (
        '4304c67c27d3d8280a6f83bcca06f76c624920e1e446c4ea37783baceb87202a',
        '2b672a738afa7fc7ae0ef5d9fac869dbd527c28c1e1264806ba59bf58d54b134'),
}


def checked_marker_literals(blob, symbol):
    """Require the same literal pool and separately reviewed diagnostic code."""
    from verify_c_leaf import parsed_leaf_object, context_records, context_record_digest

    segments, publics, externals, groups, fixups = parsed_leaf_object(blob)
    start, pool, sites = LEAF_CONTEXT_LITERALS[symbol]
    if publics != ((1, start, symbol),) or segments[1]['cls'] != 'CODE':
        raise ValueError('Marked literal public layout differs')
    data = segments[1]['data']
    if sha256(data[:start]).hexdigest() != pool:
        raise ValueError('Marked literal prefix differs')
    records = context_record_digest(context_records(externals, groups, fixups))
    if (sha256(data[start:]).hexdigest(), records) != MARKED_LITERAL_CONTEXTS[symbol]:
        raise ValueError('Marked literal code or fixup records differ')
    if any(f.segment != 1 or not start <= f.offset <= len(data) - f.width for f in fixups):
        raise ValueError('Marked fixup outside the public')
    local = {f.offset - start: int.from_bytes(data[f.offset:f.offset+4], 'little')
             for f in fixups if f.target == (0, 1)}
    if local != sites:
        raise ValueError('Marked literal sites differ')
    return sites


@lru_cache(maxsize=512)
def decode(blob, symbol, marked, tables=()):
    segments, publics, fixups, externals = object_metadata(blob)
    names, public_offsets, relocations, relocation_offsets = object_index(blob)
    if symbol not in names:
        raise StopIteration(symbol)
    segment, start = names[symbol]
    offsets = public_offsets[segment]
    following = bisect_right(offsets, start)
    stop = offsets[following] if following < len(offsets) else len(segments[segment]['data'])
    table_stop = min((t.offset - len(t.keys) for t in tables
                      if t.segment == segment and start <= t.offset < stop),
                     default=stop)
    literal_sites = {}
    if symbol == 'dispatch_poll_':
        # This public reads both local initializers from the front of its
        # translation unit. Bind both objects to verify the prefix and FIXUPP.
        address = LEAVES[symbol][0] - 0x25600
        fields = {}
        bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address, functions=FUNCTION_ADDRESSES,
                          absolute_code=CODE_OFFSETS, code_bindings=fields)
        literal_sites = {site: target - (address - start - 0x10000)
                         for site, target in fields.items()}
    elif marked and symbol in MARKED_LITERAL_CONTEXTS:
        literal_sites = checked_marker_literals(blob, symbol)
    elif symbol in LEAF_CONTEXT_LITERALS:
        # Objects with no size change use the same production context guards.
        aliases = [name for name, spec in LEAF_CODE_SLICES.items() if spec[0] == symbol]
        # A whole linked public can pin an empty prefix to reject an
        # unexpected leading literal pool. Require the complete verified
        # extent and rebind the object just as for an individual slice.
        if (not aliases and symbol in LEAVES and symbol not in LEAF_CODE_SLICES
                and not start and table_stop == stop == LEAVES[symbol][1]
                and not LEAF_CONTEXT_LITERALS[symbol][0]):
            aliases = [symbol]
        if not aliases:
            raise ValueError('Literal context lacks verified linked slices')
        # Each diagnostic object is independent. Validate a DATA-only actor
        # public once per decode, then enforce every registered slice boundary.
        # Other layouts still use the complete per-placement binder.
        bind = actor_slice_binder(blob, symbol, DATA_OFFSETS, functions=FUNCTION_ADDRESSES)
        for name in aliases:
            raw, _ = LEAVES[name]
            bind(name, raw - 0x25600, {})
        literal_sites = LEAF_CONTEXT_LITERALS[symbol][2]
    body = segments[segment]['data'][start:table_stop]
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True

    raw = list(decoder.disasm(body, 0))
    if not raw or raw[-1].address + raw[-1].size != len(body):
        raise ValueError(f'Could not decode complete routine {symbol}')

    external_tail = False
    if table_stop < stop:
        # Watcom inserts NOP or MOV EAX,EAX alignment before the next table.
        # Only discard these instructions after a checked transfer.
        # The inventory still checks the full extent and alignment bytes.
        padding = 0
        while raw and bytes(raw[-1].bytes) in (b'\x90', b'\x8b\xc0'):
            padding += raw[-1].size
            raw.pop()
        end = -2 if raw and marked and bytes(raw[-1].bytes) == MARK_END else -1
        # In the packed model a direct jump to an earlier shared return
        # can abut the table. The ordinary and marked targets must still
        # pass branch_target_pair. No padding or indirect jump is allowed.
        shared = (raw and not padding and end == -1 and raw[-1].bytes[0] in (0xeb, 0xe9)
                  and direct_branch(raw[-1]) and 0 <= start + raw[-1].operands[0].imm - (1 << 32) < start
                  and any(t.target_frame and t.segment == segment and t.offset == table_stop
                          for t in tables))
        # The menu loop jumps back into draw_small_tile_text before
        # the two-byte alignment for the next five-way switch. Require the
        # complete cleanup and exact destination in both compiler objects.
        if (symbol == 'run_menu_loop_' and end == -1 and padding == 2 and raw
                and bytes(body[-2:]) == b'\x8b\xc0' and bytes(raw[-1].bytes[:1]) == b'\xe9'
                and direct_branch(raw[-1]) and any(
                    t.segment == segment and t.offset == table_stop for t in tables)):
            from bind_menus import check_shared_returns, PREFIX
            if start == PREFIX + 1407 and table_stop == PREFIX + 1692:
                check_shared_returns(segments[segment]['data'])
                shared = True
        # A shared epilogue outside the unit can also precede padding.
        # Require its operand to be a complete external FIXUPP below.
        external_tail = bool(raw and end == -1 and bytes(raw[-1].bytes) == b'\xe9' + bytes(4))
        # A final loop edge can also skip the padding. Its literal target
        # must start an earlier instruction of this public. The comparison
        # below still checks the target index across both compilations.
        loop_edge = (len(raw) >= 2 and end == -1 and raw[-1].bytes[0] in (0xeb, 0xe9)
                     and direct_branch(raw[-1])
                     and any(ins.address == raw[-1].operands[0].imm for ins in raw[:-1])
                     and not any(f.segment == segment and f.offset < table_stop - padding
                                 and f.offset + f.width > start + raw[-1].address for f in fixups))
        if (len(raw) < -end or padding > 3 or
                (raw[end].mnemonic not in ('ret', 'retf') and not shared
                 and not external_tail and not loop_edge)):
            raise ValueError('Unexpected alignment before a switch table')
        stop = table_stop - padding
        if padding and any(fix.segment == segment and fix.offset < table_stop and fix.offset + fix.width > stop
                           for fix in fixups):
            raise ValueError('Relocation overlaps switch alignment')
    active, invocations = False, []
    instructions, inline, positions = [], [], {}
    overrides = set()
    stream = iter(raw)
    for insn in stream:
        positions[insn.address] = len(instructions)
        opcode = bytes(insn.bytes)
        end_marker = opcode == MARK_END or (
            len(opcode) == 2 and opcode[0] == 0xcd and opcode[1] >= 0x80
        )
        if marked and split_prefix(opcode):
            if not active or tables or invocation_start != len(instructions):
                raise ValueError('Ambiguous inline segment override')
            insn = prefixed_memory(decoder, opcode[:1], next(stream, None))
            overrides.add(invocation_start)
            instructions.append(insn)
            inline.append(True)
            invocations.append((invocation_start, len(instructions)))
            active = False
        elif opcode == MARK_BEGIN or end_marker:
            if not marked or end_marker != active:
                raise ValueError(f'Conflicting marker at {symbol}+{insn.address:#x}')
            active = not active
            if active:
                invocation_start = len(instructions)
            else:
                invocations.append((invocation_start, len(instructions)))
        else:
            instructions.append(insn)
            inline.append(active)
    if active:
        raise ValueError(f'Unbalanced markers in {symbol}')
    positions[stop - start] = len(instructions)

    boundaries = [insn.address for insn in instructions]
    references = {}
    offsets = relocation_offsets.get(segment, ())
    selected = relocations.get(segment, ())[bisect_left(offsets, start):bisect_left(offsets, stop)]
    for item in selected:
        site = item.offset - start
        # Each fixup must be fully contained in a decoded nonmarker instruction.
        index = bisect_right(boundaries, site) - 1
        if index < 0:
            raise ValueError('Fixup precedes first instruction')
        insn = instructions[index]
        if index in overrides and (site == insn.address or site != insn.address + insn.disp_offset
                                   or item.width != insn.disp_size or item.relative):
            raise ValueError('Invalid fixup at split segment override')
        if site + item.width > insn.address + insn.size:
            raise ValueError('Fixup spans opcode or marker boundary')
        if item.target[0] == 2:
            target = externals[item.target[1]]
        elif item.target[0] == 0 and symbol in LOCAL_STRINGS:
            if site != insn.address + 1:
                raise ValueError('Unexpected local string argument')
            name = local_string(symbol, segments, item, insn.bytes)
            digest = sha256(segments[item.target[1]]['data']).hexdigest()
            target = f'CONST {name} {digest}'
        elif any(t.segment == segment and t.key_field == item.offset for t in tables):
            if insn.size != 5 or insn.bytes[0] != 0xbf or site != insn.address + 1:
                raise ValueError('Switch key pointer is not a mov edi instruction')
            target = ('keys', next(i for i, t in enumerate(tables)
                                   if t.segment == segment and t.key_field == item.offset))
        elif site in literal_sites:
            if (item.target != (0, segment) or insn.size != 5
                    or insn.bytes[0] != 0xbe or site != insn.address+1):
                raise ValueError('Literal context instruction differs')
            target = f'CODE literal-prefix+{literal_sites[site]:#x}'
        else:
            slot = next((i for i, t in enumerate(tables)
                         if t.segment == segment and t.dispatch_field == item.offset), None)
            prefix_size = switch_prefix_size(insn.bytes, insn.disp_offset)
            if (slot is None or insn.mnemonic != 'jmp' or not prefix_size
                    or insn.size != prefix_size + 4 or insn.disp_offset != prefix_size
                    or insn.disp_size != 4 or site != insn.address + prefix_size):
                raise ValueError('Nonexternal fixup requires special handling')
            target = ('switch', slot)
        details = (site - insn.address, item.width, item.location, item.relative,
                   item.frame, target, item.displacement)
        references.setdefault(index, []).append(details)

    if external_tail:
        refs = references.get(len(instructions) - 1, ())
        if (not flat_external_transfer(instructions[-1], refs, blob, blob)
                or not refs[0][5] or refs[0][6]):
            raise ValueError('Unverified external jump before switch alignment')
    segment_publics = tuple(sorted((off, name) for seg, off, name in publics if seg == segment))
    return Span(instructions, positions, inline, references, invocations,
                start, segment_publics, frozenset(overrides))


def direct_branch(insn):
    return (insn.group(CS_GRP_JUMP) or insn.group(CS_GRP_CALL)) and len(insn.operands) == 1 \
        and insn.operands[0].type == X86_OP_IMM


def flat_external_transfer(insn, refs, ordinary, marked):
    return (direct_branch(insn) and bytes(insn.bytes[:1]) in (b'\xe8', b'\xe9')
            and insn.imm_offset == 1 and insn.imm_size == 4
            and len(refs) == 1 and refs[0][:4] == (1, 4, 9, True)
            and refs[0][4][0] == 1 and isinstance(refs[0][5], str)
            and refs[0][4][1] in cached_flat_groups(ordinary)
            and refs[0][4][1] in cached_flat_groups(marked))


def checked_split_transfer(index, base, probe, ordinary, marked):
    """Keep split prefixes out of branch targets and instruction displacements."""
    a, b = base.instructions[index], probe.instructions[index]
    refs = base.references.get(index, ())
    if flat_external_transfer(a, refs, ordinary, marked):
        return True
    if (refs or not a.group(CS_GRP_JUMP) or not probe.inline[index]
            or index in probe.overrides or a.bytes != b.bytes):
        return False
    if not direct_branch(a):
        # A terminal indirect jump reads its continuation from the frame.
        # There is no encoded CODE target to adjust in the diagnostic object.
        return (a.id == X86_INS_JMP and index + 1 == len(base.instructions)
                and len(a.operands) == 1 and a.operands[0].type == X86_OP_MEM
                and a.operands[0].mem.base == X86_REG_EBP and not a.operands[0].mem.index
                and a.operands[0].mem.segment == X86_REG_DS)
    # A label inside this one pragma can sit just before the end marker.
    # Require the same instruction boundary and exact physical displacement.
    target = base.positions.get(a.operands[0].imm)
    if target is None or target != probe.positions.get(b.operands[0].imm):
        return False
    return any(lo <= index < hi and lo <= target <= hi for lo, hi in probe.invocations)


def flat_external_call(insn, refs, ordinary, marked):
    return (insn.group(CS_GRP_CALL)
            and flat_external_transfer(insn, refs, ordinary, marked))


@lru_cache(maxsize=16)
def identical_jump_group(ordinary, marked):
    """Prove a complete unchanged, marker-free CODE segment with shared loop tails."""
    segments, publics = read_object(ordinary)
    if ((segments, publics) != read_object(marked)
            or read_fixups(ordinary) != read_fixups(marked)
            or read_externals(ordinary) != read_externals(marked)
            or not publics or len({s for s, _, _ in publics}) != 1):
        return False
    publics = sorted(publics)
    segment = publics[0][0]
    if (not segment or segments[segment]['cls'] != 'CODE'
            or publics[0][1] != 0 or len({off for _, off, _ in publics}) != len(publics)
            or len({name for _, _, name in publics}) != len(publics)):
        return False

    # Compare the entire segment, including the instructions reached through
    # fallthroughs between publics. Never interpret a table as instructions.
    starts, targets = set(), set()
    cursor = 0
    for seg, offset, name in publics:
        if cursor != offset:
            return False
        span = decode(ordinary, name, False)
        probe = decode(marked, name, True)
        if probe.invocations or span.references != probe.references:
            return False
        for i, insn in enumerate(span.instructions):
            if cursor != offset + insn.address:
                return False
            starts.add(cursor)
            cursor += insn.size
            refs = span.references.get(i, ())
            if insn.group(CS_GRP_CALL):
                if not direct_branch(insn) or not flat_external_call(insn, refs, ordinary, marked):
                    return False
            elif insn.group(CS_GRP_JUMP):
                if refs or not direct_branch(insn) or insn.imm_size not in (1, 4):
                    return False
                targets.add((offset + insn.operands[0].imm) & 0xffffffff)
            elif insn.group(CS_GRP_BRANCH_RELATIVE):
                return False
    return (cursor == len(segments[segment]['data']) and targets <= starts
            and (insn.mnemonic == 'jmp' or bytes(insn.bytes) == b'\xc3'))


def intrinsic_memchr_entry(span, test, branch):
    """Prove the two side entries in Watcom's small-model byte scan."""
    # PUSH ES, JECXZ miss, MOV EDX,DS, MOV ES,EDX, REPNE SCASB,
    # JNE miss, DEC EDI, TEST AX,imm16, POP ES. The immediate at
    # 'miss' decodes as MOV EDI,ECX. Both paths restore ES.
    if test < 7 or branch not in (test - 6, test - 2):
        return False
    indices = range(test - 7, test + 2)
    if any(i in span.references or span.inline[i] for i in indices):
        return False
    start = span.instructions[test - 7].address
    block = span.instructions[test - 7:test + 2]
    return (block[-1].address == start + 16 and
            b''.join(insn.bytes for insn in block) == bytes.fromhex(
                '06 e3 0b 8c da 8e c2 f2 ae 75 03 4f 66 a9 89 cf 07'))


def branch_target_pair(ordinary, marked, symbol, base, probe, before, after,
                       ordinary_tables, marked_tables, branch=None):
    if (base.positions.get(before, len(base.instructions)) < len(base.instructions)
            and probe.positions.get(after, len(probe.instructions)) < len(probe.instructions)):
        return base.positions[before] == probe.positions[after]

    # Watcom can skip MOV EDI,ECX by consuming its two bytes as the
    # immediate of TEST AX,imm16. Both paths rejoin at the next instruction.
    # Outside a marked pragma, require the entire unbroken compiler intrinsic.
    if before not in base.positions and after not in probe.positions:
        i = base.positions.get(before - 2)
        if (i is not None and i == probe.positions.get(after - 2)
                and i + 1 < len(base.instructions)
                and i not in base.references and i not in probe.references
                and (probe.inline[i] or (intrinsic_memchr_entry(base, i, branch)
                                         and intrinsic_memchr_entry(probe, i, branch)))):
            a, b = base.instructions[i], probe.instructions[i]
            if (a.address == before - 2 and b.address == after - 2
                    and a.bytes == b.bytes == bytes.fromhex('66 a9 89 cf')):
                return True

    def owner(blob, span, address, is_marked, tables):
        absolute = (span.offset + address) & 0xffffffff
        offset, name = max((item for item in span.publics if item[0] <= absolute), default=(0, None))
        if name is None or name == symbol:
            raise KeyError(address)
        owner_span = decode(blob, name, is_marked, tables)
        return name, owner_span, owner_span.positions[absolute - offset], absolute == offset

    name_a, owner_a, index_a, entry_a = owner(ordinary, base, before, False, ordinary_tables)
    name_b, owner_b, index_b, entry_b = owner(marked, probe, after, True, marked_tables)
    if name_a != name_b or index_a != index_b:
        return False

    # Exact public entry points are stable symbolic targets. Their bodies
    # are audited independently of each caller.
    if entry_a or entry_b:
        return entry_a and entry_b

    # Shared tails may sit inside an earlier public. Require the complete
    # branch target suffix to be identical after stripping its marker bytes.
    suffix_a = owner_a.instructions[index_a:]
    suffix_b = owner_b.instructions[index_b:]
    if not suffix_a or len(suffix_a) != len(suffix_b):
        return False
    external_call = False
    unverified_transfer = False
    for i, (a, b) in enumerate(zip(suffix_a, suffix_b), index_a):
        if a.bytes != b.bytes or owner_a.references.get(i) != owner_b.references.get(i):
            return False
        if (a.group(CS_GRP_CALL) or a.group(CS_GRP_JUMP)
                or a.group(CS_GRP_BRANCH_RELATIVE)) and not direct_branch(a):
            # LOOP-family instructions may have only BRANCH_RELATIVE, so
            # equal displacement bytes do not prove equal marker targets.
            unverified_transfer = True
        # A relocated external CALL has an independently identical callee,
        # operand/addend and return path. Unrelocated calls and other transfers
        # still require a section-wide branch/relocation model.
        if direct_branch(a):
            refs = owner_a.references.get(i, ())
            # The introduction enters the banner's ADD ESP,4, which
            # jumps again to the selection routine's six pops and RET.
            # Follow precisely this second edge. Both instruction strings,
            # the destination boundaries and the final suffix must agree.
            if (symbol == 'draw_animated_intro_' and name_a == 'draw_status_banner_'
                    and not refs and i == index_a + 1 and len(suffix_a) == 2
                    and bytes(suffix_a[0].bytes) == b'\x83\xc4\x04'
                    and a.bytes[0] == 0xe9 and direct_branch(b)
                    and ordinary_tables and marked_tables):
                from bind_menus import check_shared_returns
                for blob in (ordinary, marked):
                    check_shared_returns(object_metadata(blob)[0][1]['data'])
                return branch_target_pair(ordinary, marked, name_a, owner_a, owner_b,
                                          a.operands[0].imm, b.operands[0].imm,
                                          ordinary_tables, marked_tables)
            if a.group(CS_GRP_JUMP) and not ordinary_tables and not marked_tables:
                return identical_jump_group(ordinary, marked)
            if not flat_external_call(a, refs, ordinary, marked):
                return False
            external_call = True
    # A newly accepted call must return through the verified suffix rather
    # than fall through into an adjacent public that was not compared here.
    # Near RET can also discard the callee's stack arguments. The suffix
    # comparison above covers the complete immediate in both compilations.
    last = bytes(suffix_a[-1].bytes)
    near_return = last == b'\xc3' or (len(last) == 3 and last[0] == 0xc2)
    return not external_call or (not unverified_transfer and near_return)


def compare(ordinary, marked, symbol, verified_tables=(), *, invocation_ranges=None, linked_end=None,
            target_frame=False, linked_literals=None):
    ordinary_tables, marked_tables = (), ()
    if verified_tables:
        sizes, keys = {}, {}
        for seg, off, size, *prefix in verified_tables:
            if (seg, off) in sizes or len(prefix) > 1:
                raise ValueError('Invalid switch inventory extent')
            sizes[seg, off] = size
            if prefix:
                keys[seg, off] = prefix[0]
        ordinary_tables = switch_layout(ordinary, sizes, tuple(sizes), key_sizes=keys,
                                        target_frame=target_frame)
        marked_tables = switch_layout(marked, tuple(4 * len(t.targets) for t in ordinary_tables),
                                      key_sizes=tuple(len(t.keys) for t in ordinary_tables),
                                      target_frame=target_frame)
    base = decode(ordinary, symbol, False, ordinary_tables)
    probe = decode(marked, symbol, True, marked_tables)
    if len(base.instructions) != len(probe.instructions):
        raise ValueError(f'Instruction count changed from {len(base.instructions)} to {len(probe.instructions)}')
    if base.references != probe.references:
        raise ValueError('OMF references changed')
    widened = []
    spans = []
    for index, (original, counting) in enumerate(zip(base.instructions, probe.instructions)):
        if original.mnemonic != counting.mnemonic:
            raise ValueError(f'Opcode changed at {original.address:#x}: {original.mnemonic} vs {counting.mnemonic}')
        if (probe.overrides and (original.group(CS_GRP_BRANCH_RELATIVE)
                                 or original.group(CS_GRP_JUMP) or original.group(CS_GRP_CALL))
                and not checked_split_transfer(index, base, probe, ordinary, marked)):
            raise ValueError('Unverified control flow with split segment override')
        fixed = FIXED_SHORT_BRANCHES.get(symbol, {}).get(original.address)
        if linked_literals and original.address in linked_literals:
            fixed = linked_literals[original.address]
            if (original.size != 2 or not direct_branch(original)
                    or not (0x70 <= original.bytes[0] <= 0x7f or original.bytes[0] == 0xeb)):
                raise ValueError('Expected a literal short jump')
        if fixed is not None:
            unchanged = (probe.inline[index] and index not in base.references
                         and original.bytes == counting.bytes == fixed)
        elif direct_branch(original) and index not in base.references:
            # A split C prefix can branch directly to a verified adjacent
            # assembly entry. Only jumps to both exact ends qualify.
            before = original.operands[0].imm
            if (linked_end is not None and before == linked_end == max(base.positions)
                    and original.group(CS_GRP_JUMP) and not verified_tables):
                unchanged = (direct_branch(counting) and counting.group(CS_GRP_JUMP)
                             and counting.operands[0].imm == max(probe.positions))
            else:
                unchanged = (direct_branch(counting) and
                             branch_target_pair(ordinary, marked, symbol, base, probe,
                                                before, counting.operands[0].imm,
                                                ordinary_tables, marked_tables, index))
        elif any(isinstance(ref[5], tuple) for ref in base.references.get(index, ())):
            if len(base.references[index]) != 1:
                raise ValueError('Ambiguous switch dispatch instruction')
            kind, slot = base.references[index][0][5]
            a = ordinary_tables[slot]
            b = marked_tables[slot]
            target_a = tuple(base.positions.get(target - base.offset, -1) for target in a.targets)
            target_b = tuple(probe.positions.get(target - probe.offset, -1) for target in b.targets)
            opcode_size = 1 if kind == 'keys' else original.disp_offset
            unchanged = (original.bytes[:opcode_size] == counting.bytes[:opcode_size]
                         and a.keys == b.keys and target_a == target_b
                         and all(0 <= entry < len(base.instructions) for entry in target_a))
        else:
            unchanged = original.bytes == counting.bytes
        if not unchanged:
            raise ValueError(f'Instruction changed at {original.address:#x}: {original.op_str} vs {counting.op_str}')
        if original.size != counting.size:
            widened.append((original.address, original.mnemonic, original.size, counting.size))
        if probe.inline[index]:
            start = original.address
            end = start + (1 if index in probe.overrides else original.size)
            if spans and spans[-1][1] == start:
                spans[-1] = (spans[-1][0], end)
            else:
                spans.append((start, end))

    inline_bytes = sum(end - start for start, end in spans)
    total = sum(insn.size for insn in base.instructions)
    if invocation_ranges is not None:
        boundaries = [insn.address for insn in base.instructions] + [total]
        for a, b in probe.invocations:
            end = boundaries[a] + 1 if a < b and a in probe.overrides else boundaries[b]
            invocation_ranges.append((boundaries[a], end))
    return total, inline_bytes, spans, widened, len(probe.invocations)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ordinary', type=Path)
    parser.add_argument('marked', type=Path)
    parser.add_argument('symbol')
    args = parser.parse_args()
    total, inline, spans, widened, invocations = compare(
        args.ordinary.read_bytes(), args.marked.read_bytes(), args.symbol,
    )
    print(f'{args.symbol}: {total} total, {inline} inline, {total - inline} compiler-generated bytes')
    print(f'{invocations} inline invocations, {len(spans)} merged spans, {len(widened)} branch widths changed')
    print('inline spans:', ' '.join(f'{start:#x}-{end:#x}' for start, end in spans))
    print('branch changes:', ', '.join(f'{off:#x} {op} {before}->{after}' for off, op, before, after in widened))
