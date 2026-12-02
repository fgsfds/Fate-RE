"""Checked compiler context for gameplay HUD control flow and callback arguments."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/render-gameplay-hud.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2ce59,0x2cefe)
CACHE_TEST=('gameplay_hud_cache_test',88,95,0x2ceb1)
BYPASS=('gameplay_hud_cache_bypass',95,97,0x2ceb8)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    # Only this literal conditional branch may skip to the real owner
    # continuation instead of executing the private scalar's terminal RET.
    if (SIZE!=166 or tuple(tuple(r) for r in MODEL['publics'])!=((1,0,'render_gameplay_hud_'),)
            or any(k in MODEL for k in ('return_alias','terminal_continuation','call_alias'))
            or any(SECTIONS.count(r)!=1 for r in (CACHE_TEST,BYPASS))):
        raise ValueError('HUD bypass ownership differs')
    canonical=tuple(r for r in SECTIONS if r!=BYPASS)
    if (any(a<97 and b>95 or at<0x2ceba and at+b-a>0x2ceb8 for _,a,b,at in canonical)
            or any(95<=target<97 or target==165 for _,target,_ in MODEL['branches'])
            or any(95<=int(k)<97 or int(k)==165 or 0x2ceb8<=v<0x2ceba or v==0x2cefe
                   for k,v in MODEL['continuations'].items())):
        raise ValueError('HUD bypass cannot overlap or receive anchored ingress')
    raw,fields=guard.verify_context(bytes(blob),MODEL,canonical,owner_bounds=OWNER_BOUNDS)
    verify_bypass(raw,fields)
    return raw,fields

def verify_bypass(raw,fields):
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_RET,CS_GRP_IRET,CS_GRP_INT,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
    if (len(raw)!=166 or raw[88:97]!=bytes.fromhex('833d00000000007444') or raw[165:]!=b'\xc3'
            or MODEL['data'].get('_gameplay_hud_cachecount')!=0x13bc0
            or DATA.get('_gameplay_hud_cachecount')!=0x13bc0
            or [r for r in fields if 88<=r[0]<95]!=[(90,'_gameplay_hud_cachecount',False,0)]
            or raw[97:103]!=bytes.fromhex('8b0d00000000') or raw[120:121]!=b'\x51'
            or MODEL['data'].get('_gameplay_hud_window_bottom')!=0x286b90
            or [r for r in fields if 97<=r[0]<103]!=[(99,'_gameplay_hud_window_bottom',False,0)]
            or any(site<97 and site+4>95 or site<=120<site+4 or site<=165<site+4 for site,_,_,_ in fields)):
        raise ValueError('HUD bypass compare, return or fixup differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0));incoming=[];returns=[];branches=[]
    calls={at-1 for at,_,relative,_ in fields if relative}
    for ins in ops:
        if ins.group(CS_GRP_INT):raise ValueError('HUD bypass has private interrupt')
        if ins.group(CS_GRP_RET) or ins.group(CS_GRP_IRET):returns.append(ins.address)
        if ins.group(CS_GRP_CALL):
            if ins.address not in calls:raise ValueError('HUD bypass has unmodeled private call')
            continue
        if not any(ins.group(g) for g in (CS_GRP_JUMP,CS_GRP_BRANCH_RELATIVE)):continue
        if any(site<ins.address+ins.size and site+4>ins.address for site,_,_,_ in fields):
            raise ValueError('HUD bypass fixup overlaps private branch')
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            raise ValueError('HUD bypass requires direct private control flow')
        target=ins.operands[0].imm
        branches.append((ins.address,target,bytes(ins.bytes)))
        if 95<=target<97:raise ValueError('HUD bypass has private branch ingress')
        if target==165:incoming.append((ins.address,ins.mnemonic,bytes(ins.bytes)))
    expected_branches=[(14,30,bytes.fromhex('760e')),(37,44,bytes.fromhex('7405')),
                       (52,59,bytes.fromhex('7405')),(95,165,bytes.fromhex('7444'))]
    if branches!=expected_branches or incoming!=[(95,'je',bytes.fromhex('7444'))] or returns!=[165]:
        raise ValueError('HUD bypass terminal control flow differs')
    # Relocating the unchanged JE gives these exact owner successors.
    if BYPASS[3]+2!=0x2ceba or BYPASS[3]+2+raw[96]!=0x2cefe:
        raise ValueError('HUD bypass owner continuation differs')
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
