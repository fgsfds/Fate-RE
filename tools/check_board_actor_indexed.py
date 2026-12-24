"""Typed models and live-input replay for the indexed startup actor operations."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import bind_board_actor as group
import verify_c_leaf as v
import check_board_actor_groups as base
from check_start_hook import image, DS
from compare_exe import TARGET_SHA256

NAMES = ('eax','ebx','ecx','edx','esi','edi','ebp')
# Independent byte offsets, strides and widths of the actual typed fields.
FIELDS = {
    'saved_actor_positions.x': (0x772c4,12,4),
    'saved_actor_positions.y': (0x772c8,12,4),
    'actor_sequence_initial': (0x7e4e2,1,1),
    'actor_health': (0x7cefa,2,2),
    'saved_actor_lotag': (0x7d6ce,2,2),
    'actor_z_offset': (0x79214,4,4),
    'actor_enabled': (0x7ecb6,1,1),
    'actor_board': (0x7eac1,1,1),
    'actor_profile': (0x7e8cc,1,1),
    'actor_projectile_type': (0x7eeab,1,1),
    'actor_mode': (0x7f67f,1,1),
    'actor_waypoints.first': (0x78a40,4,2),
    'actor_destinations.x': (0x729fc,16,4),
    'actor_destinations.y': (0x72a00,16,4),
    'actor_destinations.parameter_one': (0x72a04,16,4),
    'actor_destinations.parameter_two': (0x72a08,16,4),
}
TILE_FIELDS = ('base','mode_one','mode_two','mode_three','mode_four','mode_five','mode_six')
# Independent profile values and consumed word registers; None denotes an immediate.
TILE_ROWS = {
    107: ((2296,2406,2296,2296,2296,2406),('ecx','esi','ecx','ecx','ecx','esi')),
    108: ((2296,2406,2296,2296,2296,2406),('esi','edi','esi','esi','esi','edi')),
    109: ((2296,2406,2296,2296,2296,2406),('edi',None,'edi','edi','edi','ebx')),
    111: ((2406,2406,2296,2296,2296,2406),('esi','esi',None,'ecx','ecx','esi')),
    112: ((2672,)*7,('edi',)*7),
    113: ((2488,)*6,('ecx',)*6),
    114: ((2488,)*6,('esi',)*6),
    115: ((2488,)*6,('edi',)*6),
    116: ((2488,)*6,(None,'ecx','ecx','ecx','ecx','ecx')),
    117: ((2488,)*6,('ecx',)*6),
    118: ((2488,)*6,('esi',)*6),
    119: ((2488,)*6,('edi',)*6),
    120: ((2488,)*6,(None,'ecx','ecx','ecx','ecx','ecx')),
    121: ((2488,)*6,('ecx',)*6),
    122: ((2488,)*6,('esi',)*6),
    123: ((2488,)*6,('edi',)*6),
    124: ((2488,)*6,(None,'ecx','ecx','ecx','ecx','ecx')),
    125: ((2488,)*6,('ecx',)*6),
    126: ((2488,)*6,('esi',)*6),
    127: ((2488,)*6,('edi',)*6),
    128: ((2562,)*7,(None,'ecx','ecx','ecx','ecx','ecx','ecx')),
    129: ((2562,)*7,('esi',)*7),
    130: ((2562,)*7,(None,'ecx','ecx','ecx','ecx','ecx','ecx')),
    131: ((2562,)*7,('esi',)*7),
    146: ((2406,2406,2296,2296,2296,2406),(None,'ecx','esi','esi','esi','ecx')),
    147: ((2406,2406,2296,2296,2296,2406),('ecx','ecx','edi','edi','edi','ecx')),
    148: ((2488,)*6,('esi',)*6),
    149: ((2488,)*6,('edi',)*6),
    150: ((2488,)*6,(None,'ecx','ecx','ecx','ecx','ecx')),
    151: ((2488,)*6,('ecx',)*6),
    152: ((2488,)*6,('esi',)*6),
    153: ((2488,)*6,('edi',)*6),
    154: ((2562,)*7,(None,'ecx','ecx','ecx','ecx','ecx','ecx')),
    155: ((2562,)*7,('esi',)*7),
    157: ((2406,2406,2296,2296,2296,2406),(None,'ecx','esi','esi','esi','ecx')),
    158: ((2406,2406,2296,2296,2296,2406),('ecx','ecx','edi','edi','edi','ecx')),
    159: ((2406,2406,2296,2296,2296,2406),('esi','esi',None,'ecx','ecx','esi')),
    160: ((2562,)*7,('edi',)*7),
    161: ((2562,)*7,('ecx',)*7),
    162: ((2562,)*7,('edi',)*7),
    163: ((2562,)*7,('ecx',)*7),
    164: ((2406,2406,2296,2296,2296,2406),('edi','edi','ecx','ecx','ecx','edi')),
    165: ((2406,2406,2296,2296,2296,2406),(None,'ecx','esi','esi','esi','ecx')),
    166: ((2406,2406,2296,2296,2296,2406),('ecx','ecx','edi','edi','edi','ecx')),
    209: ((2406, 2406, 2296, 2296, 2296, 2406),('esi', 'esi', None, 'ecx', 'ecx', 'esi')),
    211: ((2488, 2488, 2488, 2488, 2488, 2488),('ecx', 'ecx', 'ecx', 'ecx', 'ecx', 'ecx')),
    212: ((2562, 2562, 2562, 2562, 2562, 2562, 2562),('esi', 'esi', 'esi', 'esi', 'esi', 'esi', 'esi')),
    177: ((2406, 2406, 2296, 2296, 2296, 2406, 2406),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    178: ((2406, 2406, 2296, 2296, 2296, 2406, 2406),('esi', 'esi', None, 'ecx', 'ecx', 'esi', 'esi')),
    179: ((2406, 2406, 2296, 2296, 2296, 2406, 2406),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    180: ((2406, 2406, 2296, 2296, 2296, 2406, 2406),('esi', 'esi', None, 'ecx', 'ecx', 'esi', 'esi')),
    181: ((2406, 2406, 2296, 2296, 2296, 2406, 2406),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    182: ((2672, 0, 2672, 2672, 2672, 0, 0),('esi', 'edi', 'esi', 'esi', 'esi', 'edi', 'edi')),
    183: ((2672, 0, 2672, 2672, 2672, 0, 0),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    184: ((2672, 0, 2672, 2672, 2672, 0, 0),('esi', 'edi', 'esi', 'esi', 'esi', 'edi', 'edi')),
    185: ((2562, 0, 2562, 2562, 2562, 0, 0),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    186: ((2562, 0, 2562, 2562, 2562, 0, 0),('esi', 'edi', 'esi', 'esi', 'esi', 'edi', 'edi')),
    187: ((2562, 0, 2562, 2562, 2562, 0, 0),(None, 'ecx', 'esi', 'esi', 'esi', 'ecx', 'ecx')),
    188: ((2488, 2488, 2488, 2488, 2488, 2488),('esi', 'esi', 'esi', 'esi', 'esi', 'esi')),
    189: ((2488, 2488, 2488, 2488, 2488, 2488),('edi', 'edi', 'edi', 'edi', 'edi', 'edi')),
    190: ((2488, 2488, 2488, 2488, 2488, 2488),(None, 'ecx', 'ecx', 'ecx', 'ecx', 'ecx')),
    191: ((2488, 2488, 2488, 2488, 2488, 2488),('ecx', 'ecx', 'ecx', 'ecx', 'ecx', 'ecx')),
    192: ((2488, 2488, 2488, 2488, 2488, 2488),('esi', 'esi', 'esi', 'esi', 'esi', 'esi')),
}
for index,field in enumerate(TILE_FIELDS):
    FIELDS['actor_tiles.'+field] = (0x7abc0+index*2,18,2)
KINDS = {name:(name,) for name in FIELDS if '.' not in name}
for kind in ('actor_destinations.offset','actor_slot.index','actor_enabled.zero','actor_board.byte',
             'actor_coordinates.index','actor_coordinates.copy','actor_coordinates.scale4',
             'actor_coordinates.scale3','actor_coordinates.x_value',
             'actor_tiles.index','actor_tiles.copy','actor_tiles.scale8','actor_tiles.scale9','actor_tiles.value'):
    KINDS[kind] = ()
KINDS['saved_actor_positions.x'] = ('saved_actor_positions.x',)
KINDS['saved_actor_positions'] = ('saved_actor_positions.x','saved_actor_positions.y')
KINDS['actor_waypoints'] = ('actor_waypoints.first',)
KINDS.update({name:(name,) for name in FIELDS if name.startswith('actor_destinations.')})
KINDS.update({name:(name,) for name in FIELDS if name.startswith('actor_tiles.')})


def tile_field(slot, field):
    assert slot in TILE_ROWS and field in TILE_FIELDS, 'tile field/slot'
    values,registers = TILE_ROWS[slot]
    index = TILE_FIELDS.index(field)
    assert index < len(values), 'tile field domain'
    return values[index],registers[index]


def tile_value_output(operation):
    value,register = tile_field(operation['slot'],operation['value_for'])
    assert register is not None, 'tile value register'
    return register,value


def tile_inputs(operation):
    kind,slot = operation['operation'],operation['slot']
    if not kind.startswith('actor_tiles.'): return None
    assert slot in TILE_ROWS, 'tile slot'
    if kind == 'actor_tiles.index': return {'eax':0xffff},{'eax':slot}
    if kind == 'actor_tiles.copy': return {'ebx':0xffffffff},{'ebx':slot}
    if kind == 'actor_tiles.scale8': return {'edx':0xffffffff},{'edx':slot}
    if kind == 'actor_tiles.scale9':
        return {'edx':0xffffffff,'ebx':0xffffffff},{'edx':slot*8,'ebx':slot}
    if kind == 'actor_tiles.value':
        tile_value_output(operation)
        return {},{}
    field = kind.removeprefix('actor_tiles.')
    value,register = tile_field(slot,field)
    masks,values = {'edx':0xffffffff},{'edx':slot*9}
    if register is not None:
        masks[register] = 0xffff;values[register] = value
    address = 0x7abc0+slot*18+TILE_FIELDS.index(field)*2
    assert operation['writes'] == [[0,address,2,value]], 'tile store value/width'
    return masks,values


def tile_trace(writes, slots=None):
    expected = [(DS+0x7abc0+slot*18+index*2,2,value)
                for slot,(values,_) in TILE_ROWS.items() if slots is None or slot in slots
                for index,value in enumerate(values)]
    addresses = {row[0] for row in expected}
    observed = [row for row in writes if row[0] in addresses]
    assert observed == expected, 'volatile tile write order'
    return observed


def validate_operation(operation):
    assert tuple(operation['fields']) == KINDS.get(operation['operation']), 'incomplete operation fields'
    assert len(operation['fields']) == len(operation['writes']), 'incomplete operation writes'
    tile = tile_inputs(operation)
    if tile is not None:
        masks,values = tile
        assert operation['live_in_bitmasks'] == masks, 'tile input masks'
        assert operation['live_in_values'] == values, 'tile input values'
    slot = operation['slot']
    coordinate_inputs = {
        'actor_coordinates.index': ({'eax':0xffff},{'eax':slot}),
        'actor_coordinates.copy': ({'ebx':0xffffffff},{'ebx':slot}),
        'actor_coordinates.scale4': ({'edx':0xffffffff},{'edx':slot}),
        'actor_coordinates.scale3': ({'edx':0xffffffff,'ebx':0xffffffff},{'edx':slot*4,'ebx':slot}),
        'actor_coordinates.x_value': ({},{}),
        'saved_actor_positions.x': ({'edx':0xffffffff,'esi':0xffffffff},{'edx':slot*3,'esi':0x24c0}),
    }.get(operation['operation'])
    if coordinate_inputs is not None:
        masks,values = coordinate_inputs
        assert operation['live_in_bitmasks'] == masks, 'coordinate input masks'
        assert operation['live_in_values'] == values, 'coordinate input values'
    if 'eax' in operation['live_in_bitmasks']:
        # Indexed entries consume AX; full-EAX masks would hide poisoned upper bits.
        assert operation['live_in_bitmasks']['eax'] == 0xffff, 'destination offset input width'
        assert operation['live_in_values']['eax'] == operation['slot'], 'destination offset slot'
    if operation['operation'] in ('actor_destinations.offset','actor_slot.index'):
        assert operation['live_in_bitmasks'] == {'eax': 0xffff}, 'destination offset inputs'
    if operation['operation'] in ('actor_enabled','actor_board'):
        enabled = operation['operation'] == 'actor_enabled'
        register,mask = ('ebx',0xff00) if enabled else ('ecx',0xff)
        value = operation['writes'][0][3] & 255
        if enabled: value <<= 8
        assert operation['live_in_bitmasks'] == {'edx':0xffffffff,register:mask}, 'actor byte-store input masks'
        assert operation['live_in_values'] == {'edx':operation['slot'],register:value}, 'actor byte-store input values'
    if operation['operation'] in ('actor_enabled.zero','actor_board.byte'):
        assert operation['live_in_bitmasks'] == {} and operation['live_in_values'] == {}, 'constant byte inputs'


def validate_operations(layout):
    operations = layout['operations']; consumed = set()
    for operation in operations:
        validate_operation(operation)

    for phase in layout['phases']:
        start = phase['address']; end = start+phase['end']-phase['begin']
        members = sorted([(n,o) for n,o in enumerate(operations) if start<=o['original_start']<end],key=lambda pair:pair[1]['original_start'])
        assert members, 'empty operation partition'
        cursor,source = start,phase['begin']
        for n,operation in members:
            assert n not in consumed, 'overlapping operation partitions'
            assert (operation['original_start'],operation['candidate_start']) == (cursor,source), 'operation partition gap'
            cursor,source = operation['original_end'],operation['candidate_end']
            consumed.add(n)
        assert (cursor,source) == (end,phase['end']), 'incomplete operation partition'
    assert len(consumed) == len(operations), 'unplaced operation'


def live(registers, operation):
    registers = list(registers)
    for name,mask in operation['live_in_bitmasks'].items():
        pos = NAMES.index(name); value = operation['live_in_values'][name]
        assert value & ~mask == 0
        registers[pos] = (registers[pos] & ~mask) | value
    return tuple(registers)


def validate_destination_instructions(layout, original, natural, expected_setups=8):
    """Pin every recorded store and interleaved next-slot load to real instructions."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_OP_MEM, CS_OP_REG, CS_OP_IMM
    from capstone.x86_const import X86_REG_EAX
    decoder = Cs(CS_ARCH_X86,CS_MODE_32); decoder.detail = True
    setups = 0
    for operation in layout['operations']:
        for code in (original[operation['original_start']:operation['original_end']],
                     natural[operation['candidate_start']:operation['candidate_end']]):
            instructions = list(decoder.disasm(bytes(code),0))
            assert sum(i.size for i in instructions) == len(code), 'incomplete destination instruction decoding'
            stores = [(i.address,i.operands[0].size) for i in instructions
                      if i.mnemonic == 'mov' and i.operands[0].type == CS_OP_MEM]
            assert stores == [(offset,width) for offset,_,width,_ in operation['writes']], 'destination store instruction metadata'
            actual = [dict(offset=i.address,code=i.bytes.hex(),text=i.op_str,move=i.mnemonic)
                      for i in instructions if i.mnemonic == 'mov'
                      and i.operands[0].type == CS_OP_REG and i.operands[0].reg == X86_REG_EAX
                      and i.operands[1].type == CS_OP_IMM and i.address < stores[-1][0]]
            assert actual == operation['interleaved_slot_setup'], 'destination next-slot instruction metadata'
        setups += len(operation['interleaved_slot_setup'])
    assert setups == expected_setups, 'destination next-slot instruction count'


