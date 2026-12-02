"""Checked compiler context for mouse turn and sequential horizon controls."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-mouse-context.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2b4cf,0x2b86d)
MOUSE_BOUNDS=(0x2b7c8,0x2b86d)
RUN_ALIAS=('mouse_horizontal_run_predicate',0x4c7,0x4ca,0x2b4cf)
UP_MASK=('mouse_check_up_mask',0x4c3,0x4c7,0x2b847)
UP_PREDICATE=('mouse_check_up_predicate',0x4c7,0x4ca,0x2b84b)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if any(SECTIONS.count(r)!=1 for r in (RUN_ALIAS,UP_MASK,UP_PREDICATE)):
        raise ValueError('Mouse horizontal alias ownership differs')
    if MODEL.get('source_reuse')!=[[UP_PREDICATE[0],RUN_ALIAS[0]]]:
        raise ValueError('Mouse horizontal alias requires its exact reuse pair')
    if (any(not MOUSE_BOUNDS[0]<=address<address+b-a<=MOUSE_BOUNDS[1]
            for r in SECTIONS if r!=RUN_ALIAS for _,a,b,address in (r,))
            or any(not MOUSE_BOUNDS[0]<=v<MOUSE_BOUNDS[1] for v in MODEL['continuations'].values())
            or any(not MOUSE_BOUNDS[0]<=v<MOUSE_BOUNDS[1] for _,_,v in MODEL['branches'])
            or any(not MOUSE_BOUNDS[0]<=v<=MOUSE_BOUNDS[1] and v not in (0x2b4cf,0x2b4d0,0x2b4d2)
                   for v in MODEL['owner_boundaries'])):
        raise ValueError('Mouse horizontal alias cannot widen ordinary mouse ownership')
    raw,fields=guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
    if (raw[0x4c3:0x4ca]!=bytes.fromhex('30e424049885c0')
            or any(site<0x4ca and site+4>0x4c3 for site,_,_,_ in fields)):
        raise ValueError('Mouse canonical mask/predicate or fixup differs')
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    calls={at-1 for at,_,relative,_ in fields if relative}
    for ins in machine.disasm(raw,0):
        if ins.group(CS_GRP_CALL):
            if ins.address not in calls:
                raise ValueError('Mouse alias has unmodeled private call')
            continue
        if not any(ins.group(g) for g in (CS_GRP_JUMP,CS_GRP_BRANCH_RELATIVE)):continue
        if any(site<ins.address+ins.size and site+4>ins.address for site,_,_,_ in fields):
            raise ValueError('Mouse alias fixup overlaps private branch')
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            raise ValueError('Mouse alias requires direct private control flow')
        if 0x4c7<=ins.operands[0].imm<0x4ca:
            raise ValueError('Mouse alias has private predicate ingress')
    return raw,fields
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
