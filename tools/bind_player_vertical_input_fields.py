"""Checked compiler context for jump/duck fields, live register widths and real frame input."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-vertical-input-fields.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2b9b2,0x2baa4)
# One pinned Watcom public jumps to another public's Boolean return tail.
# These suffixes and the jump are private witnesses, never placement credit.
EXPECTED_PUBLICS=((1, 0, 'vertical_setup_player_'), (1, 4, 'vertical_setup_dx_long_'), (1, 8, 'vertical_setup_dx_eax_'), (1, 12, 'vertical_setup_running_'), (1, 23, 'vertical_setup_read_jump_velocity_'), (1, 30, 'vertical_setup_decrease_jump_velocity_'), (1, 37, 'vertical_setup_store_jump_velocity_'), (1, 44, 'vertical_setup_running_jump_velocity_'), (1, 51, 'vertical_setup_read_duck_input_'), (1, 56, 'vertical_setup_ax_long_'), (1, 58, 'vertical_setup_read_duck_clock_'), (1, 65, 'vertical_setup_duck_deadline_future_'))
PRIVATE_SUFFIXES=((0xe,0x17,bytes.fromhex('0f95c025ff000000c3')),
                  (0x43,0x48,bytes.fromhex('0f9fc0ebc9')))
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if SIZE!=72 or tuple(tuple(r) for r in MODEL['publics'])!=EXPECTED_PUBLICS:
        raise ValueError('Vertical input shared-tail public ownership differs')
    if any(a<hi and b>lo for _,a,b,_ in SECTIONS for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Vertical input private Boolean suffix cannot be selected')
    raw,fields=guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS,
                                   terminal_jumps=((0x41,0x48,0x46,0x11),))
    verify_private_tail(raw,fields)
    return raw,fields

def verify_private_tail(raw,fields):
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_RET,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET)
    if any(raw[lo:hi]!=expected for lo,hi,expected in PRIVATE_SUFFIXES):
        raise ValueError('Vertical input private Boolean suffix differs')
    if any(site<hi and site+4>lo for site,_,_,_ in fields for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Vertical input private suffix fixup differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0))
    transfers=[i for i in ops if any(i.group(g) for g in
               (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET))]
    if len(transfers)!=1 or transfers[0].address!=0x46 or bytes(transfers[0].bytes)!=b'\xeb\xc9':
        raise ValueError('Vertical input private suffix has extra incoming transfers')
    if [i.address for i in ops if i.group(CS_GRP_RET)]!=[3,7,0xb,0x16,0x1d,0x24,0x2b,0x32,0x37,0x39,0x40]:
        raise ValueError('Vertical input private return inventory differs')
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