def model(memory, operation, *, unchanged=None):
    assert 0 <= operation['slot'] < 501
    assert len(operation['fields']) == len(operation['writes'])
    if unchanged is not None and not operation['writes']:
        return unchanged, []
    memory = bytearray(memory)
    writes = []
    for field,(_,recorded_address,recorded_width,value) in zip(operation['fields'],operation['writes']):
        origin,stride,width = FIELDS[field]
        address = origin+stride*operation['slot']
        assert (address,width) == (recorded_address,recorded_width)
        value &= (1 << (width*8))-1
        memory[DS+address:DS+address+width] = value.to_bytes(width,'little')
        writes.append((DS+address,width,value))
    return bytes(memory[DS:DS+base.DATA_SIZE]),writes


def assert_computed_registers(operation, result):
    kind = operation['operation']
    registers = result[2]
    if kind == 'actor_destinations.offset':
        actual,expected = registers[NAMES.index('edx')],operation['slot'] * 16
    elif kind == 'actor_slot.index':
        actual,expected = registers[NAMES.index('edx')],operation['slot']
    elif kind == 'actor_enabled.zero':
        actual,expected = (registers[NAMES.index('ebx')] >> 8) & 255,0
    elif kind == 'actor_board.byte':
        actual,expected = registers[NAMES.index('ecx')] & 255,5
    elif kind == 'actor_coordinates.index':
        actual,expected = registers[NAMES.index('ebx')],operation['slot']
    elif kind == 'actor_coordinates.copy':
        actual,expected = registers[NAMES.index('edx')],operation['slot']
    elif kind == 'actor_coordinates.scale4':
        actual,expected = registers[NAMES.index('edx')],operation['slot'] * 4
    elif kind == 'actor_coordinates.scale3':
        actual,expected = registers[NAMES.index('edx')],operation['slot'] * 3
    elif kind == 'actor_coordinates.x_value':
        actual,expected = registers[NAMES.index('esi')],0x24c0
    elif kind == 'actor_tiles.index':
        actual,expected = registers[NAMES.index('ebx')],operation['slot']
    elif kind == 'actor_tiles.copy':
        actual,expected = registers[NAMES.index('edx')],operation['slot']
    elif kind == 'actor_tiles.scale8':
        actual,expected = registers[NAMES.index('edx')],operation['slot'] * 8
    elif kind == 'actor_tiles.scale9':
        actual,expected = registers[NAMES.index('edx')],operation['slot'] * 9
    elif kind == 'actor_tiles.value':
        register,expected = tile_value_output(operation)
        actual = registers[NAMES.index(register)]
    else: return
    assert actual == expected, 'computed actor register result'


