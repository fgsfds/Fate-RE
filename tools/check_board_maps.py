"""Check the complete native actor-map loop and both indexed C word stores."""
import argparse
from pathlib import Path
from struct import pack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
    UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS,
)
from check_board_setup_prefix import BASE,RAW,DATA,STACK,compose,relocated,exercise
from check_board_postload_extra import bind_extra
from check_runtime_copy_interiors import mutate_code,mutate_external
from le_fixups import read_le_fixups,pointer_range
from verify_c_leaf import (DATA_OFFSETS,FUNCTION_ADDRESSES,BOARD_ACTOR_CONTROL_PARTS,BOARD_SPRITE_CONTROL_PARTS,
                           LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations)

STORES=(('board_actor_map_store_',0x27b97,'_actor_sprite_index',501,UC_X86_REG_EDX,UC_X86_REG_EDI),
        ('board_sprite_map_store_',0x27bbf,'_sprite_actor_index',4096,UC_X86_REG_ESI,UC_X86_REG_EDX))


def bind_store(image,obj,spec):
    symbol,entry,_name,_count,_index,_value=spec
    code,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=entry,functions=FUNCTION_ADDRESSES)
    assert len(code)==8 and len(refs)==1
    verify_leaf_relocations(code,refs,read_le_fixups(image)['pointers'],entry)
    assert code==image[entry+0x25600:entry+0x25600+8]
    return code


def bind_actor(image,obj,actor):
    entry=0x27b87;result=bytearray(image[entry+0x25600:entry+0x25600+40]);covered=set()
    pointers=read_le_fixups(image)['pointers']
    for symbol,(a,b,at) in BOARD_ACTOR_CONTROL_PARTS.items():
        code,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=0x27b5e+at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,0x27b5e+at)
        assert len(code)==b-a and not refs
        start=at-0x29;sites=set(range(start,start+len(code)))
        assert not sites&covered;covered|=sites
        result[start:start+len(code)]=code
    assert covered==set(range(40))-set(range(16,24))
    result[16:24]=bind_store(image,actor,STORES[0])
    assert result==image[entry+0x25600:entry+0x25600+40],'Placed actor-map loop differs'
    return bytes(result)


def bind_sprite(image,obj,sprite):
    entry=0x27baf;result=bytearray(45);covered=set()
    pointers=read_le_fixups(image)['pointers']
    for symbol,(a,b,at) in BOARD_SPRITE_CONTROL_PARTS.items():
        code,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=0x27b5e+at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,0x27b5e+at)
        assert len(code)==b-a and not refs
        start=at-0x51;sites=set(range(start,start+len(code)))
        assert not sites&covered;covered|=sites
        result[start:start+len(code)]=code
    assert covered==set(range(45))-set(range(16,24))
    result[16:24]=bind_store(image,sprite,STORES[1])
    assert result==image[entry+0x25600:entry+0x25600+45],'Placed sprite-map loop differs'
    return bytes(result)


