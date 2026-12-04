"""Bind only verified board teleport sections from a complete ordinary C context."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_JUMP, CS_GRP_CALL, CS_GRP_RET, CS_GRP_INT, CS_GRP_IRET, CS_GRP_BRANCH_RELATIVE, CS_OP_IMM
from verify_c_leaf import parsed_leaf_object

MODEL=json.loads((Path(__file__).parent/'data/board-teleport-context.json').read_text())
PUBLIC=MODEL['public']
BASE,SIZE=MODEL['base'],MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])


@lru_cache(maxsize=8)
def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=((1,0,PUBLIC),) or len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']
            or set(DATA)&set(FUNCTIONS)):
        raise ValueError('Board teleport context layout or namespaces differ')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256']:
        raise ValueError('Board teleport complete CODE context differs')
    observed=[];occupied=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.frame!=(1,2)
                or f.target[0]!=2 or not 0<f.target[1]<len(names) or f.displacement
                or not 0<=f.offset<=SIZE-4
                or occupied.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported board teleport fixup form')
        occupied.update(range(f.offset,f.offset+4));name=names[f.target[1]]
        addend=int.from_bytes(raw[f.offset:f.offset+4],'little')
        if f.relative:
            if name not in FUNCTIONS or not f.offset or raw[f.offset-1]!=0xe8 or addend:
                raise ValueError('Board teleport CODE call differs')
        elif name not in DATA:
            raise ValueError('Board teleport requires DATA fixup')
        observed.append([f.offset,name,f.relative,addend])
    if observed!=MODEL['fixups']:
        raise ValueError('Board teleport complete fixup inventory differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(raw,BASE));boundaries={i.address-BASE for i in instructions}|{SIZE}
    if sum(i.size for i in instructions)!=SIZE:
        raise ValueError('Board context contains undecoded instructions')
    decoded={i.address-BASE:i for i in instructions}
    if SIZE-1 not in decoded or bytes(decoded[SIZE-1].bytes)!=b'\xc3':
        raise ValueError('Board teleport private decoded RET differs')
    for site,name,relative,addend in observed:
        if relative and (site-1 not in decoded or not decoded[site-1].group(CS_GRP_CALL)
                         or decoded[site-1].size!=5):
            raise ValueError('Board teleport CODE field is not a decoded call')
    selected=[];previous=0;symbols=set();placed=[]
    for symbol,begin,end,address in sorted(SECTIONS,key=lambda r:r[1]):
        if (symbol in symbols or not previous<=begin<end<SIZE or begin not in boundaries
                or end not in boundaries or not MODEL['placement_bounds'][0]<=address<address+end-begin<=MODEL['placement_bounds'][1]):
            raise ValueError('Board teleport section ownership differs')
        if any(address<hi and lo<address+end-begin for lo,hi in placed):
            raise ValueError('Board teleport placed sections overlap')
        placed.append((address,address+end-begin))
        symbols.add(symbol);previous=end
        for i in instructions:
            if not begin<=i.address-BASE<end:continue
            if any(i.group(g) for g in (CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET)):
                raise ValueError('Board teleport selected return or interrupt')
            if i.group(CS_GRP_CALL):
                if i.address-BASE+1 not in {site for site,_,relative,_ in observed if relative}:
                    raise ValueError('Board teleport unmodeled call')
            elif i.group(CS_GRP_BRANCH_RELATIVE) and not i.group(CS_GRP_JUMP):
                raise ValueError('Board teleport unmodeled relative transfer')
            if i.group(CS_GRP_JUMP):
                if len(i.operands)!=1 or i.operands[0].type!=CS_OP_IMM:
                    raise ValueError('Board teleport requires direct branches')
                target=i.operands[0].imm-BASE
                if target not in boundaries or not begin<=target<end:raise ValueError('Board branch target is not an instruction')
                selected.append([i.address-BASE,target])
    if selected!=MODEL['branches']:
        raise ValueError('Board teleport selected branch targets differ')
    return raw,tuple((site,name,relative,addend) for site,name,relative,addend in observed)


def bind_section(blob,symbol,address=None,code_bindings=None):
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Board teleport requires empty CODE metadata')
    selected=[row for row in SECTIONS if row[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown board teleport section')
    _,begin,end,target=selected[0]
    if address!=target:raise ValueError('Board teleport section placement differs')
    raw,fields=verify_context(bytes(blob));result=bytearray(raw[begin:end]);refs={}
    for site,name,relative,addend in fields:
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Board teleport fixup crosses section boundary')
        if not begin<=site<end:continue
        if relative:
            displacement=FUNCTIONS[name]+addend-(address+site-begin+4)
            if not -0x80000000<=displacement<=0x7fffffff:
                raise ValueError('Board relative call displacement overflow')
            value=displacement&0xffffffff
        else:
            value=DATA[name]+addend
            if not 0<=value<=0xffffffff:raise ValueError('Board DATA target overflow')
            refs[site-begin]=value
        pack_into('<I',result,site-begin,value)
    return bytes(result),refs


def verified_context_tables(blob,rows):
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Board teleport attribution ownership differs')
    for symbol,begin,end,address in SECTIONS:
        body,refs=bind_section(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(body).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Board teleport attribution section differs')
    return ()
