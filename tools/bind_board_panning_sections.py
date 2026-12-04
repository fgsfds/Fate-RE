"""Guard four C contexts and map their exact board-panning placements."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_RET,
                      CS_GRP_INT,CS_GRP_IRET,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
from verify_c_leaf import parsed_leaf_object

MODEL=json.loads((Path(__file__).parent/'data/board-panning-context.json').read_text())
PUBLICS=tuple(row[2] for row in MODEL['publics'])
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],{}
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
OWNER_BOUNDS=(0x2a7c9,0x2a8cb)


@lru_cache(maxsize=8)
def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=tuple(tuple(row) for row in MODEL['publics'])
            or len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']):
        raise ValueError('Panning public, segment or namespace layout differs')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256']:
        raise ValueError('Panning complete CODE context differs')
    observed=[];fields=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.relative
                or f.frame!=(1,2) or f.target[0]!=2 or not 0<f.target[1]<len(names)
                or f.displacement or not 0<=f.offset<=SIZE-4
                or fields.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported panning DATA fixup form')
        name=names[f.target[1]]
        if name not in DATA:raise ValueError('Panning fixup is not DATA')
        fields.update(range(f.offset,f.offset+4))
        observed.append([f.offset,name,int.from_bytes(raw[f.offset:f.offset+4],'little')])
    if observed!=MODEL['fixups']:raise ValueError('Panning complete fixup inventory differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(raw,0));decoded={i.address:i for i in instructions}
    boundaries=set(decoded)|{SIZE}
    if sum(i.size for i in instructions)!=SIZE:raise ValueError('Panning incomplete instruction stream')
    starts=[at for segment,at,name in publics]
    if starts!=sorted(set(starts)) or any(segment!=1 for segment,_,_ in publics):
        raise ValueError('Panning public ownership differs')
    functions=list(zip(starts,starts[1:]+[SIZE]))
    if any(lo not in decoded or hi-1 not in decoded or bytes(decoded[hi-1].bytes)!=b'\xc3'
           for lo,hi in functions):
        raise ValueError('Panning decoded public or private RET differs')
    owner_boundaries=set(MODEL['owner_boundaries'])
    if tuple(MODEL['owner_bounds'])!=OWNER_BOUNDS or not set(OWNER_BOUNDS)<=owner_boundaries:
        raise ValueError('Panning owner bounds differ')
    mapped={};destinations=set();sources=set();symbols=set();chosen=[]
    for symbol,begin,end,address in SECTIONS:
        if (symbol in symbols or begin not in boundaries or end not in boundaries
                or not any(lo<=begin<end<hi for lo,hi in functions)
                or sources.intersection(range(begin,end))
                or destinations.intersection(range(address,address+end-begin))
                or not OWNER_BOUNDS[0]<=address<address+end-begin<=OWNER_BOUNDS[1]):
            raise ValueError('Panning source or destination ownership differs')
        symbols.add(symbol);sources.update(range(begin,end))
        destinations.update(range(address,address+end-begin))
        for i in instructions:
            if not begin<=i.address<end:continue
            destination=address+i.address-begin
            if destination not in owner_boundaries or destination+i.size not in owner_boundaries:
                raise ValueError('Panning placed instruction boundary differs')
            if any(i.group(g) for g in (CS_GRP_CALL,CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET)):
                raise ValueError('Panning selected transfer is unsupported')
            if i.group(CS_GRP_BRANCH_RELATIVE) and not i.group(CS_GRP_JUMP):
                raise ValueError('Panning unmodeled relative transfer')
            mapped[i.address]=destination;chosen.append(i)
    anchors={int(k):v for k,v in MODEL['continuations'].items()}
    if (set(anchors)&set(mapped) or set(anchors.values())&set(mapped.values())
            or any(k not in decoded or v not in owner_boundaries-{OWNER_BOUNDS[1]} for k,v in anchors.items())):
        raise ValueError('Panning retained continuation ownership differs')
    branches=[];used=set()
    for i in chosen:
        if not i.group(CS_GRP_JUMP):continue
        if len(i.operands)!=1 or i.operands[0].type!=CS_OP_IMM:
            raise ValueError('Panning requires a direct branch')
        target=i.operands[0].imm
        if not any(lo<=i.address<hi and lo<=target<hi-1 for lo,hi in functions):
            raise ValueError('Panning branch leaves its C function')
        expected=mapped.get(target,anchors.get(target))
        if expected is None or mapped[i.address]+target-i.address!=expected:
            raise ValueError('Panning branch continuation differs')
        if target in anchors:used.add(target)
        branches.append([i.address,target,expected])
    if sorted(branches)!=sorted(MODEL['branches']) or used!=set(anchors):
        raise ValueError('Panning selected branch inventory differs')
    return raw,tuple(tuple(row) for row in observed)


def bind_section(blob,symbol,address=None,code_bindings=None):
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Panning requires empty CODE metadata')
    selected=[r for r in SECTIONS if r[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown panning section')
    _,begin,end,target=selected[0]
    if address!=target:raise ValueError('Panning section placement differs')
    raw,fields=verify_context(bytes(blob));body=bytearray(raw[begin:end]);refs={}
    for site,name,addend in fields:
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Panning fixup crosses section boundary')
        if not begin<=site<end:continue
        value=DATA[name]+addend
        if not 0<=value<=0xffffffff:raise ValueError('Panning DATA target overflow')
        refs[site-begin]=value;pack_into('<I',body,site-begin,value)
    return bytes(body),refs


def verified_context_tables(blob,rows):
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Panning attribution ownership differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind_section(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Panning attribution extent, hash or LE count differs')
    return ()
