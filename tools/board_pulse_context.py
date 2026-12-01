"""Shared full-context guards for C-derived sections of the board pulse phase."""
from hashlib import sha256
from struct import pack_into
from capstone import Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM
from verify_c_leaf import parsed_leaf_object
BOARD_BOUNDS=(0x2a56e,0x2a56e+3579)

def verify_context(blob,model,sections):
    MODEL,SECTIONS,SIZE=model,sections,model['size']
    expected=tuple(tuple(row) for row in model.get('publics',[(1,0,model.get('public'))]))
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=expected or len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']):
        raise ValueError('Pulse context layout differs')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256']:
        raise ValueError('Pulse complete CODE context or private RET differs')
    starts=sorted(start for segment,start,_ in publics)
    ranges=list(zip(starts,starts[1:]+[SIZE]))
    if len(set(starts))!=len(starts) or any(lo>=hi or raw[hi-1:hi]!=b'\xc3' for lo,hi in ranges):
        raise ValueError('Pulse private return differs')
    DATA=model['data']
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
    by_address={i.address:i for i in instructions}
    if any(lo not in by_address or hi-1 not in by_address or bytes(by_address[hi-1].bytes)!=b'\xc3' or not by_address[hi-1].group(CS_GRP_RET) for lo,hi in ranges):
        raise ValueError('Pulse public boundary or decoded return differs')
    bounds=MODEL.get('placement_bounds',[0x2a66a,0x2a708])
    if not BOARD_BOUNDS[0]<=bounds[0]<bounds[1]<=BOARD_BOUNDS[1]:
        raise ValueError('Pulse placement bounds differ')
    reuse_rows=MODEL.get('source_reuse',[])
    reuse={frozenset(row) for row in reuse_rows}
    required={frozenset((left[0],right[0])) for index,left in enumerate(SECTIONS)
              for right in SECTIONS[index+1:] if left[1]<right[2] and right[1]<left[2]}
    if (any(len(row)!=2 for row in reuse_rows) or any(len(row)!=2 for row in reuse)
            or len(reuse)!=len(reuse_rows) or reuse!=required):
        raise ValueError('Pulse source reuse inventory differs')
    selected=[];symbols=set();placed=[]
    for symbol,begin,end,address in sorted(SECTIONS,key=lambda row:row[1]):
        if (symbol in symbols or not 0<=begin<end<SIZE
                or not any(lo<=begin<end<hi for lo,hi in ranges)
                or begin not in boundaries
                or end not in boundaries or not bounds[0]<=address<address+end-begin<=bounds[1]
                or any(address<hi and lo<address+end-begin for lo,hi in placed)):
            raise ValueError('Pulse section ownership or boundary differs')
        symbols.add(symbol);placed.append((address,address+end-begin))
        for i in instructions:
            if not begin<=i.address<end:continue
            if any(i.group(group) for group in (CS_GRP_CALL,CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET)):
                raise ValueError('Pulse selected section has an unsupported transfer')
            if i.group(CS_GRP_BRANCH_RELATIVE) and not i.group(CS_GRP_JUMP):
                raise ValueError('Pulse has an unmodeled relative transfer')
            if i.group(CS_GRP_JUMP):
                if len(i.operands)!=1 or i.operands[0].type!=CS_OP_IMM:
                    raise ValueError('Pulse requires a direct branch')
                target=i.operands[0].imm
                if not begin<=target<end or target not in boundaries:
                    raise ValueError('Pulse branch leaves its placed section')
                selected.append([i.address,target])
    if sorted({tuple(row) for row in selected})!=sorted(tuple(row) for row in MODEL['branches']):raise ValueError('Pulse selected branch targets differ')
    return raw,tuple((site,name,addend) for site,name,addend in observed)


def bind_section(blob,symbol,address=None,code_bindings=None,*,model,sections,verify):
    SECTIONS,DATA=sections,model['data']
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Pulse requires empty CODE metadata')
    selected=[row for row in SECTIONS if row[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown pulse section')
    _,begin,end,target=selected[0]
    if address!=target:raise ValueError('Pulse section placement differs')
    raw,fields=verify(bytes(blob));body=bytearray(raw[begin:end]);refs={}
    for site,name,addend in fields:
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Pulse fixup crosses section boundary')
        if not begin<=site<end:continue
        value=DATA[name]+addend
        if not 0<=value<=0xffffffff:raise ValueError('Pulse DATA target overflow')
        refs[site-begin]=value;pack_into('<I',body,site-begin,value)
    return bytes(body),refs


def verified_context_tables(blob,rows,*,sections,bind):
    SECTIONS=sections
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Pulse attribution ownership differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Pulse attribution section differs')
    return ()
