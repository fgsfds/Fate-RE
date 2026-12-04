"""Verify full-word C projections in the original player initialization loop."""
import argparse
from pathlib import Path
from struct import pack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import *
from unittest.mock import patch
from check_board_players import compose as compose_players,exercise,mapped,BASE,END,DATA,STACK
from check_runtime_copy_interiors import mutate_code,mutate_external
from verify_c_leaf import BOARD_PLAYER_WORD_PARTS as PARTS,BOARD_PLAYER_WORD_PUBLICS,DATA_OFFSETS,FUNCTION_ADDRESSES,bind_leaf_details,verify_leaf_relocations
from verify_c_suite import verify_group_layout
from le_fixups import read_le_fixups


def bind_words(image,obj):
    verify_group_layout(obj,52,BOARD_PLAYER_WORD_PUBLICS)
    pointers=read_le_fixups(image)['pointers'];result={};sites=0
    for name,(_context,a,b,_size,at) in PARTS.items():
        code,refs=bind_leaf_details(obj,name,DATA_OFFSETS,address=at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,at)
        assert code==image[at+0x25600:at+0x25600+b-a],'Placed player-word operation differs'
        result[name]=code;sites+=len(refs)
    assert sum(map(len,result.values()))==40 and sites==5
    return result


def compose(image,obj,players):
    result=bytearray(compose_players(image,players))
    for name,code in bind_words(image,obj).items():
        at=PARTS[name][-1];result[at-BASE:at-BASE+len(code)]=code
    assert result==image[BASE+0x25600:END+0x25600]
    return bytes(result)


def projections(image,codes):
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    cases=0
    for name,code in codes.items():
        at=PARTS[name][-1];op=name.removeprefix('board_player_word_scalar_').removesuffix('_')
        tests=(0,1,0x7fffffff,0x80000000,0xffffffff) if op in ('next_width','index') else (0,1,0x12345678,0xffff0000,0xffffffff)
        if op=='sprite':tests=(0,1,32767,0xffff8000,0xffffffff)
        for index in (0,1,15):
            for value in tests:
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
                # Apply the original DATA loader relocation to this exact operation.
                linked=bytearray(code)
                for site,target in read_le_fixups(image)['pointers'].items():
                    if at<=site<at+len(code):linked[site-at:site-at+4]=pack('<I',target)
                cpu.mem_write(at,bytes(linked))
                state={r:(0x11223344+i*0x1010101)&0xffffffff for i,r in enumerate(registers)};state[UC_X86_REG_ESP]=STACK
                before=b'\xa5'*0x290000;expected=bytearray(before);cpu.mem_write(DATA,before)
                initial_flags=0xad7 if index==0 else 0xad6
                flags=initial_flags
                if op=='mode':
                    state[UC_X86_REG_EAX]=index;state[UC_X86_REG_ECX]=value;expected[0x62f1c+index]=(value>>8)&255
                elif op=='sprite':
                    state[UC_X86_REG_EAX]=index;state[UC_X86_REG_EDI]=value;offset=0x62f2c+index*2;expected[offset:offset+2]=pack('<H',value&0xffff)
                elif op in ('width','angle'):
                    reg=UC_X86_REG_EBX if op=='width' else UC_X86_REG_EAX;state[reg]=value
                    offset=0x287e90 if op=='width' else 0x6308c;low=(index*4091+0x8001)&0xffff
                    cpu.mem_write(DATA+offset,pack('<H',low));expected[offset:offset+2]=pack('<H',low)
                elif op=='old_angle':
                    state[UC_X86_REG_EDX]=index;state[UC_X86_REG_EAX]=value;offset=0x209fc+index*2;expected[offset:offset+2]=pack('<H',value&0xffff)
                elif op=='next_width':state[UC_X86_REG_EBX]=value
                elif op=='mode_high':state[UC_X86_REG_ECX]=value
                elif op=='index':state[UC_X86_REG_EDX]=value
                else:raise AssertionError(op)
                final=dict(state)
                if op in ('width','angle'):final[reg]=(value&0xffff0000)|low
                elif op=='index':final[UC_X86_REG_EAX]=value
                elif op=='mode_high':final[UC_X86_REG_ECX]=(value&0xffff00ff)|0x300
                elif op=='next_width':
                    result=(value+1)&0xffffffff;final[UC_X86_REG_EBX]=result
                    flags=(flags&~0x8d4)|(4 if (result&255).bit_count()%2==0 else 0)|(16 if (value&15)==15 else 0)|(64 if result==0 else 0)|(128 if result&0x80000000 else 0)|(2048 if value==0x7fffffff else 0)
                for reg,v in state.items():cpu.reg_write(reg,v)
                cpu.reg_write(UC_X86_REG_EFLAGS,initial_flags);cpu.emu_start(at,at+len(code),count=3)
                assert all(cpu.reg_read(r)==v for r,v in final.items()),op
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==flags&0x8d5,op
                assert cpu.mem_read(DATA,len(expected))==expected,op
                cases+=1
    return cases


def mutate_public(obj):
    result=bytearray(obj);offset=0
    while offset<len(result):
        length=int.from_bytes(result[offset+1:offset+3],'little');end=offset+3+length
        if result[offset] in (0x90,0x91) and b'board_player_mode_context_' in result[offset:end]:
            record=result[offset:end].replace(b'board_player_mode_context_',b'board_player_moda_context_')
            record[-1]=(-sum(record[:-1]))&255;result[offset:end]=record
            return bytes(result)
        offset=end
    raise AssertionError('No mode public record')


def check(image,obj,players):
    code=compose(image,obj,players);codes=bind_words(image,obj)
    cases=[(w,v) for w in (0,1,99,32767,32768,65534,65535) for v in ((-12345,67890,-8192,1536,17),(0,0,0,-32768,-1),(-2147483648,2147483647,-1,32767,0))]
    for width,values in cases:exercise(mapped(image,code),width,values)
    scalars=projections(image,codes);negatives=0
    for offset in (6,15,23,25,32,33,34,44,45,48,51):
        try:bind_words(image,mutate_code(obj,offset,0xcb))
        except ValueError as error:assert str(error)=='Compiler private context digest differs',str(error)
        else:raise AssertionError('Private player-word CODE mutation accepted')
        negatives+=1
    for corrupt in (mutate_external(obj,b'_frame_old_angle',b'_frame_old_anglf'),mutate_public(obj)):
        try:bind_words(image,corrupt)
        except ValueError as error:assert str(error) in ('Compiler context fixup records differ','Group public names/offsets differ from original layout'),str(error)
        else:raise AssertionError('Player-word object metadata mutation accepted')
        negatives+=1
    with patch.dict(DATA_OFFSETS,{'_presentation_width':DATA_OFFSETS['_presentation_width']+2}):
        try:bind_words(image,obj)
        except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
        else:raise AssertionError('Wrong presentation DATA accepted')
    negatives+=1
    wrong=dict(codes);name='board_player_word_scalar_mode_';bad=bytearray(wrong[name]);bad[1]=0x88;wrong[name]=bytes(bad)
    try:projections(image,wrong)
    except AssertionError:pass
    else:raise AssertionError('CL instead of CH escaped projection oracle')
    negatives+=1
    print(f'PASS:40 native bytes,5 typed LE,{len(cases)} composed player-loop cases,{scalars} register/flag projections,{negatives} negatives;9 player bytes retained ASM')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','words','players'):p.add_argument(name,type=Path)
    a=p.parse_args();check(a.executable.read_bytes(),a.words.read_bytes(),a.players.read_bytes())
