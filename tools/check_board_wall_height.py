"""Verify complete wall scan and sprite-height arithmetic in the owner phase."""
import argparse
from pathlib import Path
from struct import pack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import *
from le_fixups import read_le_fixups
from check_runtime_copy_interiors import mutate_code,mutate_external
from check_board_final_state import compose as compose_base,mapped,exercise,boundary_case,BASE,END,DATA,STACK
import board_final_state_model as model
from verify_c_leaf import BOARD_WALL_HEIGHT_PARTS as PARTS,DATA_OFFSETS,FUNCTION_ADDRESSES,LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations
from verify_c_suite import verify_group_layout

GROUPS={'bdwscan':(91,[('board_wall_scan_context_',0)]),'bdapnd':(25,[('board_wall_append_context_',0)]),'bdzmath':(74,[('board_sprite_adjust_context_',0)]),'bdzfld':(24,[('board_sprite_repeat_context_',0),('board_sprite_status_context_',7),('board_sprite_height_context_',15)])}
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)


def bind_parts(image,objects):
    for name,(size,publics) in GROUPS.items():verify_group_layout(objects[name],size,publics)
    result={};seen=set();sites=0;pointers=read_le_fixups(image)['pointers']
    for name,(_context,a,b,_size,at,obj) in PARTS.items():
        code,refs=bind_leaf_details(objects[obj],name,DATA_OFFSETS,address=at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,at)
        assert code==image[at+0x25600:at+0x25600+b-a],'Placed wall/height code differs'
        positions=set(range(at,at+len(code)));assert not seen&positions;seen|=positions;sites+=len(refs);result[name]=code
    assert len(seen)==121 and sites==11
    return result


def compose(image,objects,algorithm,values):
    result=bytearray(compose_base(image,algorithm,values))
    for name,code in bind_parts(image,objects).items():
        at=PARTS[name][4];result[at-BASE:at-BASE+len(code)]=code
    assert result==image[BASE+0x25600:END+0x25600]
    return bytes(result)


def relocated_pieces(image,pieces):
    pointers=read_le_fixups(image)['pointers'];result={}
    for name,code in pieces.items():
        at=PARTS[name][4];part=bytearray(code)
        for site,value in pointers.items():
            if at<=site<at+len(code):part[site-at:site-at+4]=pack('<I',value)
        result[name]=bytes(part)
    return result


def append_cases(code):
    count=0
    for index in (0,8191):
        for old in (0,2,63):
            for seed in (1,0x7fff0001,0x80000001,0xffff0001):
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x10000,code)
                memory=bytearray(b'\xa5'*model.DATA_SIZE);memory[model.WALL_COUNT:model.WALL_COUNT+2]=pack('<h',old);cpu.mem_write(DATA,bytes(memory))
                memory[model.WALL_COUNT:model.WALL_COUNT+2]=pack('<h',old+1);memory[model.WALL_LIST+old*2:model.WALL_LIST+old*2+2]=pack('<h',index)
                state=(seed,index,0x22334455,0x33445566,0x44556677,0x55667788,0x66778899,STACK)
                for reg,value in zip(REGS,state):cpu.reg_write(reg,value)
                flags=0xad6 if index==0 else 0xad7;cpu.reg_write(UC_X86_REG_EFLAGS,flags);cpu.emu_start(0x10000,0x10000+24,count=6)
                before=(seed&0xffff0000)|old;value=(before+1)&0xffffffff
                expected=(value,index,state[2],old,*state[4:])
                assert tuple(cpu.reg_read(r) for r in REGS)==expected
                assert cpu.mem_read(DATA,len(memory))==memory
                wanted=(flags&1)|(4 if (value&255).bit_count()%2==0 else 0)|(16 if (before&15)==15 else 0)|(64 if value==0 else 0)|(128 if value&0x80000000 else 0)|(2048 if before==0x7fffffff else 0)
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==wanted
                count+=1
    return count


