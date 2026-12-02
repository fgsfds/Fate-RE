"""Checked compiler context for ordered Z clamps, pose updates and status checks."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-pose-context.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2bbee, 0x2bdd8)
CANONICAL_CALL=('pose_valid_sound_call',0xb61,0xb66,0x2bdc5)
SOUND_SAMPLE=('pose_valid_sound_sample',0xb5c,0xb61,0x2bdc0)
CALL_ALIAS=('pose_invalid_sound_call',0xb61,0xb66,0x2bd7a)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    # Only this literal pose call alias is permitted. Generic source reuse
    # remains non-transfer-only and verifies the canonical call normally.
    if (SIZE!=2943 or tuple(tuple(r) for r in MODEL['publics'])!=((1,0,'update_player_pose_'),)
            or any(key in MODEL for key in ('call_alias','call_reuse'))
            or any(SECTIONS.count(r)!=1 for r in (CANONICAL_CALL,SOUND_SAMPLE,CALL_ALIAS))):
        raise ValueError('Pose sound call alias ownership differs')
    canonical=tuple(r for r in SECTIONS if r!=CALL_ALIAS)
    if (any(a<0xb66 and b>0xb61 for r in canonical if r!=CANONICAL_CALL for _,a,b,_ in (r,))
            or any(at<0x2bd7f and at+b-a>0x2bd7a for _,a,b,at in canonical)
            or any(a<=0xb22<b for _,a,b,_ in canonical)):
        raise ValueError('Pose sound alias source, destination or predecessor overlaps')
    raw,fields=guard.verify_context(bytes(blob),MODEL,canonical,owner_bounds=OWNER_BOUNDS)
    verify_sound_alias(raw,fields)
    return raw,fields

def verify_sound_alias(raw,fields):
    from struct import pack
    from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,
                          CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
    if (raw[0xb61:0xb66]!=bytes.fromhex('e800000000')
            or raw[0xb22:0xb24]!=bytes.fromhex('eb3d')
            or MODEL['functions'].get('play_positioned_sound_')!=0x34f76
            or FUNCTIONS.get('play_positioned_sound_')!=0x34f76
            or [r for r in fields if 0xb61<=r[0]<0xb66]!=[(0xb62,'play_positioned_sound_',True,0)]
            or not {0x2bd7a,0x2bd7f,0x2bdc5,0x2bdca}<=set(MODEL['owner_boundaries'])):
        raise ValueError('Pose sound alias typed call or owner boundaries differ')
    if any(site<0xb24 and site+4>0xb22 for site,_,_,_ in fields):
        raise ValueError('Pose sound alias private transfer fixup overlaps predecessor')
    if (any(0xb61<=target<0xb66 for _,target,_ in MODEL['branches'])
            or any(0xb61<=int(k)<0xb66 or any(lo<=v<hi for lo,hi in ((0x2bd7a,0x2bd7f),(0x2bdc5,0x2bdca)))
                   for k,v in MODEL['continuations'].items())):
        raise ValueError('Pose sound alias cannot receive selected or anchored ingress')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    ops=list(machine.disasm(raw,0));decoded={i.address:i for i in ops};incoming=[]
    calls={at-1 for at,_,relative,_ in fields if relative}
    for ins in ops:
        if ins.group(CS_GRP_CALL):
            if ins.address not in calls:raise ValueError('Pose sound alias has unmodeled private call')
            continue
        if not any(ins.group(g) for g in (CS_GRP_JUMP,CS_GRP_BRANCH_RELATIVE)):continue
        if any(site<ins.address+ins.size and site+4>ins.address for site,_,_,_ in fields):
            raise ValueError('Pose sound alias private transfer fixup overlaps decoded branch')
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            raise ValueError('Pose sound alias requires direct private control flow')
        if 0xb61<=ins.operands[0].imm<0xb66:
            incoming.append((ins.address,ins.operands[0].imm,bytes(ins.bytes)))
    if incoming!=[(0xb22,0xb61,bytes.fromhex('eb3d'))] or decoded[0xb61].size!=5:
        raise ValueError('Pose sound alias incoming control flow differs')
    for address,expected in ((0x2bd7a,'e8f7910000'),(0x2bdc5,'e8ac910000')):
        body=b'\xe8'+pack('<i',0x34f76-(address+5))
        if body.hex()!=expected:raise ValueError('Pose sound alias return/target differs')

def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