def watcher(operations, *, private=False):
    sites = {(0x50000+o['candidate_start'] if private else o['original_start']):o for o in operations}
    visited = set()
    def watch(cpu,address):
        if address not in sites: return
        operation = sites[address]
        for name,mask in operation['live_in_bitmasks'].items():
            actual = cpu.reg_read(base.REGS[NAMES.index(name)]) & mask
            assert actual == operation['live_in_values'][name],(hex(address),name,actual)
        visited.add(address)
    return watch,visited


def context_controls(blob, layout):
    from dataclasses import replace
    from check_encounter_actor import rewrite_fixup
    from check_ripple_stack import mutate_public_byte
    phase = layout['phases'][0]; context = layout['context']; public = context['public']; controls = []
    def bind(b): return v.bind_leaf_details(b,phase['symbol'],v.DATA_OFFSETS,address=phase['address'],code_bindings={})
    def reject(b,message):
        try: bind(b)
        except ValueError as error: assert message in str(error),str(error)
        else: raise AssertionError(message)
    unchanged,changed = rewrite_fixup(blob,lambda f:False,lambda f:f)
    assert not changed and bind(unchanged) == bind(blob)
    for label,site in [('private_prologue',0),('excluded_return',context['size']-1)]:
        reject(mutate_public_byte(blob,public,site),'complete context digest'); controls.append(label)
    _,_,names,_,fixups = v.parsed_leaf_object(blob)
    first = fixups[0]
    other = next(i for i in range(1,len(names)) if i != first.target[1])
    for label,change in [('valid_DATA_target',lambda f:replace(f,target=(2,other))),('frame',lambda f:replace(f,frame=(1,1))),('displacement',lambda f:replace(f,displacement=1)),('relative_DATA',lambda f:replace(f,relative=True))]:
        bad,changed = rewrite_fixup(blob,lambda f:f.offset==first.offset,change); assert changed
        reject(bad,'fixup records'); controls.append(label)
    # The normalized parser discards the public's group, but the raw guard must not.
    bad = bytearray(blob); cursor = 0
    while bad[cursor] != 0x91: cursor += 3+int.from_bytes(bad[cursor+1:cursor+3],'little')
    end = cursor+3+int.from_bytes(bad[cursor+1:cursor+3],'little')
    assert bad[cursor+3] == 2
    bad[cursor+3] = 1; bad[end-1] = (-sum(bad[cursor:end-1])) & 255
    assert v.parsed_leaf_object(bytes(bad)) == v.parsed_leaf_object(blob)
    reject(bytes(bad),'structural OMF metadata'); controls.append('PUBDEF_group')
    attribute = group.CONTEXT_DIGEST_ATTRIBUTES[public]
    digest = getattr(group,attribute); leaf_digest = v.LEAF_CONTEXT_SHA256.pop(public)
    setattr(group,attribute,None)
    try:
        excluded = next(f for f in fixups if not any(p['begin'] <= f.offset < p['end'] for p in layout['phases']))
        reject(mutate_public_byte(blob,public,excluded.offset),'fixup addends')
        controls.append('excluded_addend_without_digests')
    finally:
        setattr(group,attribute,digest); v.LEAF_CONTEXT_SHA256[public] = leaf_digest
    return controls


