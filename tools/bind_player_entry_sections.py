"""Checked compiler context for player entry and signed strafe."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-entry-context.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(177133, 178120)
# Only this real owner entry may claim its own inverse frame/return.
# Ordinary phase contexts retain the generic selected-RET prohibition.
ENTRY_SECTION=('player_entry_0_',0,9,0x2b3ed)
EXIT_SECTION=('player_entry_return_',0x430,0x43a,0x2c433)
PROLOGUE=bytes.fromhex('53515256575583ec1c')
EPILOGUE=bytes.fromhex('83c41c5d5f5e5a595bc3')
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
# The earlier compiler output still supplies independent comparison cases.
# Only SECTIONS may contribute bytes to the active build.
CONTROL_SECTIONS=tuple(tuple(row) for row in MODEL['control_sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if (SECTIONS.count(ENTRY_SECTION)!=1 or SECTIONS.count(EXIT_SECTION)!=1
            or tuple(tuple(r) for r in MODEL['publics'])!=((1,0,'player_motion_entry_'),)
            or SIZE!=0x43a):
        raise ValueError('Player entry/outer return ownership differs')
    ordinary=tuple(r for r in SECTIONS if r!=EXIT_SECTION)+CONTROL_SECTIONS
    if any(a<0x43a and b>0x430 for _,a,b,_ in ordinary):
        raise ValueError('Player outer return source is already owned')
    raw,fields=guard.verify_context(bytes(blob),MODEL,ordinary,owner_bounds=OWNER_BOUNDS)
    verify_outer_return(raw,fields)
    return raw,fields

def verify_outer_return(raw,fields):
    from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_RET,CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM
    if (raw[:9]!=PROLOGUE or raw[0x430:]!=EPILOGUE
            or any(set(range(site,site+4)) & (set(range(9))|set(range(0x430,0x43a)))
                   for site,_,_,_ in fields)):
        raise ValueError('Player outer return frame or fixups differ')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0))
    if [i.address for i in ops if i.group(CS_GRP_RET)]!=[0x439]:
        raise ValueError('Player outer return must be the sole terminal plain RET')
    external_calls={site-1 for site,_,relative,_ in fields if relative}
    for i in ops:
        if i.group(CS_GRP_CALL):
            if i.address not in external_calls:
                raise ValueError('Player outer return has an unmodeled private call')
            continue
        if not any(i.group(g) for g in (CS_GRP_JUMP,CS_GRP_BRANCH_RELATIVE)):continue
        if len(i.operands)!=1 or i.operands[0].type!=CS_OP_IMM:
            raise ValueError('Player outer return requires direct control flow')
        if 0x430<i.operands[0].imm<0x43a:
            raise ValueError('Player branch enters outer return interior')
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS+CONTROL_SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
