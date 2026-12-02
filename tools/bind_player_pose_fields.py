"""Checked compiler context for pose fields, callback-current coordinates and real frame input."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-pose-fields.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2bbee,0x2bdd8)
# One pinned Watcom public jumps to another public's Boolean return tail.
# These suffixes and the jump are private witnesses, never placement credit.
EXPECTED_PUBLICS=((1, 0, 'pose_fields_player_eax_'), (1, 4, 'pose_fields_player_edx_'), (1, 8, 'pose_fields_player_edi_'), (1, 12, 'pose_fields_shrink_input_'), (1, 17, 'pose_fields_expand_input_'), (1, 22, 'pose_fields_shrink_bit_'), (1, 26, 'pose_fields_expand_bit_'), (1, 28, 'pose_fields_view_load_'), (1, 35, 'pose_fields_can_shrink_'), (1, 47, 'pose_fields_shrink_sixteenth_input_'), (1, 50, 'pose_fields_shrink_value_'), (1, 53, 'pose_fields_player_copy_'), (1, 56, 'pose_fields_save_player_'), (1, 61, 'pose_fields_dword_offset_'), (1, 65, 'pose_fields_load_z_'), (1, 72, 'pose_fields_load_y_'), (1, 79, 'pose_fields_load_x_'), (1, 86, 'pose_fields_inactive_'), (1, 98, 'pose_fields_sound_y_'), (1, 101, 'pose_fields_sound_x_'), (1, 104, 'pose_fields_reload_player_'))
PRIVATE_SUFFIXES=((0x26,0x2f,bytes.fromhex('0f9fc025ff000000c3')),
                  (0x5d,0x62,bytes.fromhex('0f9cc0ebc7')))
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if SIZE!=109 or tuple(tuple(r) for r in MODEL['publics'])!=EXPECTED_PUBLICS:
        raise ValueError('Pose fields shared-tail public ownership differs')
    if any(a<hi and b>lo for _,a,b,_ in SECTIONS for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Pose fields private Boolean suffix cannot be selected')
    raw,fields=guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS,
                                   terminal_jumps=((0x56,0x62,0x60,0x29),))
    verify_private_tail(raw,fields)
    return raw,fields

def verify_private_tail(raw,fields):
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_RET,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET)
    if any(raw[lo:hi]!=expected for lo,hi,expected in PRIVATE_SUFFIXES):
        raise ValueError('Pose fields private Boolean suffix differs')
    if any(site<hi and site+4>lo for site,_,_,_ in fields for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Pose fields private suffix fixup differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0))
    transfers=[i for i in ops if any(i.group(g) for g in
               (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET))]
    if len(transfers)!=1 or transfers[0].address!=0x60 or bytes(transfers[0].bytes)!=b'\xeb\xc7':
        raise ValueError('Pose fields private suffix has extra incoming transfers')
    if [i.address for i in ops if i.group(CS_GRP_RET)]!=[3, 7, 11, 16, 21, 25, 27, 34, 46, 49, 52, 55, 60, 64, 71, 78, 85, 100, 103, 108]:
        raise ValueError('Pose fields private return inventory differs')
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
