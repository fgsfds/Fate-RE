"""Check board panning placement, frame state and ordered volatile accesses."""
import json
from struct import pack, pack_into, unpack_from
import sys

from bind_board_panning_sections import DATA,SECTIONS,verify_context,bind_section
from compare_exe import TARGET_SHA256
from pathlib import Path
from hashlib import sha256
import argparse
DATA_BIAS=0x80000
checksum=lambda b:sha256(b).hexdigest()
ENTRY,LO,HI=0x2a56e,0x25b,0x35d
PHASES={'update_board_wall_x':(0x25b,0x2c6),'update_board_wall_y':(0x2c6,0x2ef),'update_board_sprite_angles':(0x2ef,0x321),'update_board_floor_pan':(0x321,0x35d)}
from check_start_hook import DS, image
from le_fixups import pointer_range


from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)
from verify_c_leaf import bind_leaf_details

FRAME, PRIVATE, CALLER = 0x3fe100, 0x3fe500, 0x3fe800
GUARD, FRAME_SIZE = 16, 0x2c
REG = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
           edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
           ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
INITIAL = dict(eax=0xfedc0123, ebx=0xaefb6427, ecx=0x13579ab1, edx=0xf123503c,
               esi=0x182af9b3, edi=0x2d10a55c, ebp=0x1877b8c9, flags=0x8d7)
LIMIT = 0xffffffff
SECTORS = ((1,3), (4,0), (6,2), (0,1), (8,3), (-32768,0))
ANGLES = (0xfff9, 0x07fa, 0x0101, 0x07ff, 0x8403, 0x0fd1, 0xffff, 0x8111)
WALLS = 12

TABLES = {short: DS + DATA['_board_panning_' + name] for short, name in (
    ('sectors', 'sectors'), ('walls', 'walls'), ('sprites', 'sprites'), ('clock', 'clock'),
    ('n_x', 'wall_x_count'), ('n_y', 'wall_y_count'), ('n_sprite', 'sprite_count'),
    ('n_floor', 'floor_count'), ('list_x', 'wall_x_sectors'), ('list_y', 'wall_y_walls'),
    ('list_sprite', 'sprites_to_rotate'), ('list_floor', 'floor_sectors'),
)}
LOOPS = tuple(PHASES)
CASES = (
    dict(name='empty signed counts', clock=0x8123eb55, counts=(0, -32768, -1, 0),
         lists=((), (), (), ())),
    dict(name='all loops active with overlapping walls and byte wrap', clock=0x7abc03fc,
         counts=(4, 4, 5, 3), lists=((0, 1, 4, 2), (0, 2, 2, 10), (0, 1, 3, 6, 1), (1, 0, 4))),
    dict(name='negative clock and full wall-end carry', clock=0xfedc0123, ebx=0xffff1234,
         counts=(2, 3, 4, 4), lists=((3, 5), (1, 4, 11), (2, 4, 5, 7), (3, 2, 0, 3))),
    dict(name='single iteration and zero clock', clock=0,
         counts=(1, 1, 1, 1), lists=((1,), (11,), (0,), (4,))),
)
CLOBBERED = (
    ('eax', 'ebx', 'edx', 'esi', 'edi', 'flags'),
    ('eax', 'edx', 'edi', 'flags'),
    ('eax', 'edx', 'edi', 'flags'),
    ('eax', 'ebx', 'edx', 'edi', 'flags'),
)


def input_data(case):
    tables = dict(clock=bytearray(pack('<I', case['clock'])),
                  sectors=bytearray(b'\x12' * (40 * len(SECTORS))),
                  walls=bytearray(b'\x34' * (32 * WALLS)),
                  sprites=bytearray(b'\x56' * (44 * len(ANGLES))))
    for index, values in enumerate(SECTORS):
        pack_into('<hh', tables['sectors'], 40 * index, *values)
    for index, value in enumerate(ANGLES):
        pack_into('<H', tables['sprites'], 44 * index + 28, value)
    for suffix, count, series in zip(('x','y','sprite','floor'), case['counts'], case['lists']):
        tables['n_' + suffix] = bytearray(pack('<h', count))
        tables['list_' + suffix] = bytearray(b'\x6f' * 32)
        assert len(series) == max(0, count)
        for index, value in enumerate(series):
            pack_into('<h', tables['list_' + suffix], 2 * index, value)
    frame = bytearray(b'\xa6' * (2 * GUARD + FRAME_SIZE))
    for offset in range(0, FRAME_SIZE, 4):
        pack_into('<I', frame, GUARD+offset, (0x12345678 ^ offset * 0x1010758) & LIMIT)
    return tables, frame


