"""Check the native post-load extra reset in the original owner frame."""
import argparse
from pathlib import Path
from unittest.mock import patch
from check_board_setup_prefix import BASE,RAW,compose,relocated,exercise
from check_runtime_copy_interiors import mutate_code,mutate_external
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS,FUNCTION_ADDRESSES,BOARD_EXTRA_PARTS,
                           LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations)

ENTRY,OFFSET,SIZE=0x27b5e,0xd2,41


def bind_extra(image,obj):
    result=bytearray(SIZE);covered=set();sites=0
    pointers=read_le_fixups(image)['pointers']
    for symbol,(a,b,at) in BOARD_EXTRA_PARTS.items():
        code,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=ENTRY+at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,ENTRY+at)
        assert len(code)==b-a
        positions=set(range(at,at+len(code)));assert not positions&covered
        covered|=positions;sites+=len(refs)
        result[at:at+len(code)]=code
    assert covered==set(range(SIZE)) and sites==1
    assert result==image[RAW+OFFSET:RAW+OFFSET+SIZE],'Placed extra-reset loop differs'
    return bytes(result)


def check(image,obj,prefix_obj,mode_obj):
    result=bytearray(image[RAW:RAW+OFFSET+SIZE])
    prefix=compose(image,prefix_obj,mode_obj);result[:len(prefix)]=prefix
    result[OFFSET:OFFSET+SIZE]=bind_extra(image,obj)
    assert result==image[RAW:RAW+len(result)]
    cases=tuple((status,name) for status in (-1,0,7) for name in (0x3512ab,0x36abf1))
    for case in cases:
        for code in (image[RAW:RAW+len(result)],bytes(result)):
            exercise(relocated(image,code),*case,post_extra=True)
    for corrupt in (mutate_code(obj,9,0x88),mutate_code(obj,456,0xcb),
                    mutate_external(obj,b'_frame_old_angle',b'_frame_old_anglf')):
        try: bind_extra(image,corrupt)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else: raise AssertionError('Private extra-reset context mutation accepted')
    total,placed,targets=LEAF_SECTION_BRANCHES['prepare_loaded_board_postload_']
    for site in targets:
        if not any(a<=site<b for a,b,_at in BOARD_EXTRA_PARTS.values()): continue
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'prepare_loaded_board_postload_':(total,placed,wrong)}):
                try: bind_extra(image,obj)
                except (AssertionError,ValueError) as error:
                    assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed extra-reset loop differs'),str(error)
                else: raise AssertionError('Wrong extra-reset branch accepted')
    with patch.dict(DATA_OFFSETS,{'_board_extra_field':DATA_OFFSETS['_board_extra_field']+2}):
        try: bind_extra(image,obj)
        except ValueError as error: assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
        else: raise AssertionError('Wrong extra field target accepted')
    print(f'PASS:41 extra-reset bytes,typed LE,{len(cases)} original/C owner-frame cases,4096 loaded extras and neighbor/order checks,8 negatives; map loader modeled')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','object','prefix_object','mode_object'): parser.add_argument(name,type=Path)
    args=parser.parse_args()
    check(*(getattr(args,name).read_bytes() for name in ('executable','object','prefix_object','mode_object')))