def exercise_store(code,spec):
    _symbol,entry,name,count,index_reg,value_reg=spec
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    for index in (0,1,count//2,count-1):
        for value in (0,1,32767,-32768,-1):
            cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(entry,code)
            address=DATA+DATA_OFFSETS[name]
            before=bytes((i*13+41)%251+1 for i in range(count*2));expected=bytearray(before)
            expected[index*2:index*2+2]=pack('<h',value)
            cpu.mem_write(address-8,b'leftleft'+before+b'edgeedge')
            state={r:0x11223344+i*0x1010101 for i,r in enumerate(registers)}
            state[index_reg]=index;state[value_reg]=value&0xffffffff;state[UC_X86_REG_ESP]=STACK
            for reg,initial in state.items():cpu.reg_write(reg,initial)
            cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
            cpu.emu_start(entry,entry+8,count=1)
            assert all(cpu.reg_read(reg)==initial for reg,initial in state.items())
            assert cpu.reg_read(UC_X86_REG_EFLAGS)==0xad7
            assert cpu.mem_read(address-8,count*2+16)==b'leftleft'+expected+b'edgeedge'


def mapped_store(image,code,spec):
    result=bytearray(code)
    refs=pointer_range(read_le_fixups(image)['pointers'],spec[1],8)
    assert len(refs)==1
    for at,value in refs.items():result[at:at+4]=pack('<I',value)
    return bytes(result)


def check(image,post,prefix,mode,actor,sprite):
    length=0x27bdc-BASE;result=bytearray(image[RAW:RAW+length])
    first=compose(image,prefix,mode);result[:len(first)]=first
    result[0xd2:0xfb]=bind_extra(image,post)
    result[0xfb:0x123]=bind_actor(image,post,actor)
    result[0x123:0x150]=bind_sprite(image,post,sprite)
    assert result==image[RAW:RAW+length]
    cases=tuple((status,name) for status in (-1,0,7) for name in (0x3512ab,0x36abf1))
    for case in cases:
        for code in (image[RAW:RAW+length],bytes(result)):
            exercise(relocated(image,code),*case,post_extra=True,post_maps=True)
    negatives=0
    for corrupt in (mutate_code(post,0x3f,0x88),mutate_code(post,452,0xcb),
                    mutate_external(post,b'_frame_old_angle',b'_frame_old_anglf')):
        try:bind_actor(image,corrupt,actor)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:raise AssertionError('Private actor control mutation accepted')
        negatives+=1
    size,placed,targets=LEAF_SECTION_BRANCHES['prepare_loaded_board_postload_']
    for site in targets:
        if not any(a<=site<b for a,b,_at in BOARD_ACTOR_CONTROL_PARTS.values()):continue
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'prepare_loaded_board_postload_':(size,placed,wrong)}):
                try:bind_actor(image,post,actor)
                except (AssertionError,ValueError) as error:
                    assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed actor-map loop differs'),str(error)
                else:raise AssertionError('Incorrect actor control branch accepted')
            negatives+=1
    for site in targets:
        if not any(a<=site<b for a,b,_at in BOARD_SPRITE_CONTROL_PARTS.values()):continue
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'prepare_loaded_board_postload_':(size,placed,wrong)}):
                try:bind_sprite(image,post,sprite)
                except (AssertionError,ValueError) as error:
                    assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed sprite-map loop differs'),str(error)
                else:raise AssertionError('Incorrect sprite control branch accepted')
            negatives+=1
    with patch.dict(FUNCTION_ADDRESSES,{'restore_board_actor_sprites_':0x2674a}):
        try:bind_sprite(image,post,sprite)
        except AssertionError as error:assert str(error)=='Placed sprite-map loop differs'
        else:raise AssertionError('Incorrect restore call target accepted')
    negatives+=1
    for obj,spec in zip((actor,sprite),STORES):
        code=bind_store(image,obj,spec);mapped=mapped_store(image,code,spec);exercise_store(mapped,spec)
        external=spec[2].encode();changed=external[:-1]+b'y'
        for corrupt in (mutate_code(obj,8,0xcb),mutate_external(obj,external,changed)):
            try:bind_store(image,corrupt,spec)
            except ValueError as error:
                assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
            else:raise AssertionError('Private scalar store mutation accepted')
            negatives+=1
        with patch.dict(DATA_OFFSETS,{spec[2]:DATA_OFFSETS[spec[2]]+2}):
            try:bind_store(image,obj,spec)
            except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
            else:raise AssertionError('Incorrect map DATA target accepted')
        negatives+=1
        wrong=bytearray(mapped);wrong[2]=0x34 if spec==STORES[0] else 0x1c
        try:exercise_store(bytes(wrong),spec)
        except AssertionError:pass
        else:raise AssertionError('Incorrect sentinel register escaped oracle')
        negatives+=1
    print(f'PASS:85 native bytes,2 typed LE,{len(cases)} original/C owner-frame cases,501/4096 ordered map clears,actor seam/RET,40 scalar cases,{negatives} negatives; loader/restore modeled')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','post','prefix','mode','actor','sprite'):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    check(*(getattr(args,name).read_bytes() for name in ('executable','post','prefix','mode','actor','sprite')))