def oracle(case, beginning):
    source, frame = beginning
    tables = {name: backing.copy() for name, backing in source.items()}
    frame = frame.copy()
    writes = []
    stages = []
    clock = case['clock']
    pan = (int.from_bytes(pack('<I', clock), 'little', signed=True) >> 2) & 255

    def mutate(name, at, kind, value):
        if name == 'frame':
            backing, address = frame, FRAME
            displacement = GUARD
        else:
            backing, address = tables[name], TABLES[name]
            displacement = 0
        encoded = pack('<'+kind, value)
        backing[at+displacement:at+displacement+len(encoded)] = encoded
        writes.append((address+at, len(encoded), value))

    def stage():
        stages.append(dict(frame=frame.copy(), tables={k:v.copy() for k,v in tables.items()},
                           writes=writes.copy()))
        writes.clear()

    for sector in case['lists'][0]:
        first, count = SECTORS[sector]
        carry = case.get('ebx', INITIAL['ebx']) & 0xffff0000
        end_full = ((first & 0xffff) + (carry | (count & 0xffff))) & LIMIT
        end = int.from_bytes(pack('<H', end_full & 0xffff), 'little', signed=True)
        mutate('frame', 0x18, 'I', sector)
        mutate('frame', 0x28, 'I', first & 0xffff)
        mutate('frame', 0x1c, 'I', end_full)
        for wall in range(first, end):
            assert 0 <= wall < WALLS
            mutate('walls', 32 * wall + 24, 'B', pan)
    stage()
    for wall in case['lists'][1]:
        mutate('walls', 32 * wall + 25, 'B', ~clock & 255)
    stage()
    for sprite in case['lists'][2]:
        offset = 44 * sprite + 28
        angle = (unpack_from('<H', tables['sprites'], offset)[0] + 12) & 0xffff
        mutate('sprites', offset, 'H', angle)
        mutate('sprites', offset+1, 'B', (angle >> 8) & 7)
    stage()
    for sector in case['lists'][3]:
        mutate('sectors', 40 * sector + 30, 'B', pan)
        mutate('sectors', 40 * sector + 31, 'B', pan)
    stage()
    return stages


def stage_run(memory, code, name, registers, source, frame, expected, private, index):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0, len(memory))
    machine.mem_write(0, memory)
    lo, hi = PHASES[name]
    address = PRIVATE if private else ENTRY + lo
    start, stop = address, ENTRY + hi
    machine.mem_write(address, code)
    machine.mem_write(FRAME-GUARD, bytes(frame))
    for table in source:
        machine.mem_write(TABLES[table], bytes(source[table]))
    before = registers.copy()
    guard = expected['frame'].copy()
    if private:
        assert code.endswith(b'\xc3')
        start, stop = CALLER, CALLER+5
        before['esp'] = FRAME+4
        machine.mem_write(start, b'\xe8' + pack('<i', address-stop))
        pack_into('<I', guard, GUARD, stop)
        if index == 0:
            assert code.startswith(b'\x51') and code.endswith(b'\x59\xc3')
            pack_into('<I', guard, GUARD-4, before['ecx'])
    for register, value in before.items():
        machine.reg_write(REG[register], value)
    writes = []
    reads = []
    y_flags = []
    y_store = PRIVATE+0x18 if private else ENTRY+0x2de

    def watch_store(uc, access, at, size, value, data):
        if (FRAME+4 <= at < FRAME+FRAME_SIZE or
                any(TABLES[n] <= at < TABLES[n]+len(source[n]) for n in source)):
            writes.append((at, size, value))

    def watch_read(uc, access, at, size, value, data):
        if (FRAME+4 <= at < FRAME+FRAME_SIZE or
                any(TABLES[n] <= at < TABLES[n]+len(source[n]) for n in source)):
            reads.append((at, size))

    def trace(uc, pc, size, data):
        if index == 1 and pc == y_store:
            y_flags.append(uc.reg_read(UC_X86_REG_EFLAGS))

    machine.hook_add(UC_HOOK_CODE, trace)
    machine.hook_add(UC_HOOK_MEM_READ, watch_read)
    machine.hook_add(UC_HOOK_MEM_WRITE, watch_store)
    machine.emu_start(start, stop, count=3000)
    assert machine.reg_read(UC_X86_REG_EIP) == stop
    observed = {register: machine.reg_read(reg) for register,reg in REG.items()}
    assert observed['esp'] == before['esp']
    assert all(observed[name] == value for name,value in before.items()
               if name not in CLOBBERED[index]), (index, observed, before)
    assert machine.mem_read(FRAME-GUARD, len(guard)) == guard, index
    for name, backing in expected['tables'].items():
        assert machine.mem_read(TABLES[name], len(backing)) == backing, (index, name)
    assert writes == expected['writes'], (index, writes, expected['writes'])
    return dict(registers=observed, ordered_writes=writes, ordered_reads=reads,
                y_pre_compare_flags=y_flags, projected_frame=bytes(guard[GUARD+4:]).hex(),
                tables={name:checksum(blob) for name,blob in expected['tables'].items()})


