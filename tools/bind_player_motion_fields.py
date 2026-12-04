"""Checked compiler context for player horizontal motion."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-motion-fields.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2b49f,0x2b847)
MOTION_BOUNDS=(0x2b49f,0x2b7c8)
INPUT_WITNESS=('player_motion_field_d9_',0,4,0x2b4c6)
MOUSE_ALIAS=('player_motion_mouse_horizon_input',0,4,0x2b843)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if (SECTIONS.count(INPUT_WITNESS)!=1 or SECTIONS.count(MOUSE_ALIAS)!=1
            or MODEL.get('source_reuse',[]).count([INPUT_WITNESS[0],MOUSE_ALIAS[0]])!=1
            or any(a<4 and b>0 for row in SECTIONS if row not in (INPUT_WITNESS,MOUSE_ALIAS) for _,a,b,_ in (row,))):
        raise ValueError('Motion mouse input alias ownership differs')
    if (any(not MOTION_BOUNDS[0]<=at<at+b-a<=MOTION_BOUNDS[1]
            for row in SECTIONS if row!=MOUSE_ALIAS for _,a,b,at in (row,))
            or any(not MOTION_BOUNDS[0]<=v<MOTION_BOUNDS[1] for v in MODEL['continuations'].values())
            or any(not MOTION_BOUNDS[0]<=v<MOTION_BOUNDS[1] for _,_,v in MODEL['branches'])
            or any(not MOTION_BOUNDS[0]<=v<=MOTION_BOUNDS[1] and v not in (0x2b843,0x2b847)
                   for v in MODEL['owner_boundaries'])):
        raise ValueError('Motion input alias cannot widen ordinary ownership')
    raw,fields=guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
    if raw[:4]!=bytes.fromhex('8b442418') or any(site<4 for site,_,_,_ in fields):
        raise ValueError('Motion input alias frame read or fixup differs')
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    for ins in machine.disasm(raw,0):
        if ins.group(CS_GRP_CALL):
            raise ValueError('Motion input alias has unmodeled private call')
        if not any(ins.group(g) for g in (CS_GRP_JUMP,CS_GRP_BRANCH_RELATIVE)):continue
        if any(site<ins.address+ins.size and site+4>ins.address for site,_,_,_ in fields):
            raise ValueError('Motion input alias fixup overlaps private branch')
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            raise ValueError('Motion input alias requires direct private control flow')
        if 0<=ins.operands[0].imm<4:
            raise ValueError('Motion input alias has private ingress')
    return raw,fields
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
