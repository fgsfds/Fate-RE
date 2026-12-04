"""Replay moving sectors, floor waves and player attachments through actual C placements."""
import json
from struct import pack, pack_into, unpack_from

from bind_board_moving_sections import DATA,FUNCTIONS,PUBLICS,SECTIONS,verify_context,bind_section
from compare_exe import TARGET_SHA256
from hashlib import sha256
from pathlib import Path
import argparse
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations
ENTRY,LO,HI=0x2a56e,0x35d,0x588
checksum=lambda b:sha256(b).hexdigest()
from check_start_hook import DS, image
from le_fixups import pointer_range
CALLBACKS={'dragpoint_':(0x52822,173,'2286d6115632569516791441974ff02933361c08647408d2c7c4a560d3458239',10),'setsprite_':(0x506f6,98,'a3639222a5739cffd89d6abd47e69ec50df8e1827f4eb45baf0e4f3e4f28c7f8',5)}
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)

FRAME, PRIVATE, CALLER = 0x3fe100, 0x3fe400, 0x3fe800
GUARD, FRAME_SIZE = 16, 0x2c
DRAG, SETSPRITE = CALLBACKS['dragpoint_'][0], CALLBACKS['setsprite_'][0]
UPDATESECTOR, CHANGESECTOR = 0x542c4, 0x50bc3
REG = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
           edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
           ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
INITIAL = dict(eax=0xfedc0123, ebx=0x13578642, ecx=0x5d603616, edx=0xf5112233,
               esi=0x182af9b3, edi=0x2d10a55c, ebp=0x1877b8c9, flags=0x8d7)
ADDR = {name.removeprefix('_board_moving_'): DS+offset for name, offset in DATA.items()}
LIMIT = 0xffffffff
WALLS, SECTORS, SPRITES = 6, 4, 6
D = 0xa9
CASES = (
    dict(name='negative moving-sector count', count=-1, sectors=(), head=-1,
         prev=(0, 2, 3), links=(-1,-1,-1), clock=0xfeed1234),
    dict(name='signed limits and wrap with real callbacks', count=2, sectors=(1,2), head=0,
         prev=(1,0,2), links=(1,2,-1), clock=0x77342189, real=True),
    dict(name='callback resets sprite, angle and next player', count=1, sectors=(1,), head=0,
         prev=(1,1,1), links=(1,-1,-1), clock=0xfff80123, mutate=True,
         min_y=(130,-100), max_x=(-70,0x7fffffff)),
    dict(name='empty player list after moving walls', count=1, sectors=(2,), head=-32768,
         prev=(1,0,1), links=(-1,-1,-1), clock=0, real=True),
)


def load(code, refs):
    data = bytearray(code)
    for at, to in refs.items():
        pack_into('<I', data, at, to)
    return bytes(data)


def get(array, offset, kind):
    return unpack_from('<'+kind, array, offset)[0]


def i32(value):
    return unpack_from('<i', pack('<I', value & LIMIT))[0]


def numbers(kind, values, span, fill=0x41):
    data = bytearray(bytes([fill]) * span)
    pack_into('<'+str(len(values))+kind, data, 0, *values)
    return data


