"""Pinned C setup context; private Q30 code and all unselected fixups stay guarded."""
from hashlib import sha256
from omf_fixups import Reader
from verify_c_leaf import parsed_leaf_object

PUBLIC = 'pushmove_setup_'
PREFIX = 168
GROUP_SIZE = 1129
CONTEXT_SHA256 = 'a82c0b4fab1fc3027f79320f751bcb5b93c1b8cfb9af9f0a72d61809d407e2d2'
EXTERNALS = (None, '_clipsectorlist', '_clipsectnum', '_sector', '_wall', 'clipinsidebox_', 'divscale30_', 'mulscale30_', 'getflorzofslope_', 'getceilzofslope_', 'getangle_', '_sintable', 'updatesector_')
FLAT_GROUPS = [2]
LOCAL_PUBLICS = [[2, 1, 0, 0, 'divscale30_'], [2, 1, 28, 0, 'mulscale30_']]
SECTIONS = (('pushmove_setup_0_', 168, 186, 343773), ('pushmove_setup_22_', 202, 220, 343807), ('pushmove_setup_44_', 236, 257, 343841), ('pushmove_setup_5e_', 262, 289, 343867), ('pushmove_setup_99_', 321, 339, 343926), ('pushmove_setup_b0_', 344, 360, 343949))
DATA = {'_clipsectorlist': 1662800, '_clipsectnum': 2658606, '_sector': 2605984, '_wall': 2298016, '_sintable': 2293920}
FUNCTIONS = {'clipinsidebox_': 311495, 'getflorzofslope_': 384885, 'getceilzofslope_': 384624, 'getangle_': 313676, 'updatesector_': 344772}
PRIVATE_FUNCTIONS = {'divscale30_': 0, 'mulscale30_': 28}
FIXUPS = [[1, 246, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 253, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum', 0], [1, 266, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 285, 4, 9, False, [1, 2], [2, 3], 0, '_sector', 0], [1, 335, 4, 9, False, [1, 2], [2, 4], 0, '_wall', 0], [1, 361, 4, 9, True, [1, 2], [2, 5], 0, 'clipinsidebox_', 0], [1, 462, 4, 9, False, [1, 2], [2, 3], 0, '_sector', 0], [1, 479, 4, 9, False, [1, 2], [2, 4], 0, '_wall', 0], [1, 562, 4, 9, True, [1, 2], [2, 6], 0, 'divscale30_', 0], [1, 579, 4, 9, True, [1, 2], [2, 7], 0, 'mulscale30_', 0], [1, 599, 4, 9, True, [1, 2], [2, 7], 0, 'mulscale30_', 0], [1, 623, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 628, 4, 9, True, [1, 2], [2, 8], 0, 'getflorzofslope_', 0], [1, 646, 4, 9, True, [1, 2], [2, 8], 0, 'getflorzofslope_', 0], [1, 713, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 718, 4, 9, True, [1, 2], [2, 9], 0, 'getceilzofslope_', 0], [1, 736, 4, 9, True, [1, 2], [2, 9], 0, 'getceilzofslope_', 0], [1, 805, 4, 9, False, [1, 2], [2, 4], 0, '_wall', 0], [1, 825, 4, 9, True, [1, 2], [2, 10], 0, 'getangle_', 0], [1, 861, 4, 9, False, [1, 2], [2, 11], 0, '_sintable', 0], [1, 869, 4, 9, False, [1, 2], [2, 11], 0, '_sintable', 0], [1, 932, 4, 9, True, [1, 2], [2, 5], 0, 'clipinsidebox_', 0], [1, 974, 4, 9, True, [1, 2], [2, 12], 0, 'updatesector_', 0], [1, 983, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum', 0], [1, 997, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 1015, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum', 0], [1, 1026, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum', 0], [1, 1038, 4, 9, False, [1, 2], [2, 1], 0, '_clipsectorlist', 0], [1, 1084, 4, 9, False, [1, 2], [2, 2], 0, '_clipsectnum', 0]]


