"""Replay typed geometry helpers, including EBP output and complete wrappers."""
import argparse
from pathlib import Path
from struct import pack,pack_into,unpack_from
from hashlib import sha256
from check_start_hook import DS,image
from check_board_hinge_fields import arithmetic_flags
from check_player_motion_fields import logical_flags
from check_player_horizontal import REG,INITIAL,FRAME,PRIVATE,CALLER,MASK,s16,load
from bind_player_geometry_fields import DATA,MODEL,SECTIONS,CONTROL_SECTIONS,verify_context,bind_section
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations,TARGET_SHA256
from le_fixups import read_le_fixups,pointer_range
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP

ADDR={k:DS+v for k,v in dict(mapping=0x62f2c,sector=0x5acfc,x=0x5ad9c,y=0x5ad5c,z=0x5ad1c,
 sprites=0x2040a0,index=0x85258,history=0x8525a).items()}
VECTORS=(0,1,0x7fff,0xfedc8000,0x80000000,0xffffffff,0xa15ac000,0x12340000)
PLAYERS=(0,1,15,7,2,14,3,9)
SPRITES=(0,1,4095,7,12,1023,2048,4094)
RINGS=(0,1,16,-1,32767,-32768,15,7)
SPRITE_SEED=bytes((i*11+17)&255 for i in range(44*4096))
def checksum(data):return sha256(data).hexdigest()