def initial(case):
    arrays = {
        'count': numbers('h',(case['count'],),2),
        'sector_list': numbers('h',case['sectors'],32),
        'dx': numbers('h',(-22,21),32), 'dy': numbers('h',(25,-19),32),
        'min_x': numbers('i',(-100,-0x7ffffffd),64),
        'max_x': numbers('i',case.get('max_x',(100,0x7fffffff)),64),
        'min_y': numbers('i',case.get('min_y',(-100,-100)),64),
        'max_y': numbers('i',(100,12),64),
        'floor_base': numbers('i',(0x7fffffc2,-0x7fffffd9),64),
        'actor_clock': numbers('I',(case['clock'],),4),
        'sine': numbers('h',tuple((n*113)%32768 - 16384 for n in range(2048)),4096),
        'first_player': numbers('h',(case['head'],),2),
        'next_player': numbers('h',case['links'],32),
        'player_sector': numbers('h',case['prev'],32),
        'player_sprite': numbers('h',(1,2,3),32),
        'player_angle': numbers('H',(0xff32,0x07a7,0x12ac),32),
        'player_x': numbers('i',(0x7ffffff9,3,-0x7fffffff),64),
        'player_y': numbers('i',(-0x7ffffff0,6,93),64),
        'player_z': numbers('I',(0xfffffe12,0,0x7ffffffe),64),
        'walls': bytearray(bytes([D])*(32*WALLS)),
        'sectors': bytearray(bytes([D])*(40*SECTORS)),
        'sprites': bytearray(bytes([D])*(44*SPRITES)),
    }
    for wall, position in enumerate(((-80,102),(115,-21),(34,13),
                                      (0x7ffffff8,5),(70,-4),(19,2))):
        lo,hi = (0,3) if wall<3 else (3,6)
        following = wall+1 if wall+1 < hi else lo
        pack_into('<iihh', arrays['walls'], 32*wall, *position, following, -1)
    for sector, wallrange in enumerate(((0,0),(0,3),(3,3),(0,0))):
        pack_into('<hh', arrays['sectors'], 40*sector, *wallrange)
    for sprite in range(SPRITES):
        pack_into('<h', arrays['sprites'], 44*sprite+24, 1)
    frame = bytearray(bytes([D]) * (FRAME_SIZE + 2*GUARD))
    return arrays, frame


def oracle(case, arrays, frame):
    state = {name: blob.copy() for name,blob in arrays.items()}
    frame = frame.copy()
    traces = []
    slot_writes = []
    width_carry = INITIAL['esi'] & 0xffff0000

    def scalar(name, index, kind='h'):
        return get(state[name], index*(2 if kind=='h' or kind=='H' else 4), kind)

    def save_slot(offset, value):
        pack_into('<I',frame,GUARD+offset,value)
        slot_writes.append((FRAME+offset,4,value))

    def store(name, index, value, kind='h'):
        if name in ('dx','dy'):
            slot_writes.append((ADDR[name]+2*index,2,value&0xffff))
        pack_into('<'+kind, state[name], index*(2 if kind=='h' or kind=='H' else 4), value)

    for index,sector in enumerate(case['sectors']):
        first, count = unpack_from('<hh', state['sectors'], 40*sector)
        end = first + count
        assert end <= WALLS
        save_slot(0x18,sector)
        save_slot(0x28,first)
        save_slot(0x1c,(end+width_carry)&LIMIT)
        x,y = unpack_from('<ii', state['walls'], 32*first)
        for axis, position in (('x',x),('y',y)):
            if i32(position+scalar('d'+axis,index)) < scalar('min_'+axis,index,'i'):
                store('d'+axis,index,16)
        for axis, position in (('x',x),('y',y)):
            if i32(position+scalar('d'+axis,index)) > scalar('max_'+axis,index,'i'):
                store('d'+axis,index,-16)
        save_slot(0xc,first)
        for wall in range(first,end):
            x,y = unpack_from('<ii',state['walls'],32*wall)
            x = i32(x + scalar('dx', index))
            y = i32(y + scalar('dy', index))
            traces.append(('dragpoint', wall, x, y))
            pack_into('<ii',state['walls'],32*wall,x,y)
            save_slot(0xc,wall+1)
        wave = scalar('sine',(case['clock']<<4)&2047) >> 3
        pack_into('<i',state['sectors'],40*sector+8,i32(scalar('floor_base',index,'i')+wave))
        player = case['head']
        save_slot(0x24,player & 0xffff)
        width_carry = 0
        while player >= 0:
            if scalar('player_sector',player) == sector:
                x = i32(scalar('player_x',player,'i')+scalar('dx',index))
                y = i32(scalar('player_y',player,'i')+scalar('dy',index))
                z = i32(scalar('player_z',player,'i')+0x2000)
                store('player_x',player,x,'i')
                store('player_y',player,y,'i')
                sprite = scalar('player_sprite',player)
                traces.append(('setsprite',sprite,x,y,z))
                pack_into('<iii',state['sprites'],sprite*44,x,y,z)
                if case.get('real'):
                    new_sector = 2 if sprite==1 else 1
                    traces.append(('updatesector',x,y,new_sector))
                    if new_sector != 1:
                        traces.append(('changespritesect',sprite,new_sector))
                        pack_into('<h',state['sprites'],sprite*44+24,new_sector)
                if case.get('mutate') and sprite == 1:
                    store('player_sprite',0,5)
                    store('player_angle',0,0xbbcd,'H')
                    store('next_player',0,2)
                target = scalar('player_sprite',player)
                pack_into('<H',state['sprites'],target*44+28,scalar('player_angle',player,'H'))
            player = scalar('next_player',player)
            save_slot(0x24,player & 0xffff)
    return state,frame,traces,slot_writes