def _operation_mutation(layout, address):
    """Copy just the mutated operation. Its boundaries stay fixed."""
    from copy import deepcopy
    operations = list(layout['operations'])
    for index, operation in enumerate(operations):
        if operation['original_start'] == address:
            target = deepcopy(operation)
            operations[index] = target
            return dict(layout, operations=operations), target
    raise KeyError(address)


def _immutable_seeds(original):
    """Reuse only frozen input images within one invocation, never executions."""
    original = bytes(original)
    images = {}
    def get(number):
        if number not in images:
            memory, registers = base.seed(original,number)
            images[number] = (bytes(memory), registers)
        return images[number]
    return get


def main(destinations=False, values=False, clobbers=False, offsets=False, eax=False, tail=False):
    assert sum((destinations,values,clobbers,offsets,eax,tail)) <= 1
    mode = 'tail' if tail else 'eax' if eax else 'offsets' if offsets else 'clobbers' if clobbers else 'values' if values else 'destinations' if destinations else 'indexed'
    layout,count,context_size,placed_bytes,DATA_sites,expected_setups = {
        'indexed': (group.INDEXED_LAYOUT,281,30235,4271,318,0),
        'destinations': (group.DESTINATION_LAYOUT,18,31119,250,18,8),
        'values': (group.VALUE_LAYOUT,27,31347,368,27,6),
        'clobbers': (group.CLOBBER_LAYOUT,6,31425,87,6,1),
        'offsets': (group.OFFSET_LAYOUT,29,31450,433,29,0),
        'eax': (group.EAX_LAYOUT,1606,31999,5870,310,0),
        'tail': (group.TILE_TAIL_LAYOUT,388,32087,1387,71,0),
    }[mode]
    private_stack_bytes = 28 if tail else 24
    if tail: assert layout['private_stack_bytes'] == 28
    destinations = mode != 'indexed'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,required=True); parser.add_argument('--build',type=Path,required=True); parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args(); exe = args.exe.read_bytes(); assert hashlib.sha256(exe).hexdigest() == TARGET_SHA256
    validate_operations(layout)
    operations = layout['operations']; assert len(operations) == count
    original = image(exe); seed_case = _immutable_seeds(original)
    _,body,_ = base.bind_production(exe,args.build)
    blob = (args.build/(layout['context']['object']+'.obj')).read_bytes(); bindings = {k:DS+n for k,n in v.DATA_OFFSETS.items()}; fields = {}
    natural,data = v.bind_leaf_details(blob,layout['context']['public'],bindings,address=0x50000,code_bindings=fields)
    assert not fields and len(natural) == context_size and len(data) == 2579
    if destinations: validate_destination_instructions(layout,original,natural,expected_setups)
    begin = group.LAYOUT['original_address']; cases = 0
    seed_registers = seed_case(0)[1]
    # Separate guests for reference and candidate preserve independent runs.
    # Never cache an execution result.
    replays = {}
    if count >= 256:
        for number in (0, 7):
            memory, _ = seed_case(number)
            replays[number] = base.SliceReplay(memory), base.SliceReplay(memory)
    for operation in operations:
        address = operation['original_start']; size = operation['original_end']-address
        candidate = body[address-begin:address-begin+size]
        assert candidate == natural[operation['candidate_start']:operation['candidate_end']]
        for number in (0,7):
            memory,_ = seed_case(number)
            registers = seed_registers if number == 0 else tuple(r ^ 0xffffffff for r in seed_registers)
            ref, trial = replays.get(number, (None, None))
            registers = live(registers,operation)
            expected = model(memory, operation, unchanged=ref.data if ref else None)
            flags = 0x202 if number == 0 else 0xad7
            reference = bytes(original[address:address+size])
            observed = base.execute(memory,registers,flags,reference,address,replay=ref)
            placed = base.execute(memory,registers,flags,candidate,address,replay=trial)
            assert placed == observed and placed[:2] == expected,hex(address)
            assert_computed_registers(operation, observed)
            assert_computed_registers(operation, placed)
            cases += 1
    # The entire partition was checked above. Each mask mutation changes
    # one record, so rerun its production validator on that record alone.
    offset_controls = []
    mutations = {
        'actor_destinations.offset': ('0fbfd0c1e204','0fbfd0c1e203'),
        'actor_slot.index': ('0fbfd0','89c290'),
        'actor_enabled.zero': ('30ff','30db'),
        'actor_board.byte': ('b105','b104'),
        'actor_coordinates.index': ('0fbfd8','89c390'),
        'actor_coordinates.copy': ('89da','89ca'),
        'actor_coordinates.scale4': ('c1e202','c1e201'),
        'actor_coordinates.scale3': ('29da','01da'),
        'actor_coordinates.x_value': ('bec0240000','bec1240000'),
    }
    for operation in operations:
        kind = operation['operation']
        if kind not in mutations: continue
        address = operation['original_start']
        code = body[address-begin:operation['original_end']-begin]
        correct,wrong = (bytes.fromhex(value) for value in mutations[kind])
        assert code == correct
        if kind in ('actor_destinations.offset','actor_slot.index','actor_coordinates.index'):
            changed, setup = _operation_mutation(layout, address)
            setup['live_in_bitmasks']['eax'] = 0xffffffff
            try: validate_operation(setup)
            except AssertionError as error: assert any(message in str(error) for message in ('destination offset input width','coordinate input masks'))
            else: raise AssertionError('Widened AX input mask was accepted')
            offset_controls.append(kind+'_AX_width_mask')
        memory,registers = seed_case(7)
        wrong_result = base.execute(memory,live(registers,operation),0x202,wrong,address)
        try: assert_computed_registers(operation, wrong_result)
        except AssertionError as error: assert 'computed actor register result' in str(error)
        else: raise AssertionError('Wrong actor register computation was accepted')
        offset_controls.append(kind+'_mutation')
    for operation in operations:
        kind = operation['operation']
        if kind not in ('actor_enabled','actor_board'): continue
        address = operation['original_start']
        changed, store = _operation_mutation(layout, address)
        register = 'ebx' if kind == 'actor_enabled' else 'ecx'
        store['live_in_bitmasks'][register] = 0xffffffff
        try: validate_operation(store)
        except AssertionError as error: assert 'actor byte-store input masks' in str(error)
        else: raise AssertionError('Widened byte-store mask was accepted')
        wrong = bytearray(body[address-begin:operation['original_end']-begin])
        assert wrong[0] == 0x88
        wrong[1] ^= 0x20  # BH/BL or CL/CH, retaining the valid memory operand.
        memory,registers = seed_case(7)
        observed = base.execute(memory,live(registers,operation),0x202,bytes(wrong),address)
        assert observed[:2] != model(memory,operation), 'Wrong partial-register source was accepted'
        offset_controls += [kind+'_width_mask',kind+'_partial_register_source']
    for operation in operations:
        kind = operation['operation']
        if not (kind.startswith('actor_coordinates.') or kind == 'saved_actor_positions.x'): continue
        address = operation['original_start']
        changed, target = _operation_mutation(layout, address)
        target['live_in_bitmasks']['edi'] = 0xffffffff
        target['live_in_values']['edi'] = 0
        try: validate_operation(target)
        except AssertionError as error: assert 'coordinate input masks' in str(error)
        else: raise AssertionError('Extra coordinate input mask was accepted')
        offset_controls.append(kind+'_unused_input_mask')
        if kind != 'saved_actor_positions.x': continue
        code = body[address-begin:operation['original_end']-begin]
        assert code[:3] == bytes.fromhex('893495')
        for name,offset,mask in (('coordinate_stride',2,0x40),('coordinate_source',1,8)):
            wrong = bytearray(code);wrong[offset] ^= mask
            memory,registers = seed_case(7)
            observed = base.execute(memory,live(registers,operation),0x202,bytes(wrong),address)
            assert observed[:2] != model(memory,operation), name
            offset_controls.append(name)
    tile_controls = []
    decoder = None
    for operation in operations:
        kind = operation['operation']
        if not kind.startswith('actor_tiles.'): continue
        address = operation['original_start'];code = body[address-begin:operation['original_end']-begin]
        changed, target = _operation_mutation(layout, address)
        target['live_in_bitmasks']['edi'] = 0xffffffff
        target['live_in_values']['edi'] = 0
        if changed['operations'] == operations:
            target['live_in_bitmasks']['esi'] = 0xffffffff
            target['live_in_values']['esi'] = 0
        try: validate_operation(target)
        except AssertionError as error: assert 'tile input masks' in str(error)
        else: raise AssertionError('Widened/extra tile input was accepted')
        memory,registers = seed_case(7)
        inputs = live(registers,operation)
        if kind in ('actor_tiles.index','actor_tiles.copy','actor_tiles.scale8','actor_tiles.scale9','actor_tiles.value'):
            patterns = {
                'actor_tiles.index': ('0fbfd8','89c390'),
                'actor_tiles.copy': ('89da','89ca'),
                'actor_tiles.scale8': ('c1e203','c1e202'),
                'actor_tiles.scale9': ('01da','29da'),
            }
            if kind == 'actor_tiles.value':
                _,value = tile_value_output(operation)
                assert len(code) == 5 and code[-4:] == value.to_bytes(4,'little')
                wrong = code[:-4]+(value+1).to_bytes(4,'little')
            else:
                correct,wrong = (bytes.fromhex(part) for part in patterns[kind])
                assert code == correct
            result = base.execute(memory,inputs,0x202,wrong,address)
            try: assert_computed_registers(operation,result)
            except AssertionError as error: assert 'computed actor register result' in str(error)
            else: raise AssertionError('Wrong tile computation was accepted')
        else:
            from capstone import Cs,CS_ARCH_X86,CS_MODE_32
            if decoder is None:
                decoder = Cs(CS_ARCH_X86,CS_MODE_32);decoder.detail=True
            instruction, = decoder.disasm(bytes(code),0)
            assert instruction.mnemonic == 'mov' and instruction.operands[0].size == 2
            for name,offset,mask in (('tile_stride',instruction.modrm_offset+1,0xc0),
                                     ('tile_word_source',instruction.modrm_offset,8)):
                wrong = bytearray(code);wrong[offset] ^= mask
                result = base.execute(memory,inputs,0x202,bytes(wrong),address)
                assert result[:2] != model(memory,operation), name
                tile_controls.append(name)
        tile_controls.append(kind+'_input_and_code')
    tile_slots = {o['slot'] for o in operations if o['operation'].startswith('actor_tiles.')}
    whole = []; register_differences = flag_differences = 0
    for number in (0,1,0x7fff,0xdeadbeef,0xffffffff):
        memory,registers = seed_case(number)
        watch,visited = watcher(operations)
        reference = bytes(original[begin:begin+len(body)])
        expected = base.execute(memory,registers,0xad7,reference,begin,function=True,full=True,watch=watch)
        assert len(visited) == len(operations)
        watch,visited = watcher(operations)
        placed = base.execute(memory,registers,0xad7,body,begin,function=True,full=True,watch=watch)
        assert placed == expected and len(visited) == len(operations)
        watch,visited = watcher(operations,private=True)
        native = base.execute(memory,registers,0xad7,natural,0x50000,function=True,full=True,watch=watch,stack_bytes=private_stack_bytes)
        if tail: assert native[4] == 28
        assert len(visited) == len(operations) and native[0] == expected[0]
        assert Counter(native[1]) == Counter(expected[1]) and len(native[1]) == 3079
        assert native[1][:501] == expected[1][:501]
        assert native[2][1:] == registers[1:]
        register_differences += native[2] != expected[2]; flag_differences += native[3] != expected[3]
        if tile_controls:
            tile_trace(expected[1],tile_slots);tile_trace(placed[1],tile_slots);tile_trace(native[1],tile_slots)
        whole.append(dict(seed=number,ordered_placed_writes=len(placed[1]),private_writes=len(native[1])))
    if tile_controls:
        from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_OP_MEM,CS_OP_REG,CS_OP_IMM
        decoder = Cs(CS_ARCH_X86,CS_MODE_32);decoder.detail=True
        decoded = list(decoder.disasm(natural,0))
        for slot,offsets,control in (
            (107,(4,6),'volatile_tile_write_order'),
            (112,(10,12),'volatile_tile_mode_six_write_order'),
            (114,(0,2),'volatile_tile_114_write_order'),
            (117,(0,2),'volatile_tile_117_write_order'),
            (128,(10,12),'volatile_tile_128_mode_six_write_order'),
            (146,(4,6),'volatile_tile_146_mixed_profile_order'),
            (159,(6,8),'volatile_tile_159_mixed_profile_order'),
            (164,(4,6),'volatile_tile_164_mixed_profile_order'),
            (178,(10,12),'volatile_tile_178_mode_six_write_order'),
            (183,(10,12),'volatile_tile_183_zero_mode_order'),
        ):
            if slot not in tile_slots: continue
            start = next(i.address for i in decoded if i.mnemonic == 'mov'
                         and i.operands[0].type == CS_OP_REG and i.reg_name(i.operands[0].reg) == 'eax'
                         and i.operands[1].type == CS_OP_IMM and i.operands[1].imm == slot)
            end = next(i.address for i in decoded if i.address > start and i.mnemonic == 'mov'
                       and i.operands[0].type == CS_OP_REG and i.reg_name(i.operands[0].reg) == 'eax'
                       and i.operands[1].type == CS_OP_IMM and i.operands[1].imm == slot+1)
            sites = []
            for displacement in (DS+0x7abc0+n for n in offsets):
                instruction = next(i for i in decoded if start<=i.address<end and i.mnemonic=='mov'
                                   and i.operands[0].type == CS_OP_MEM and i.operands[0].mem.disp == displacement)
                assert instruction.disp_size == 4
                sites.append(instruction.address+instruction.disp_offset)
            wrong = bytearray(natural);a,b = sites
            wrong[a:a+4],wrong[b:b+4] = wrong[b:b+4],wrong[a:a+4]
            memory,registers = seed_case(7)
            correct = base.execute(memory,registers,0xad7,natural,0x50000,function=True,full=True,stack_bytes=private_stack_bytes)
            changed = base.execute(memory,registers,0xad7,bytes(wrong),0x50000,function=True,full=True,stack_bytes=private_stack_bytes)
            assert changed[0] == correct[0] and Counter(changed[1]) == Counter(correct[1])
            try: tile_trace(changed[1],tile_slots)
            except AssertionError as error: assert 'volatile tile write order' in str(error)
            else: raise AssertionError('Reordered volatile tile writes were accepted')
            tile_controls.append(control)
    if tail:
        report = dict(status='PASS',placed_c_bytes=placed_bytes,DATA_sites=DATA_sites,
                      operations=len(operations),operation_cases=cases,whole_cases=whole,
                      private_stack_bytes=28,context_controls=context_controls(blob,layout),
                      tile_controls=tile_controls)
        args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(f'PASS: {placed_bytes} exact C bytes; {DATA_sites} DATA sites; '
              f'{cases} operation cases, {len(whole)} whole traces; 28-byte private frame')
        return
    # Wrong byte/word values and wrong 12-byte coordinate stride must affect the model.
    code_controls = []
    for field,width in ([] if destinations else [('actor_sequence_initial',1),('actor_health',2)]):
        operation = next(o for o in operations if o['fields'] == [field])
        address = operation['original_start']; code = bytearray(body[address-begin:operation['original_end']-begin])
        value = operation['writes'][0][3]
        assert code[-width:] == value.to_bytes(width,'little')
        code[-width] ^= 1
        memory,registers = seed_case(7); actual = base.execute(memory,live(registers,operation),0x202,bytes(code),address)
        assert actual[0] != model(memory,operation)[0]; code_controls.append(field+'_value')
    operation = next(o for o in operations if ('eax' in o['live_in_bitmasks'] if destinations else len(o['fields']) == 2))
    address = operation['original_start']; code = bytearray(body[address-begin:operation['original_end']-begin])
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32
    decoder = Cs(CS_ARCH_X86,CS_MODE_32); decoder.detail = True
    shift = 4 if destinations else 2
    instruction = next(i for i in decoder.disasm(bytes(code),0) if i.mnemonic == 'shl' and i.bytes[-1] == shift)
    code[instruction.address+instruction.size-1] = shift-1
    memory,registers = seed_case(7); actual = base.execute(memory,live(registers,operation),0x202,bytes(code),address)
    assert actual[0] != model(memory,operation)[0]; code_controls.append('destination_stride' if destinations else 'saved_position_stride')
    if destinations:
        # A destination store must consume its actual zero register.
        operation = operations[0]; address = operation['original_start']
        code = bytearray(body[address-begin:operation['original_end']-begin])
        from capstone import CS_OP_MEM
        instruction = next(i for i in decoder.disasm(bytes(code),0) if i.mnemonic == 'mov' and i.operands[0].type == CS_OP_MEM)
        code[instruction.address+instruction.modrm_offset] ^= 8  # select a different poisoned source register
        memory,registers = seed_case(7)
        actual = base.execute(memory,live(registers,operation),0x202,bytes(code),address)
        assert actual[0] != model(memory,operation)[0]; code_controls.append('destination_zero_register')
    if expected_setups:
        # Some compiler intervals also set the next slot. That EAX result is observable.
        operation = next(o for o in operations if o['interleaved_slot_setup'])
        address = operation['original_start']; code = bytearray(body[address-begin:operation['original_end']-begin])
        setup = operation['interleaved_slot_setup'][0]; code[setup['offset']+1] ^= 1
        memory,registers = seed_case(7); registers = live(registers,operation)
        reference = base.execute(memory,registers,0x202,body[address-begin:operation['original_end']-begin],address)
        actual = base.execute(memory,registers,0x202,bytes(code),address)
        assert actual[0:2] == reference[0:2] and actual[2] != reference[2]
        code_controls.append('interleaved_next_slot')
    from copy import deepcopy
    metadata_controls = []
    if destinations:
        # Challenge every setup record, including the later actor-106 record.
        for pos,operation in enumerate(operations):
            if not operation['interleaved_slot_setup']: continue
            for key in ('missing','offset','code','text','move'):
                changed = deepcopy(layout); record = changed['operations'][pos]['interleaved_slot_setup']
                if key == 'missing': record.clear()
                elif key == 'offset': record[0][key] += 1
                else: record[0][key] += 'x'
                try: validate_destination_instructions(changed,original,natural,expected_setups)
                except AssertionError as error: assert 'next-slot instruction' in str(error),str(error)
                else: raise AssertionError('Destination setup metadata mutation escaped')
                metadata_controls.append(f'next_slot_{pos}_{key}')
        changed = deepcopy(layout); changed['operations'][0]['writes'][0][0] += 1
        try: validate_destination_instructions(changed,original,natural,expected_setups)
        except AssertionError as error: assert 'store instruction metadata' in str(error),str(error)
        else: raise AssertionError('Destination store-offset metadata mutation escaped')
        metadata_controls.append('store_instruction_offset')
    for label,change,message in [
        ('missing_destination_field' if destinations else 'missing_saved_Y',lambda o:(o['fields'].pop(),o['writes'].pop()),'operation fields'),
        ('operation_partition_gap',lambda o:o.update(original_end=o['original_end']-1,candidate_end=o['candidate_end']-1),'partition')]:
        changed = deepcopy(operations)
        change(changed[0] if destinations else next(o for o in changed if o['operation'] == 'saved_actor_positions'))
        try: validate_operations(dict(operations=changed,phases=layout['phases']))
        except AssertionError as error: assert message in str(error),str(error)
        else: raise AssertionError('Metadata mutation escaped: '+label)
        metadata_controls.append(label)
    operation = deepcopy(next(o for o in operations if o['live_in_bitmasks'].get('eax',0) & 1))
    required_bit = operation['live_in_values']['eax'] & 1
    operation['live_in_bitmasks']['eax'] &= ~1; operation['live_in_values']['eax'] &= ~1
    memory,_ = seed_case(7); registers = [r ^ 0xffffffff for r in seed_registers]
    # Oppose the omitted bit explicitly, including even slot numbers such as104.
    registers[0] = (registers[0] & ~1) | (required_bit ^ 1)
    address = operation['original_start']; code = body[address-begin:operation['original_end']-begin]
    actual = base.execute(memory,live(registers,operation),0x202,code,address)
    assert actual[0] != model(memory,operation)[0]; metadata_controls.append('omitted_AX_bit')
    report = dict(status='PASS',placed_c_bytes=placed_bytes,DATA_sites=DATA_sites,operations=len(operations),runs=len(layout['phases']),operation_cases=cases,whole_cases=whole,private_register_difference_cases=register_differences,private_flag_difference_cases=flag_differences,context_controls=context_controls(blob,layout),code_controls=code_controls,offset_controls=offset_controls,tile_controls=tile_controls,scope='Independent typed field/slot/width/value and computed-offset models with poisoned unused register bits; original and placed operation DATA/write traces/registers/flags agree. Five whole original/placed runs preserve 3079 ordered writes and all selected entry contracts. Whole private C checks final DATA, write multiset, saved registers and the same masked entries; private raw EAX/flags and full store-order equivalence are not required. No whole-routine byte-exact C claim.')
    report['metadata_controls'] = metadata_controls
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: {placed_bytes} exact C bytes; {DATA_sites} DATA sites; '
          f'{cases} operation cases, {len(whole)} whole traces; report: {args.output}')


if __name__ == '__main__': main()
