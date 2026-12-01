"""Strict complete-context binding for selected Watcom switch-function spans."""
from hashlib import sha256
from verify_c_leaf import parsed_leaf_object

def verify_context(blob, cfg):
    segments, publics, names, groups, fixups = parsed_leaf_object(bytes(blob))
    if (publics != ((1, cfg.PREFIX, cfg.PUBLIC),) or len(segments) < 2
            or segments[1]['cls'] != 'CODE'
            or len(segments[1]['data']) != cfg.GROUP_SIZE
            or any(s and s['data'] for s in segments[2:])
            or tuple(names) != cfg.EXTERNALS or sorted(groups) != cfg.FLAT_GROUPS):
        raise ValueError('Selected switch compiler layout differs')
    raw = segments[1]['data']
    if sha256(raw).hexdigest() != cfg.CONTEXT_SHA256:
        raise ValueError('Selected switch complete CODE context differs')
    observed = []
    for f in fixups:
        if f.segment != 1 or not 0 <= f.offset <= len(raw)-4:
            raise ValueError('Selected switch fixup range differs')
        if f.target[0] == 2 and not 0 < f.target[1] < len(names):
            raise ValueError('Selected switch external index differs')
        observed.append([f.segment, f.offset, f.width, f.location, f.relative,
                         list(f.frame), list(f.target), f.displacement,
                         names[f.target[1]] if f.target[0] == 2 else None,
                         int.from_bytes(raw[f.offset:f.offset+f.width], 'little')])
    if observed != cfg.FIXUPS:
        raise ValueError('Selected switch complete fixup records differ')
    if tuple(int.from_bytes(raw[i:i+4], 'little')
             for i in range(0, cfg.PREFIX, 4)) != cfg.TABLE_TARGETS:
        raise ValueError('Selected switch excluded table differs')
    code_names = set(cfg.EXTERNAL_CODE)
    if code_names.intersection(cfg.DATA) or set(cfg.FUNCTIONS).intersection(code_names | set(cfg.DATA)):
        raise ValueError('Selected switch binding namespaces overlap')
    internal = {f.offset: int.from_bytes(raw[f.offset:f.offset+4], 'little')
                for f in fixups if f.target == (0, 1)}
    slots = set(range(0, cfg.PREFIX, 4))
    dispatch = internal.keys() - slots
    if (not slots <= internal.keys() or len(dispatch) != 1
            or internal[next(iter(dispatch))] != 0
            or any(not cfg.PREFIX <= internal[site] < cfg.GROUP_SIZE for site in slots)):
        raise ValueError('Selected switch table/dispatch targets differ')
    return bytes(raw), names, fixups

def bind_section(blob, symbol, address, code_bindings, cfg):
    selected = [(a,b,target) for name,a,b,target in cfg.SECTIONS if name == symbol]
    if len(selected) != 1:
        raise ValueError('Unknown selected switch section')
    begin,end,target = selected[0]
    if not 0 <= begin < end <= cfg.GROUP_SIZE:
        raise ValueError('Selected switch section extent differs')
    if address != target:
        raise ValueError('Selected switch section placement differs')
    if not isinstance(code_bindings,dict) or code_bindings:
        raise ValueError('Selected switch requires empty CODE output')
    raw,names,fixups = verify_context(blob,cfg)
    result = bytearray(raw)
    phase_base = target-begin
    code_base = phase_base if cfg.FIXED_CODE_BASE is None else cfg.FIXED_CODE_BASE
    data,pointers,calls,occupied = {},{},{},set()
    for f in fixups:
        site = f.offset
        if (f.width != 4 or f.location != 9 or f.frame[0] != 1
                or f.frame[1] not in cfg.FLAT_GROUPS or f.displacement
                or occupied.intersection(range(site,site+4))):
            raise ValueError('Unsupported selected switch fixup')
        occupied.update(range(site,site+4))
        addend = int.from_bytes(raw[site:site+4],'little')
        if f.target == (0,1) and not f.relative:
            value = code_base+addend-0x10000
            pointers[site] = value
        elif f.target[0] == 2:
            name = names[f.target[1]]
            if f.relative:
                if raw[site-1] != 0xe8 or addend or name not in cfg.FUNCTIONS:
                    raise ValueError('Unsupported selected switch call')
                calls[site] = cfg.FUNCTIONS[name]
                value = calls[site]-(phase_base+site+4)
            elif name in cfg.EXTERNAL_CODE:
                value = cfg.EXTERNAL_CODE[name]+addend
                pointers[site] = value
            elif name in cfg.DATA:
                value = cfg.DATA[name]+addend
                data[site] = value
            else:
                raise ValueError('Unbound selected switch DATA')
        else:
            raise ValueError('Unsupported selected switch target')
        result[site:site+4] = (value & 0xffffffff).to_bytes(4,'little')
    if (len(data),len(pointers),len(calls)) != cfg.BINDING_COUNTS:
        raise ValueError('Selected switch binding inventory differs')
    for site in data.keys() | pointers.keys() | calls.keys():
        if any(site < boundary < site+4 for boundary in (begin,end)):
            raise ValueError('Selected switch fixup crosses section boundary')
    code_bindings.update({site-begin:value for site,value in pointers.items() if begin<=site<end})
    refs = {site-begin:value for site,value in (data | pointers).items() if begin<=site<end}
    return bytes(result[begin:end]),refs

def verified_context_tables(blob,rows,cfg):
    by_symbol = {r['symbol']:r for r in rows}
    if len(rows)!=len(cfg.SECTIONS) or set(by_symbol)!={r[0] for r in cfg.SECTIONS}:
        raise ValueError('Selected switch attribution inventory differs')
    for symbol,begin,end,address in cfg.SECTIONS:
        code,refs = bind_section(blob,symbol,address,{},cfg)
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Selected switch attribution section differs')
    return ((1,0,cfg.PREFIX),)