def replay(memory, code, case, *, address=ENTRY+LO, private_saves=()):
    emu = Uc(UC_ARCH_X86, UC_MODE_32)
    emu.mem_map(0,len(memory))
    emu.mem_write(0,memory)
    emu.mem_write(address,code)
    arrays, frame = initial(case)
    for table,backing in arrays.items():
        emu.mem_write(ADDR[table],bytes(backing))
    emu.mem_write(FRAME-GUARD,bytes(frame))
    state, full_frame, want, expected_slots = oracle(case,arrays,frame)
    private = address == PRIVATE
    start, stop = (CALLER,CALLER+5) if private else (address,ENTRY+HI)
    esp = FRAME+4 if private else FRAME
    before = dict(INITIAL,esp=esp)
    for name,value in before.items():
        emu.reg_write(REG[name],value)
    if private:
        emu.mem_write(CALLER,b'\xe8'+pack('<i',address-stop))
        pack_into('<I',full_frame,GUARD,stop)
        for pos, name in enumerate(private_saves, 1):
            pack_into('<I',full_frame,GUARD-4*pos,before[name])

    events, frames, returns, slots = [], [], [], []
    def read(register):
        return emu.reg_read(REG[register])

    def word(at):
        return unpack_from('<I',emu.mem_read(at,4))[0]

    def early_return(sp):
        emu.reg_write(UC_X86_REG_EIP,word(sp))
        emu.reg_write(UC_X86_REG_ESP,sp+4)

    def hook(uc,pc,size,data):
        sp = read('esp')
        if returns and pc == returns[-1][0]:
            _,old_sp,prior = returns.pop()
            assert sp == old_sp+4
            observed = {name:read(name) for name in prior}
            assert prior == observed, (pc,prior,observed)
            frames.append((sp,observed))
        if pc in (DRAG,SETSPRITE):
            keep = ('esi','edi','ebp') + (('ecx',) if pc==DRAG else ())
            returns.append((word(sp),sp,{name:read(name) for name in keep}))
            eax,x,y = read('eax'), i32(read('edx')), i32(read('ebx'))
            if pc==DRAG:
                events.append(('dragpoint',eax,x,y))
            else:
                z = i32(read('ecx'))
                events.append(('setsprite',eax,x,y,z))
            if not case.get('real'):
                if pc==DRAG:
                    uc.mem_write(ADDR['walls']+eax*32,pack('<ii',x,y))
                else:
                    uc.mem_write(ADDR['sprites']+eax*44,pack('<iii',x,y,z))
                    if case.get('mutate') and eax==1:
                        uc.mem_write(ADDR['player_sprite'],pack('<h',5))
                        uc.mem_write(ADDR['player_angle'],pack('<H',0xbbcd))
                        uc.mem_write(ADDR['next_player'],pack('<h',2))
                    uc.reg_write(UC_X86_REG_ECX,0x52842355)
                for reg,value in (('eax',0x7a3e9999),('edx',0xe5552661),('ebx',0xc5558267)):
                    uc.reg_write(REG[reg],value)
                early_return(sp)
        elif pc==UPDATESECTOR:
            x,y = i32(read('eax')),i32(read('edx'))
            sprite = read('edi')
            dest = read('ebx')
            new_sector = 2 if sprite==1 else 1
            events.append(('updatesector',x,y,new_sector))
            uc.mem_write(dest,pack('<h',new_sector))
            early_return(sp)
        elif pc==CHANGESECTOR:
            sprite,sector = read('eax'),read('edx')
            events.append(('changespritesect',sprite,sector))
            uc.mem_write(ADDR['sprites']+44*sprite+24,pack('<h',sector))
            uc.reg_write(UC_X86_REG_EAX,0)
            early_return(sp)

    def observe_slot(uc,access,address,size,value,data):
        if (FRAME+4 <= address < FRAME+FRAME_SIZE or
                any(ADDR[name] <= address < ADDR[name]+len(arrays[name]) for name in ('dx','dy'))):
            slots.append((address,size,value))

    emu.hook_add(UC_HOOK_CODE,hook)
    emu.hook_add(UC_HOOK_MEM_WRITE,observe_slot)
    emu.emu_start(start,stop,count=10000)
    assert emu.reg_read(UC_X86_REG_EIP)==stop
    assert not returns and events==want,(case['name'],events,want)
    assert slots == expected_slots, (case['name'],slots,expected_slots)
    assert read('esp')==esp
    if private:
        assert read('ebp')==before['ebp']
    # RET address and private register saves are explicit. Nested callbacks may
    # use lower stack locations, so compare the live frame and upper guard.
    assert emu.mem_read(FRAME,FRAME_SIZE+GUARD)==full_frame[GUARD:]
    for table,backing in state.items():
        assert emu.mem_read(ADDR[table],len(backing))==backing,(case['name'],table)
    return dict(registers={name:read(name) for name in REG},callbacks=events,slot_writes=slots,
                preserved_callbacks=frames,frame=bytes(full_frame[GUARD+4:]).hex(),
                guards={table:checksum(backing) for table,backing in state.items()})