def main(exe,obj_path,pulse,planes,primitives):
    reference=exe.read_bytes()
    assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+3579]
    assert checksum(owner)=='9603ca90099c9605974076a19056f6628559730d91471827db2aad2619b897e7'
    from le_fixups import read_le_fixups
    from verify_c_leaf import verify_leaf_relocations
    pointers=read_le_fixups(reference)['pointers']
    obj=obj_path.read_bytes()
    verify_context(obj)
    mixed=bytearray(owner[LO:HI]);placed_refs=pointer_range(pointers,ENTRY+LO,HI-LO)
    for symbol,a,b,address in SECTIONS:
        code,refs=bind_section(obj,symbol,address,{})
        assert code==owner[address-ENTRY:address-ENTRY+len(code)]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        offset=address-ENTRY-LO
        mixed[offset:offset+len(code)]=code
        placed_refs={at:value for at,value in placed_refs.items() if not offset<=at<offset+len(code)}
        placed_refs.update({offset+at:target+DATA_BIAS for at,target in refs.items()})
    from importlib import import_module
    for module,path in (('bind_board_pulse_sections',pulse),('bind_board_pulse_planes',planes),
                        ('bind_board_pulse_primitives',primitives)):
        binder=import_module(module);extra=path.read_bytes()
        for symbol,a,b,address in binder.SECTIONS:
            if not ENTRY+LO<=address<ENTRY+HI:continue
            code,refs=binder.bind_section(extra,symbol,address,{})
            assert code==owner[address-ENTRY:address-ENTRY+len(code)]
            verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
            offset=address-ENTRY-LO
            mixed[offset:offset+len(code)]=code
            placed_refs={at:value for at,value in placed_refs.items() if not offset<=at<offset+len(code)}
            placed_refs.update({offset+at:target+DATA_BIAS for at,target in refs.items()})
    placed_code=load(mixed,placed_refs)
    original_code = load(owner[LO:HI], pointer_range(pointers, ENTRY+LO, HI-LO))
    memory = image(reference)
    contexts = {}
    for name in LOOPS:
        code, refs = bind_leaf_details(obj, name + '_', DATA, address=PRIVATE)
        contexts[name] = load(code, {at: value+DATA_BIAS for at,value in refs.items()})
    replays = []
    y_flags_difference_observed = False
    for case in CASES:
        beginning = input_data(case)
        expected = oracle(case, beginning)
        tables, frame = beginning
        registers = dict(INITIAL, esp=FRAME, ebx=case.get('ebx', INITIAL['ebx']))
        stages = []
        for index,name in enumerate(LOOPS):
            lo, hi = PHASES[name]
            phase = slice(lo-LO, hi-LO)
            args = (name, registers, tables, frame, expected[index])
            pinned = stage_run(memory, original_code[phase], *args, private=False, index=index)
            placed = stage_run(memory, placed_code[phase], *args, private=False, index=index)
            private = stage_run(memory, contexts[name], *args, private=True, index=index)
            assert pinned == placed
            for key in ('ordered_reads', 'ordered_writes', 'projected_frame', 'tables'):
                assert pinned[key] == private[key], (name, key)
            assert pinned['registers']['flags'] == private['registers']['flags']
            assert pinned['registers']['eax'] == private['registers']['eax']
            assert pinned['registers']['edi'] == private['registers']['edi']
            if index in (1, 2):
                assert {r:v for r,v in pinned['registers'].items() if r != 'esp'} == {
                    r:v for r,v in private['registers'].items() if r != 'esp'}
            if index == 1 and pinned['y_pre_compare_flags'] != private['y_pre_compare_flags']:
                y_flags_difference_observed = True
            if index == 3:
                assert pinned['registers']['ebx'] & 0xffffff00 == registers['ebx'] & 0xffffff00
            registers = pinned['registers']
            tables, frame = expected[index]['tables'], expected[index]['frame']
            stages.append(dict(phase=name, original=pinned, placed=placed, private=private))
        replays.append(dict(name=case['name'], stages=stages))
    assert y_flags_difference_observed

    print('PASS:252 exact C bytes,20 DATA;16 original/placed/private triples;volatile access order and Y flag deadness')

def load(code,refs):
    result=bytearray(code)
    for at,target in refs.items():pack_into('<I',result,at,target)
    return bytes(result)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    for name in ('pulse','planes','primitives'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    main(args.exe,args.obj,args.pulse,args.planes,args.primitives)