def height_cases(code):
    count=0
    for index in (0,4095):
        for hindex,height in enumerate((-32768,-1,0,1,32767)):
            for rindex,repeat in enumerate((0,1,127,255)):
                tile=4095 if (hindex+rindex)%2 else 0;z=(0,1,0x7fffffff,0x80000000,0xffffffff)[(hindex+rindex)%5];cstat=0xffff if rindex%2 else 0
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x28588,code);memory=bytearray(b'\xa5'*model.DATA_SIZE)
                at=model.SPRITE+index*44
                for offset,n,value in ((8,4,z),(12,2,cstat),(14,2,tile),(21,1,repeat)):
                    memory[at+offset:at+offset+n]=value.to_bytes(n,'little')
                memory[model.HEIGHTS+tile*2:model.HEIGHTS+tile*2+2]=pack('<h',height);cpu.mem_write(DATA,bytes(memory))
                delta=(height*repeat*2)&0xffffffff;new_z=(z-delta)&0xffffffff;status=((delta&0xffff0000)|cstat)|0x181
                memory[at+8:at+12]=pack('<I',new_z);memory[at+12:at+14]=pack('<H',status&0xffff)
                state=(index*44,0x11223344,0x22334455,0x33445566,0x44556677,0x55667788,0x66778899,STACK)
                for reg,value in zip(REGS,state):cpu.reg_write(reg,value)
                cpu.reg_write(UC_X86_REG_EFLAGS,0xad7);cpu.emu_start(0x28588,0x285c6,count=20)
                assert tuple(cpu.reg_read(r) for r in REGS)==(state[0],new_z,state[2],status,*state[4:])
                assert cpu.mem_read(DATA,len(memory))==memory
                wanted=(128 if status&0x80000000 else 0)|(4 if (status&255).bit_count()%2==0 else 0)
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==wanted
                count+=1
    return count


def check(image,objects,algorithm,values):
    code=compose(image,objects,algorithm,values);native=mapped(image,code);pieces=relocated_pieces(image,bind_parts(image,objects))
    cases=(model.fixture(),boundary_case(0),boundary_case(-1),boundary_case(8192,True));events=[exercise(native,*case) for case in cases]
    append=pieces['board_core_wall_count_']+pieces['board_core_wall_append_'];height=native[0x85:0xc3]
    scalar_append=append_cases(append);scalar_height=height_cases(height);negatives=0
    for obj,offsets in (('bdwscan',(0,0x21,90)),('bdapnd',(24,)),('bdzmath',(0,0x14,73)),('bdzfld',(6,14,23))):
        for offset in offsets:
            bad=dict(objects);bad[obj]=mutate_code(objects[obj],offset,0xcb)
            try:bind_parts(image,bad)
            except ValueError as error:assert str(error)=='Compiler private context digest differs',str(error)
            else:raise AssertionError('Private wall/height CODE accepted')
            negatives+=1
    for obj,external in (('bdwscan',b'_board_final_numwalls'),('bdapnd',b'_board_final_board_state_7decc'),('bdzmath',b'_board_adjustment_sprites'),('bdzfld',b'_board_adjustment_heights')):
        bad=dict(objects);bad[obj]=mutate_external(objects[obj],external,external[:-1]+b'q')
        try:bind_parts(image,bad)
        except ValueError as error:assert str(error)=='Compiler context fixup records differ',str(error)
        else:raise AssertionError('Private wall/height OMF accepted')
        negatives+=1
    total,placed,targets=LEAF_SECTION_BRANCHES['board_wall_scan_context_']
    for site in targets:
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'board_wall_scan_context_':(total,placed,wrong)}):
                try:bind_parts(image,objects)
                except (AssertionError,ValueError) as error:assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed wall/height code differs'),str(error)
                else:raise AssertionError('Wrong wall branch accepted')
            negatives+=1
    for name in ('_board_final_board_state_1ceec','_board_adjustment_sprites','_board_adjustment_heights'):
        with patch.dict(DATA_OFFSETS,{name:DATA_OFFSETS[name]+2}):
            try:bind_parts(image,objects)
            except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
            else:raise AssertionError('Wrong wall/height DATA accepted')
        negatives+=1
    wrong=bytearray(append);wrong[6+2]=0xd3
    try:append_cases(bytes(wrong))
    except AssertionError:pass
    else:raise AssertionError('Wrong old-count register escaped oracle')
    negatives+=1
    wrong=bytearray(height);wrong[0x2b+1]=0x90
    try:height_cases(bytes(wrong))
    except AssertionError:pass
    else:raise AssertionError('Wrong Z source escaped oracle')
    negatives+=1
    print(f'PASS:294 C phase bytes,72 complete wall/49 sprite arithmetic bytes,11 new typed LE,{len(cases)} full phase cases{events},{scalar_append} append/{scalar_height} height register/flag cases,{negatives} negatives; calls modeled,REP retained,DF0')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','wall','append','math','fields','algorithm','values'):p.add_argument(name,type=Path)
    a=p.parse_args();objects=dict(zip(('bdwscan','bdapnd','bdzmath','bdzfld'),(a.wall.read_bytes(),a.append.read_bytes(),a.math.read_bytes(),a.fields.read_bytes())))
    check(a.executable.read_bytes(),objects,a.algorithm.read_bytes(),a.values.read_bytes())
