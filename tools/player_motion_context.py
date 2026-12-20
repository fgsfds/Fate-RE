"""Guard complete player-motion C contexts and explicitly owned placements."""
from hashlib import sha256
from struct import pack_into
from capstone import (Cs,CS_ARCH_X86,CS_MODE_32,CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_RET,
                      CS_GRP_INT,CS_GRP_IRET,CS_GRP_BRANCH_RELATIVE,CS_OP_IMM)
from verify_c_leaf import parsed_leaf_object
import context_switch_tables as switch_tables

PHASE_BOUNDS=(0x2b49f,0x2b659)


def verify_context(blob,MODEL,SECTIONS,*,owner_bounds=PHASE_BOUNDS,terminal_jumps=(),return_cleanups=(),phase_frame=None):
    if "shared_private_return" in MODEL:
        raise ValueError("Shared private exits require wrapper-owned authorization")
    SIZE=MODEL["size"];DATA,FUNCTIONS=MODEL["data"],MODEL["functions"]
    OWNER_BOUNDS=tuple(owner_bounds)
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=tuple(tuple(row) for row in MODEL['publics'])
            or len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or list(names)!=MODEL['externals'] or sorted(groups)!=MODEL['flat_groups']
            or set(DATA)&set(FUNCTIONS)):
        raise ValueError('Player motion public, segment or namespace layout differs')
    raw=bytes(segments[1]['data'])
    if len(raw)!=SIZE or sha256(raw).hexdigest()!=MODEL['sha256']:
        raise ValueError('Player motion complete CODE context differs')
    prefix,tables,internal=switch_tables.configuration(MODEL,raw,publics,OWNER_BOUNDS)
    observed=[];all_fields=[];observed_code=[];fields=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9
                or f.frame!=(1,2)
                or not (f.target[0]==2 and 0<f.target[1]<len(names)
                        or prefix and f.target==(0,1) and not f.relative)
                or f.displacement or not 0<=f.offset<=SIZE-4
                or fields.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported late DATA fixup form')
        addend=int.from_bytes(raw[f.offset:f.offset+4],'little')
        if f.target==(0,1):
            observed_code.append([f.offset,addend])
            all_fields.append([f.offset,None,False,addend])
            fields.update(range(f.offset,f.offset+4))
            continue
        name=names[f.target[1]]
        if f.relative:
            if name not in FUNCTIONS or not f.offset or raw[f.offset-1]!=0xe8 or addend:
                raise ValueError('Player motion relative CODE fixup differs')
        elif name not in DATA:raise ValueError('Player motion fixup is not DATA')
        fields.update(range(f.offset,f.offset+4))
        observed.append([f.offset,name,f.relative,addend])
        all_fields.append(observed[-1])
    if observed!=MODEL['fixups']:raise ValueError('Player motion complete fixup inventory differs')
    if observed_code!=MODEL.get('code_fixups',[]):raise ValueError('Context complete CODE fixup inventory differs')
    machine=Cs(CS_ARCH_X86,CS_MODE_32);machine.detail=True
    instructions=list(machine.disasm(raw[prefix:],prefix));decoded={i.address:i for i in instructions}
    boundaries=set(decoded)|{SIZE}
    if sum(i.size for i in instructions)!=SIZE-prefix:raise ValueError('Player motion incomplete instruction stream')
    starts=[at for segment,at,name in publics]
    if starts!=sorted(set(starts)) or any(segment!=1 for segment,_,_ in publics):
        raise ValueError('Player motion public ownership differs')
    functions=list(zip(starts,starts[1:]+[SIZE]))
    indirect=switch_tables.dispatches(raw,decoded,prefix,tables,internal) if prefix else {}
    # A wrapper may authorize an exact decoded terminal tail jump. This does
    # not authorize selecting its jump/normalizer, or change ordinary RET rules.
    exits={}
    for lo,hi,site,target in terminal_jumps:
        ins=decoded.get(site)
        if ((lo,hi) not in functions or (lo,hi) in exits or lo not in decoded
                or ins is None or not ins.group(CS_GRP_JUMP) or ins.mnemonic!='jmp'
                or site+ins.size!=hi or len(ins.operands)!=1
                or ins.operands[0].type!=CS_OP_IMM or ins.operands[0].imm!=target
                or target not in decoded or lo<=target<hi):
            raise ValueError('Player motion terminal jump authorization differs')
        exits[lo,hi]=site
    # Explicit callee cleanup belongs to the complete private ABI, not a placed RET.
    returns={}
    for lo,hi,cleanup in return_cleanups:
        site=hi-3;ins=decoded.get(site)
        if ((lo,hi) not in functions or (lo,hi) in exits or (lo,hi) in returns
                or type(cleanup) is not int or not 0<cleanup<=0xfffc or cleanup%4
                or ins is None or bytes(ins.bytes)!=b'\xc2'+cleanup.to_bytes(2,'little')
                or not ins.group(CS_GRP_RET) or site+ins.size!=hi):
            raise ValueError('Player motion private return cleanup differs')
        returns[lo,hi]=site
    if any(lo not in decoded or ((lo,hi) not in exits and (lo,hi) not in returns and
           (hi-1 not in decoded or bytes(decoded[hi-1].bytes)!=b'\xc3'))
           for lo,hi in functions):
        raise ValueError('Player motion decoded public or private RET differs')
    for lo,hi in functions:
        if (lo,hi) not in exits and (lo,hi) not in returns:returns[lo,hi]=hi-1
    calls={site-1:name for site,name,relative,_ in observed if relative}
    if any(site not in decoded or not decoded[site].group(CS_GRP_CALL) or decoded[site].size!=5 for site in calls):
        raise ValueError('Player motion relative fixup is not a decoded call')
    owner_boundaries=set(MODEL['owner_boundaries'])
    if tuple(MODEL['owner_bounds'])!=OWNER_BOUNDS or not set(OWNER_BOUNDS)<=owner_boundaries:
        raise ValueError('Player motion owner bounds differ')
    mapped={};destinations=set();sources=set();symbols=set();chosen=[]
    for symbol,begin,end,address in SECTIONS:
        if (symbol in symbols or begin not in boundaries or end not in boundaries
                or not any(lo<=begin<end<hi for lo,hi in functions)
                or destinations.intersection(range(address,address+end-begin))
                or not OWNER_BOUNDS[0]<=address<address+end-begin<=OWNER_BOUNDS[1]):
            raise ValueError('Player motion source or destination ownership differs')
        if any(begin<=site<end for site in exits.values()):
            raise ValueError('Player motion terminal tail jump cannot be selected')
        symbols.add(symbol);sources.update(range(begin,end))
        destinations.update(range(address,address+end-begin))
        for i in instructions:
            if not begin<=i.address<end:continue
            destination=address+i.address-begin
            if destination not in owner_boundaries or destination+i.size not in owner_boundaries:
                raise ValueError('Player motion placed instruction boundary differs')
            if any(i.group(g) for g in (CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET)):
                raise ValueError('Player motion selected transfer is unsupported')
            if i.group(CS_GRP_CALL) and i.address not in calls:
                raise ValueError('Player motion unmodeled call')
            if i.group(CS_GRP_BRANCH_RELATIVE) and not i.group(CS_GRP_JUMP) and not i.group(CS_GRP_CALL):
                raise ValueError('Player motion unmodeled relative transfer')
            mapped[i.address]=destination;chosen.append(i)
    # Repeated casts may reuse exactly the same private instruction span.
    # Reused instructions cannot contain a transfer or receive a private jump.
    from itertools import combinations
    declared=MODEL.get('source_reuse',[])
    if any(not isinstance(pair,list) or len(pair)!=2 or any(not isinstance(name,str) for name in pair)
           or len(set(pair))!=2 for pair in declared):
        raise ValueError('Player motion malformed source reuse')
    expected={tuple(sorted(pair)) for pair in declared};reuse_observed=set()
    private_targets=set()
    for ins in instructions:
        if not ins.group(CS_GRP_JUMP):continue
        if len(ins.operands)!=1 or ins.operands[0].type!=CS_OP_IMM:
            if declared:raise ValueError('Player motion indirect jump makes reuse ambiguous')
        else:private_targets.add(ins.operands[0].imm)
    if len(expected)!=len(declared):raise ValueError('Player motion duplicate source reuse')
    for one,two in combinations(SECTIONS,2):
        if max(one[1],two[1])<min(one[2],two[2]):
            if (one[1:3]!=two[1:3]
                    or any(one[1]<=target<one[2] for target in private_targets)
                    or any(one[1]<=ins.address<one[2] and
                           any(ins.group(g) for g in (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_RET,CS_GRP_INT,CS_GRP_IRET))
                           for ins in instructions)):
                raise ValueError('Player motion ambiguous source ownership')
            reuse_observed.add(tuple(sorted((one[0],two[0]))))
    if reuse_observed!=expected:raise ValueError('Player motion source reuse inventory differs')
    # A complete phase can branch to the first private epilogue instruction.
    # In the enclosing routine this is the next phase, with the frame intact.
    # Only the wrapper may authorize that endpoint and both omitted sequences.
    permitted=owner_boundaries-{OWNER_BOUNDS[1]}
    if phase_frame is not None:
        prologue,epilogue=phase_frame
        start,end=len(prologue),SIZE-len(epilogue)
        if (not prologue or not epilogue or functions!=[(0,SIZE)]
                or not raw.startswith(prologue) or not raw.endswith(epilogue)
                or len(SECTIONS)!=1 or SECTIONS[0][1:]!=(start,end,OWNER_BOUNDS[0])
                or end-start!=OWNER_BOUNDS[1]-OWNER_BOUNDS[0]
                or not fields.issubset(sources)
                or MODEL['continuations']!={str(end):OWNER_BOUNDS[1]}):
            raise ValueError('Player motion complete phase frame or endpoint differs')
        permitted=owner_boundaries
    anchors={int(k):v for k,v in MODEL['continuations'].items()}
    if (set(anchors)&set(mapped) or set(anchors.values())&destinations
            or any(k not in decoded or v not in permitted for k,v in anchors.items())):
        raise ValueError('Player motion retained continuation ownership differs')
    branches=[];used=set();selected_switches=set()
    for i in chosen:
        if not i.group(CS_GRP_JUMP):continue
        if len(i.operands)!=1 or i.operands[0].type!=CS_OP_IMM:
            if i.address not in indirect:raise ValueError('Player motion requires a direct branch')
            table=indirect[i.address];size,_=tables[table]
            for site in range(table,table+size,4):
                target=internal[site]
                if not any(lo<=i.address<hi and lo<=target<returns.get((lo,hi),hi-1)
                           for lo,hi in functions):
                    raise ValueError('Context switch target leaves its function')
                expected=mapped.get(target,anchors.get(target))
                if expected is None or MODEL['code_targets'].get(str(target))!=expected:
                    raise ValueError('Context switch target ownership differs')
                if target in anchors:used.add(target)
            selected_switches.add(i.address)
            continue
        target=i.operands[0].imm
        if not any(lo<=i.address<hi and lo<=target<returns.get((lo,hi),hi-1) for lo,hi in functions):
            raise ValueError('Player motion branch leaves its C function')
        expected=mapped.get(target,anchors.get(target))
        if expected is None or mapped[i.address]+target-i.address!=expected:
            raise ValueError('Player motion branch continuation differs')
        if target in anchors:used.add(target)
        branches.append([i.address,target,expected])
    if selected_switches!=set(indirect):raise ValueError('Context switch dispatch inventory differs')
    if sorted(branches)!=sorted(MODEL['branches']) or used!=set(anchors):
        raise ValueError('Player motion selected branch inventory differs')
    return raw,tuple(tuple(row) for row in all_fields)


