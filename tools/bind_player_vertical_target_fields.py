"""Checked compiler context for vertical target loads, comparisons and wrapping acceleration."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-vertical-target-fields.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2baaa,0x2bb06)
# One pinned Watcom public jumps to another public's Boolean return tail.
# These suffixes and the jump are private witnesses, never placement credit.
EXPECTED_PUBLICS=((1,0,'vertical_target_load_clock_'),
 (1,7,'vertical_target_before_deadline_'),(1,0x16,'vertical_target_load_z_'),
 (1,0x1d,'vertical_target_above_z_'),(1,0x24,'vertical_target_add_acceleration_'),
 (1,0x2c,'vertical_target_delta_'))
PRIVATE_SUFFIXES=((0xd,0x16,bytes.fromhex('0f9cc025ff000000c3')),
                  (0x1f,0x24,bytes.fromhex('0f9fc0ebec')))
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if SIZE!=47 or tuple(tuple(r) for r in MODEL['publics'])!=EXPECTED_PUBLICS:
        raise ValueError('Vertical target shared-tail public ownership differs')
    if any(a<hi and b>lo for _,a,b,_ in SECTIONS for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Vertical target private Boolean suffix cannot be selected')
    raw,fields=guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS,
                                   terminal_jumps=((0x1d,0x24,0x22,0x10),))
    verify_private_tail(raw,fields)
    return raw,fields

def verify_private_tail(raw,fields):
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_RET,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET)
    if any(raw[lo:hi]!=expected for lo,hi,expected in PRIVATE_SUFFIXES):
        raise ValueError('Vertical target private Boolean suffix differs')
    if any(site<hi and site+4>lo for site,_,_,_ in fields for lo,hi,_ in PRIVATE_SUFFIXES):
        raise ValueError('Vertical target private suffix fixup differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0))
    transfers=[i for i in ops if any(i.group(g) for g in
               (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE,CS_GRP_INT,CS_GRP_IRET))]
    if len(transfers)!=1 or transfers[0].address!=0x22 or bytes(transfers[0].bytes)!=b'\xeb\xec':
        raise ValueError('Vertical target private suffix has extra incoming transfers')
    if [i.address for i in ops if i.group(CS_GRP_RET)]!=[6,0x15,0x1c,0x2b,0x2e]:
        raise ValueError('Vertical target private return inventory differs')
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
