"""Guard one complete merged listener/finish context and two internal exits.

Its two excluded external transfers are authorized only at literal sites,
with their exact opcode, OMF class, addend and restore target. The ordinary
phase verifier remains unchanged.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_CALL,CS_GRP_JUMP,CS_GRP_RET,CS_OP_IMM
import player_motion_context as guard
from verify_c_leaf import parsed_leaf_object

MODEL=json.loads((Path(__file__).parent/'data/render-listener-finish.json').read_text(encoding='utf-8'))
PUBLICS=('render_listener_finish_',)
SIZE=290
OWNER_BOUNDS=(0x2d096,0x2d1bd)
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
CUTS=(('listener_rank_player_count_exit',10,16,0x2d0a0),
      ('listener_rank_local_player_exit',29,35,0x2d0b3))
ANCHORS={'157':0x2d133}
BRANCHES=[[10,157,0x2d133],[29,157,0x2d133]]
TAILS={266:(264,b'\x0f\x86',6),286:(285,b'\xe9',5)}
RESTORE=0x3460a

@lru_cache(maxsize=8)
def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (MODEL['size']!=SIZE or tuple(MODEL['owner_bounds'])!=OWNER_BOUNDS
          or SECTIONS!=CUTS or MODEL['continuations']!=ANCHORS or MODEL['branches']!=BRANCHES
          or publics!=((1,0,PUBLICS[0]),) or publics!=tuple(map(tuple,MODEL['publics']))
          or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']
          or len(segments)<2 or segments[1]['cls']!='CODE'
          or any(segment and segment['data'] for segment in segments[2:])
          or set(DATA)&set(FUNCTIONS) or FUNCTIONS.get('restoreinterpolations_')!=RESTORE):
        raise ValueError('Listener/finish context layout or ownership differs')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256']:
        raise ValueError('Listener/finish complete CODE differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(raw,0));decoded={i.address:i for i in instructions}
    if (sum(i.size for i in instructions)!=SIZE or any(i.group(CS_GRP_RET) for i in instructions)
          or decoded.get(285) is None or bytes(decoded[285].bytes)!=b'\xe9\0\0\0\0'):
        raise ValueError('Listener/finish terminal transfer differs')
    fields=set();observed=[];tails=set();calls=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.frame!=(1,2)
              or f.target[0]!=2 or not 0<f.target[1]<len(names) or f.displacement
              or not 0<=f.offset<=SIZE-4 or fields.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Listener/finish OMF field form differs')
        fields.update(range(f.offset,f.offset+4))
        name=names[f.target[1]];addend=int.from_bytes(raw[f.offset:f.offset+4],'little')
        if f.relative:
            if addend or name not in FUNCTIONS:
                raise ValueError('Listener/finish relative CODE target differs')
            if f.offset in TAILS:
                at,opcode,width=TAILS[f.offset];ins=decoded.get(at)
                if (name!='restoreinterpolations_' or ins is None or ins.size!=width
                      or not ins.group(CS_GRP_JUMP) or bytes(ins.bytes)!=opcode+b'\0'*4
                      or any(max(a,at)<min(b,at+width) for _,a,b,_ in SECTIONS)):
                    raise ValueError('Listener/finish excluded external tail differs')
                tails.add(f.offset)
            else:
                ins=decoded.get(f.offset-1)
                if ins is None or ins.size!=5 or bytes(ins.bytes[:1])!=b'\xe8' or not ins.group(CS_GRP_CALL):
                    raise ValueError('Listener/finish relative field is not an authorized call')
                calls.add(ins.address)
        elif name not in DATA:
            raise ValueError('Listener/finish absolute field is not DATA')
        observed.append([f.offset,name,f.relative,addend])
    if observed!=MODEL['fixups'] or tails!=set(TAILS):
        raise ValueError('Listener/finish complete fixup inventory differs')
    external_starts={value[0] for value in TAILS.values()}
    for ins in instructions:
        if ins.group(CS_GRP_CALL) and ins.address not in calls:
            raise ValueError('Listener/finish unmodeled call')
        if not ins.group(CS_GRP_JUMP):continue
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            raise ValueError('Listener/finish indirect transfer')
        if ins.address not in external_starts and ins.operands[0].imm not in decoded:
            raise ValueError('Listener/finish internal target differs')
    boundaries=set(MODEL['owner_boundaries'])
    if not set(OWNER_BOUNDS)<=boundaries or 0x2d133 not in boundaries or 157 not in decoded:
        raise ValueError('Listener/finish continuation boundary differs')
    for name,a,b,address in SECTIONS:
        ins=decoded.get(a)
        if (ins is None or ins.size!=b-a or not ins.group(CS_GRP_JUMP)
              or bytes(ins.bytes)!={10:bytes.fromhex('0f8c8d000000'),29:bytes.fromhex('0f847a000000')}[a]
              or ins.operands[0].imm!=157 or address not in boundaries or address+b-a not in boundaries
              or address+157-a!=0x2d133):
            raise ValueError('Listener/finish selected guard target differs')
    return raw,tuple(tuple(row) for row in observed)

def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)

def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