def bind_section(blob,symbol,address=None,code_bindings=None,*,model,sections,verify):
    MODEL,SECTIONS=model,sections
    DATA,FUNCTIONS=MODEL["data"],MODEL["functions"]
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Player motion requires empty CODE metadata')
    selected=[r for r in SECTIONS if r[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown player-motion section')
    _,begin,end,target=selected[0]
    if address!=target:raise ValueError('Player motion section placement differs')
    raw,fields=verify(bytes(blob));body=bytearray(raw[begin:end]);refs={}
    for site,name,relative,addend in fields:
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Player motion fixup crosses section boundary')
        if not begin<=site<end:continue
        if name is None:
            if code_bindings is None:raise ValueError('Context switch requires explicit CODE output')
            value=MODEL['code_targets'][str(addend)]-0x10000
            if not 0<=value<=0xffffffff:raise ValueError('Context CODE target overflow')
            refs[site-begin]=value;code_bindings[site-begin]=value
        elif relative:
            displacement=FUNCTIONS[name]+addend-(address+site-begin+4)
            if not -0x80000000<=displacement<=0x7fffffff:
                raise ValueError('Player motion relative call overflow')
            value=displacement&0xffffffff
        else:
            # OMF stores the signed displacement as a raw 32-bit field.
            signed_addend=addend if addend<0x80000000 else addend-0x100000000
            value=DATA[name]+signed_addend
            if not 0<=value<=0xffffffff:raise ValueError('Player motion DATA target overflow')
            refs[site-begin]=value
        pack_into('<I',body,site-begin,value)
    return bytes(body),refs


def verified_context_tables(blob,rows,*,sections,bind):
    SECTIONS=sections
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Player motion attribution ownership differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Player motion attribution extent, hash or LE count differs')
    return ()