def replay(memory,public,code,address,index,private=False):
    name=public.removeprefix('player_geometry_').removesuffix('_')
    raw=VECTORS[index];player=PLAYERS[index];sprite=SPRITES[index]
    state=dict(INITIAL,eax=raw,ebx=raw^0x80010001,ecx=raw,edx=raw,esi=raw,edi=4*player,ebp=2*player,esp=FRAME)
    frame=bytearray(bytes((i*19+5)&255 for i in range(0x1c+16)))
    pack_into('<I',frame,8,raw^0x12345678);pack_into('<I',frame,0x18,raw^0xa55a0100)
    players=bytearray(b'\x56'*16+b'\x89'*(32+192)+b'\xc7'*16)
    sectors=(-1,0,1,2,32767,-32768,127,511)*2
    pack_into('<16h',players,16,*sectors)
    for kind,offset in (('z',48),('y',112),('x',176)):
        values=[((i*271+0x7fffffff) if kind=='x' else (0x80000000+i if kind=='y' else 0x9a458100+i))&MASK for i in range(16)]
        pack_into('<16I',players,offset,*values)
    ids=(0,1,4095,4,7,23,31,1023,2048,15,16,127,255,4094,10,9)
    mapping=bytearray(b'\x12'*16+pack('<16h',*ids)+b'\x38'*16)
    sprites=bytearray(b'\x23'*16+SPRITE_SEED+b'\x68'*16)
    ring=bytearray(b'\x34'*16+pack('<h',RINGS[index])+pack('<17H',*(((n*883+raw)&65535) for n in range(17)))+b'\x78'*16)
    if name in ('read_blocking','clear_blocking','store_blocking','set_blocking'):
        state['eax']=sprite*44
    if name=='clear_blocking':state['edx']=raw
    if name=='stride':state['edi']=raw
    if name=='double_player':state['eax']=raw
    if name=='has_turn':state['ebx']=raw
    if name=='sum':state['edi']=raw^0x8aaa9231
    if name=='store_turn':
        state['edx']=(index*3)%17;state['eax']=raw
    pointers={'z_pointer':('ebx','z'),'y_pointer':('edx','y'),'x_pointer':('eax','x'),'sector_pointer':('ecx','sector')}
    if name in pointers:
        reg,kind=pointers[name];state[reg]=ADDR[kind]
    expected=dict(state);ignore=0
    if name=='save_player':pack_into('<I',frame,8,state['eax'])
    elif name=='read_player':expected['edx']=raw^0x12345678
    elif name=='input':expected['edx']=raw^0xa55a0100
    elif name=='player_edi':expected['edi']=s16(state['esi'])&MASK
    elif name=='player_word':expected['edx']=s16(state['ecx'])&MASK
    elif name=='double_player':expected['ebp']=(state['eax']*2)&MASK
    elif name=='mapped_sprite':expected['eax']=ids[player]
    elif name=='sector':expected['ecx']=sectors[player]&MASK
    elif name.endswith('_base'):
        kind=name[0];expected[{'z':'ebx','y':'edx','x':'eax'}[kind]]=ADDR[kind]
    elif name=='stride':
        before=state['edi'];result=(before<<2)&MASK;expected['edi']=result
        expected['flags']=(logical_flags(result,32,state['flags'])&~1)|((before>>30)&1)
        ignore=0x810 # AF and OF are undefined for SHL by two.
    elif name=='read_blocking':
        expected['edx']=(state['edx']&0xffffff00)|sprites[16+44*sprite+12]
    elif name=='clear_blocking':
        expected['edx']=state['edx']&0xfffffffe
        expected['flags']=logical_flags(expected['edx'],8,state['flags']);ignore=0x10
    elif name=='store_blocking':sprites[16+44*sprite+12]=state['edx']&255
    elif name=='set_blocking':
        value=sprites[16+44*sprite+12]|1;sprites[16+44*sprite+12]=value
        expected['flags']=logical_flags(value,8,state['flags']);ignore=0x10
    elif name in pointers:
        reg,kind=pointers[name]
        offset=state['ebp'] if name=='sector_pointer' else state['edi']
        result=(state[reg]+offset)&MASK;expected[reg]=result
        expected['flags']=arithmetic_flags(state[reg],offset,result,state['flags'],False)
    elif name.endswith('_value'):
        kind=name[0];reg={'z':'ebx','y':'edx','x':'eax'}[kind]
        offset={'z':48,'y':112,'x':176}[kind]+4*player
        expected[reg]=unpack_from('<I',players,offset)[0]
    elif name=='ring_carry':expected['ecx']=(state['ecx']&0xffff0000)|(RINGS[index]&65535)
    elif name=='store_turn':pack_into('<H',ring,18+2*state['edx'],state['eax']&65535)
    elif name=='sum':
        result=(state['ecx']+state['edi'])&MASK;expected['ecx']=result
        expected['flags']=arithmetic_flags(state['ecx'],state['edi'],result,state['flags'],False)
    elif name=='input_offset':expected['eax']=state['edx']
    else:
        assert name=='has_turn',name
        if private:expected['edx']=int(bool(state['ebx']&255));ignore=0x8d5
        else:expected['flags']=logical_flags(state['ebx'],8,state['flags']);ignore=0x10

    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,bytes(memory))
    initial_frame=bytearray(bytes((i*19+5)&255 for i in range(0x1c+16)))
    pack_into('<I',initial_frame,8,raw^0x12345678);pack_into('<I',initial_frame,0x18,raw^0xa55a0100)
    uc.mem_write(FRAME,bytes(initial_frame))
    uc.mem_write(ADDR['sector']-16,bytes(players))
    uc.mem_write(ADDR['mapping']-16,bytes(mapping))
    initial_sprites=b'\x23'*16+SPRITE_SEED+b'\x68'*16
    uc.mem_write(ADDR['sprites']-16,initial_sprites)
    initial_ring=b'\x34'*16+pack('<h',RINGS[index])+pack('<17H',*(((n*883+raw)&65535) for n in range(17)))+b'\x78'*16
    uc.mem_write(ADDR['index']-16,initial_ring)
    uc.mem_write(address,code)
    if private:
        uc.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5)))
        state['esp']=FRAME+4;expected['esp']=FRAME+4;pack_into('<I',frame,0,CALLER+5)
        start,stop=CALLER,CALLER+5
    else:start,stop=address,address+len(code)
    for reg,value in state.items():uc.reg_write(REG[reg],value)
    uc.emu_start(start,stop,count=64)
    assert uc.reg_read(UC_X86_REG_EIP)==stop
    actual={reg:uc.reg_read(r) for reg,r in REG.items()}
    assert all(actual[reg]==value for reg,value in expected.items() if reg!='flags'),(name,index,private,expected,actual)
    assert (expected['flags']^actual['flags'])&~ignore==0,(name,index,private,expected,actual)
    assert uc.mem_read(FRAME,len(frame))==frame,(name,index,private)
    for address,wanted in ((ADDR['sector']-16,players),(ADDR['mapping']-16,mapping),(ADDR['sprites']-16,sprites),(ADDR['index']-16,ring)):
        assert uc.mem_read(address,len(wanted))==wanted,(name,index,private,hex(address))
    return dict(registers=actual,frame=bytes(frame).hex(),tables=[checksum(bytes(x)) for x in (players,mapping,sprites,ring)])

def main(exe,obj_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    memory=image(reference);pointers=read_le_fixups(reference)['pointers'];obj=obj_path.read_bytes();verify_context(obj)
    privates={};comparisons=0
    for alias,a,b,address in SECTIONS+CONTROL_SECTIONS:
        public=next(name for _,start,name in reversed(MODEL['publics']) if start<=a)
        if public not in privates:
            body,refs=bind_leaf_details(obj,public,DATA,address=PRIVATE)
            body=load(body,{at:v+DS for at,v in refs.items()})
            privates[public]=[replay(memory,public,body,PRIVATE,i,True) for i in range(len(VECTORS))]
        body,refs=bind_section(obj,alias,address,{})
        original=reference[address+0x25600:address+0x25600+len(body)]
        assert body==original
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
        actual=load(original,pointer_range(pointers,address,len(body)))
        placed=load(body,{at:v+DS for at,v in refs.items()})
        for i in range(len(VECTORS)):
            assert replay(memory,public,actual,address,i)==replay(memory,public,placed,address,i)
            comparisons+=1
    assert comparisons==232 and len(privates)*len(VECTORS)==224
    print('PASS:98 active and 31 control C bytes,14 DATA;232 comparisons,224 private calls;EBP getter/output,store-turn wrapper,partial words,valid object bounds and defined flags')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