def main(exe,obj_path,field_path,pulse_path):
    reference=exe.read_bytes()
    assert checksum(reference)==TARGET_SHA256
    owner=reference[ENTRY+0x25600:ENTRY+0x25600+3579]
    assert checksum(owner)=='9603ca90099c9605974076a19056f6628559730d91471827db2aad2619b897e7'
    from le_fixups import read_le_fixups
    pointers=read_le_fixups(reference)['pointers']
    for address,length,digest,count in CALLBACKS.values():
        assert checksum(reference[address+0x25600:address+0x25600+length])==digest
        assert len(pointer_range(pointers,address,length))==count
    original_code=load(owner[LO:HI],pointer_range(pointers,ENTRY+LO,HI-LO))
    mixed=bytearray(owner[LO:HI]);placed_refs=pointer_range(pointers,ENTRY+LO,HI-LO)
    from importlib import import_module
    total=0
    for module,path in (('bind_board_moving_sections',obj_path),('bind_board_moving_fields',field_path),
                        ('bind_board_pulse_sections',pulse_path)):
        binder=import_module(module);obj=path.read_bytes()
        binder.verify_context(obj)
        for symbol,a,b,address in binder.SECTIONS:
            if not ENTRY+LO<=address<ENTRY+HI:continue
            code,refs=binder.bind_section(obj,symbol,address,{})
            assert code==owner[address-ENTRY:address-ENTRY+len(code)]
            verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
            offset=address-ENTRY-LO;total+=len(code)
            mixed[offset:offset+len(code)]=code
            placed_refs={at:value for at,value in placed_refs.items() if not offset<=at<offset+len(code)}
            placed_refs.update({offset+at:target+0x80000 for at,target in refs.items()})
    assert total==465
    placed=load(mixed,placed_refs);assert placed==original_code
    obj=obj_path.read_bytes()
    private,refs=bind_leaf_details(obj,PUBLICS[0],DATA,address=PRIVATE,functions=FUNCTIONS)
    private=load(private,{at:target+0x80000 for at,target in refs.items()})
    assert private.startswith(b'\x55\x83\xec\x04') and private.endswith(b'\x83\xc4\x04\x5d\xc3')
    memory=image(reference)
    for case in CASES:
        pin=replay(memory,original_code,case)
        mixed_run=replay(memory,placed,case)
        private_run=replay(memory,private,case,address=PRIVATE,private_saves=('ebp',))
        assert pin==mixed_run
        for key in ('callbacks','slot_writes','frame','guards'):
            # Private stack-only parameter homes can differ; replay() already
            # validates their projected real fields against its independent oracle.
            if key!='slot_writes':assert private_run[key]==pin[key],(case['name'],key)
    print('PASS:465 exact C bytes,38 DATA and2relative calls;4original/placed/private movement oracle triples;real callbacks with nested stubs')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    parser.add_argument('--fields',type=Path,required=True);parser.add_argument('--pulse',type=Path,required=True)
    args=parser.parse_args()
    main(args.exe,args.obj,args.fields,args.pulse)
