"""Guard the complete C pulse loop and place two internally branched sections."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP
from verify_c_leaf import parsed_leaf_object

MODEL=json.loads((Path(__file__).parent/'data/board-pulse-context.json').read_text())
PUBLIC,SIZE=MODEL['public'],MODEL['size']
DATA,FUNCTIONS=MODEL['data'],{}
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])


@lru_cache(maxsize=8)
def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=((1,0,PUBLIC),) or len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']):
        raise ValueError('Pulse context layout differs')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256'] or raw[-1:]!=b'\xc3':
        raise ValueError('Pulse complete CODE context or private RET differs')
    observed=[];occupied=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.relative
                or f.frame!=(1,2) or f.target[0]!=2 or not 0<f.target[1]<len(names)
                or f.displacement or not 0<=f.offset<=SIZE-4
                or occupied.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported pulse DATA fixup form')
        occupied.update(range(f.offset,f.offset+4));name=names[f.target[1]]
        if name not in DATA:raise ValueError('Pulse fixup is not DATA')
        observed.append([f.offset,name,int.from_bytes(raw[f.offset:f.offset+4],'little')])
    if observed!=MODEL['fixups']:raise ValueError('Pulse complete fixup inventory differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(raw,0));boundaries={i.address for i in instructions}|{SIZE}
    if sum(i.size for i in instructions)!=SIZE:raise ValueError('Pulse instruction stream is incomplete')
    selected=[];previous=0;symbols=set();placed=[]
    for symbol,begin,end,address in sorted(SECTIONS,key=lambda row:row[1]):
        if (symbol in symbols or not previous<=begin<end<SIZE or begin not in boundaries
                or end not in boundaries or not 0x2a66a<=address<address+end-begin<=0x2a708
                or any(address<hi and lo<address+end-begin for lo,hi in placed)):
            raise ValueError('Pulse section ownership or boundary differs')
        symbols.add(symbol);previous=end;placed.append((address,address+end-begin))
        for i in instructions:
            if begin<=i.address<end and i.group(CS_GRP_JUMP):
                target=i.operands[0].imm
                if not begin<=target<end or target not in boundaries:
                    raise ValueError('Pulse branch leaves its placed section')
                selected.append([i.address,target])
    if selected!=MODEL['branches']:raise ValueError('Pulse selected branch targets differ')
    return raw,tuple((site,name,addend) for site,name,addend in observed)


def bind_section(blob,symbol,address=None,code_bindings=None):
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Pulse requires empty CODE metadata')
    selected=[row for row in SECTIONS if row[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown pulse section')
    _,begin,end,target=selected[0]
    if address!=target:raise ValueError('Pulse section placement differs')
    raw,fields=verify_context(bytes(blob));body=bytearray(raw[begin:end]);refs={}
    for site,name,addend in fields:
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Pulse fixup crosses section boundary')
        if not begin<=site<end:continue
        value=DATA[name]+addend
        if not 0<=value<=0xffffffff:raise ValueError('Pulse DATA target overflow')
        refs[site-begin]=value;pack_into('<I',body,site-begin,value)
    return bytes(body),refs


def verified_context_tables(blob,rows):
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Pulse attribution ownership differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind_section(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Pulse attribution section differs')
    return ()
