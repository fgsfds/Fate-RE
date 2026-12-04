"""Opt-in prefix tables for frozen, original-address compiler contexts."""
from capstone import CS_GRP_JUMP, CS_GRP_CALL, CS_GRP_BRANCH_RELATIVE
from capstone.x86 import X86_OP_MEM, X86_OP_IMM, X86_OP_REG, X86_REG_CS, X86_REG_EAX

def configuration(model, raw, publics, owner_bounds):
    keys={'table_prefix','tables','code_fixups','code_targets'}
    if not keys.intersection(model):return 0,{},{}
    if not keys<=model.keys():raise ValueError('Incomplete context table metadata')
    prefix=model['table_prefix']
    if (type(prefix) is not int or not 0<prefix<len(raw) or prefix%4
            or len(publics)!=1 or publics[0][:2]!=(1,prefix)):
        raise ValueError('Context table prefix/public layout differs')
    cursor=0;tables={}
    for offset,size,address in model['tables']:
        if (type(offset) is not int or type(size) is not int or type(address) is not int
                or offset!=cursor or size<=0 or size%4 or offset+size>prefix
                or address!=owner_bounds[0]-prefix+offset):
            raise ValueError('Context table range or placement differs')
        tables[offset]=(size,address);cursor+=size
    if cursor!=prefix:raise ValueError('Context prefix is not entirely table data')
    rows=model['code_fixups']
    if (any(not isinstance(row,list) or len(row)!=2 or
            any(type(v) is not int for v in row) for row in rows)
            or len({row[0] for row in rows})!=len(rows)):
        raise ValueError('Context CODE fixup inventory differs')
    internal=dict(rows)
    slots=set(range(0,prefix,4))
    if (not slots<=internal.keys()
            or any(not prefix<=internal[site]<len(raw)-1 for site in slots)
            or any(not prefix<=site<=len(raw)-4 or target not in tables
                   for site,target in rows if site not in slots)):
        raise ValueError('Context table slot or dispatch target differs')
    dispatch=[target for site,target in rows if site not in slots]
    if len(dispatch)!=len(tables) or set(dispatch)!=set(tables):
        raise ValueError('Context tables require one dispatch each')
    if any(not isinstance(key,str) or not key.isdecimal() or str(int(key))!=key
           for key in model['code_targets']):
        raise ValueError('Context CODE target keys differ')
    targets={int(key):value for key,value in model['code_targets'].items()}
    entries={internal[site] for site in slots}
    if (len(targets)!=len(model['code_targets']) or set(targets)!=set(tables)|entries
            or any(targets[offset]!=address for offset,(_,address) in tables.items())
            or any(type(targets[key]) is not int or not owner_bounds[0]<=targets[key]<owner_bounds[1]
                   for key in entries)):
        raise ValueError('Context CODE target translation differs')
    return prefix,tables,internal

def dispatches(raw, decoded, prefix, tables, internal):
    result={}
    for site,target in internal.items():
        if site<prefix:continue
        matches=[ins for ins in decoded.values()
                 if ins.address+ins.disp_offset==site and ins.disp_size==4]
        if len(matches)!=1:raise ValueError('Context dispatch is not a displacement operand')
        ins=matches[0]
        if (not ins.group(CS_GRP_JUMP) or ins.mnemonic!='jmp' or ins.size!=8
                or len(ins.operands)!=1 or ins.operands[0].type!=X86_OP_MEM):
            raise ValueError('Context CODE operand is not an indirect switch')
        mem=ins.operands[0].mem
        if mem.segment!=X86_REG_CS or mem.base or mem.index!=X86_REG_EAX or mem.scale!=4 or mem.disp!=target:
            raise ValueError('Context switch address form differs')
        result[ins.address]=target
    protected=[]
    for address,table in result.items():
        ins=decoded[address]
        predecessors=[row for row in decoded.values() if row.address+row.size==address]
        if len(predecessors)!=1:raise ValueError('Context switch bounds guard differs')
        branch=predecessors[0]
        comparisons=[row for row in decoded.values() if row.address+row.size==branch.address]
        if len(comparisons)!=1:raise ValueError('Context switch bounds guard differs')
        compare=comparisons[0]
        if (branch.mnemonic!='ja' or len(branch.operands)!=1 or branch.operands[0].type!=X86_OP_IMM
                or branch.operands[0].imm not in decoded
                or branch.address<=branch.operands[0].imm<address+ins.size
                or compare.mnemonic!='cmp' or len(compare.operands)!=2
                or compare.operands[0].type!=X86_OP_REG or compare.operands[0].reg!=X86_REG_EAX
                or compare.operands[0].size!=4 or compare.operands[1].type!=X86_OP_IMM
                or compare.operands[1].imm!=tables[table][0]//4-1):
            raise ValueError('Context switch bounds guard differs')
        protected.append((branch.address,address+ins.size))
    # Transfers and table slots may enter the CMP, but cannot bypass its flags.
    for ins in decoded.values():
        if not any(ins.group(kind) for kind in (CS_GRP_JUMP,CS_GRP_CALL,CS_GRP_BRANCH_RELATIVE)):continue
        if len(ins.operands)==1 and ins.operands[0].type==X86_OP_IMM:
            if any(lo<=ins.operands[0].imm<hi for lo,hi in protected):
                raise ValueError('Context branch bypasses switch bounds guard')
        elif ins.address not in result:
            raise ValueError('Context has an untyped indirect transfer')
    if any(lo<=internal[site]<hi for site in range(0,prefix,4) for lo,hi in protected):
        raise ValueError('Context slot bypasses switch bounds guard')
    for table,(size,_) in tables.items():
        for site in range(table,table+size,4):
            if internal[site] not in decoded or raw[internal[site]:internal[site]+1]==b'\xc3':
                raise ValueError('Context table target is not an instruction entry')
    return result