def local_publics(blob):
    rows=[];offset=0
    while offset<len(blob):
        kind=blob[offset];end=offset+3+int.from_bytes(blob[offset+1:offset+3],'little')
        if kind in (0xb6,0xb7):
            reader=Reader(blob[offset+3:end-1]);group,segment=reader.index(),reader.index()
            while reader.pos<len(reader.data):
                name=reader.name();start=reader.number(4 if kind&1 else 2);typ=reader.index()
                rows.append([group,segment,start,typ,name])
        offset=end
    return rows


def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (publics!=((1,PREFIX,PUBLIC),) or len(segments)<2
            or segments[1]['cls']!='CODE' or len(segments[1]['data'])!=GROUP_SIZE
            or any(s and s['data'] for s in segments[2:])
            or tuple(names)!=EXTERNALS or sorted(groups)!=FLAT_GROUPS
            or local_publics(blob)!=LOCAL_PUBLICS):
        raise ValueError('Pushmove setup context layout differs')
    raw=segments[1]['data']
    if sha256(raw).hexdigest()!=CONTEXT_SHA256:
        raise ValueError('Pushmove setup complete CODE context differs')
    observed=[];occupied=set()
    if set(DATA).intersection(FUNCTIONS) or set(PRIVATE_FUNCTIONS).intersection(set(DATA)|set(FUNCTIONS)):
        raise ValueError('Pushmove setup binding namespaces overlap')
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.target[0]!=2
                or not 0<f.target[1]<len(names) or f.frame[0]!=1
                or f.frame[1] not in FLAT_GROUPS or f.displacement
                or not PREFIX<=f.offset<=GROUP_SIZE-4
                or occupied.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported pushmove setup fixup')
        occupied.update(range(f.offset,f.offset+4))
        name=names[f.target[1]];addend=int.from_bytes(raw[f.offset:f.offset+4],'little')
        if f.relative:
            if raw[f.offset-1]!=0xe8 or addend or name not in FUNCTIONS|PRIVATE_FUNCTIONS:
                raise ValueError('Pushmove setup private call differs')
        elif name not in DATA:
            raise ValueError('Pushmove setup expected DATA fixup')
        observed.append([f.segment,f.offset,f.width,f.location,f.relative,list(f.frame),list(f.target),f.displacement,name,addend])
    if observed!=FIXUPS:
        raise ValueError('Pushmove setup complete fixup records differ')
    return bytes(raw),names,fixups


def bind_section(blob,symbol,address=None,code_bindings=None):
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('Pushmove setup requires empty CODE output')
    selected=[r for r in SECTIONS if r[0]==symbol]
    if len(selected)!=1:raise ValueError('Unknown pushmove setup section')
    _,begin,end,target=selected[0]
    if not PREFIX<=begin<end<=GROUP_SIZE:raise ValueError('Pushmove setup section extent differs')
    if address!=target:raise ValueError('Pushmove setup section placement differs')
    raw,names,fixups=verify_context(blob);result=bytearray(raw[begin:end]);refs={}
    for f in fixups:
        site=f.offset
        if any(site<boundary<site+4 for boundary in (begin,end)):
            raise ValueError('Pushmove setup fixup crosses section boundary')
        if not begin<=site<end:continue
        name=names[f.target[1]]
        if f.relative or name not in DATA:
            raise ValueError('Selected pushmove setup section is not DATA-only')
        value=DATA[name]+int.from_bytes(raw[site:site+4],'little')
        if not 0<=value<=0xffffffff:raise ValueError('Pushmove setup DATA overflow')
        refs[site-begin]=value;result[site-begin:site-begin+4]=value.to_bytes(4,'little')
    return bytes(result),refs


def verified_context_tables(blob,rows):
    by_symbol={row['symbol']:row for row in rows}
    if len(rows)!=len(SECTIONS) or set(by_symbol)!={r[0] for r in SECTIONS}:
        raise ValueError('Pushmove setup attribution inventory differs')
    for symbol,begin,end,address in SECTIONS:
        code,refs=bind_section(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(code).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('Pushmove setup attribution section differs')
    # The prefix contains unlinked C helpers, not a table or placed instructions.
    return ()
