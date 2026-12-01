"""Guard PCM owner contexts and place C byte-field operations without private RETs."""
from functools import lru_cache
from hashlib import sha256
from struct import pack_into
from verify_c_leaf import parsed_leaf_object

from pcm_byte_layout import (MODEL, DATA, FUNCTIONS, OWNERS, HELPERS, PUBLICS,
                             BYTE_SECTIONS, OWNER_SECTIONS, SECTIONS)


@lru_cache(maxsize=8)
def verify_context(blob):
    segments,publics,names,groups,fixups=parsed_leaf_object(bytes(blob))
    if (len(segments)<2 or segments[1]['cls']!='CODE'
            or any(s and s['data'] for s in segments[2:])
            or sorted(groups)!=MODEL['flat_groups']):
        raise ValueError('PCM context segment layout differs')
    raw=bytes(segments[1]['data'])
    helpers={name for _,_,name in publics}==set(HELPERS)
    if helpers:
        expected=[(1,start,name) for name,(start,_,_) in HELPERS.items()]
        if (list(publics)!=expected or tuple(names)!=(None,) or fixups
                or len(raw)!=MODEL['helper_size']
                or sha256(raw).hexdigest()!=MODEL['helper_sha256']):
            raise ValueError('PCM helper context or fixups differ')
        for name,(start,size,digest) in HELPERS.items():
            if sha256(raw[start:start+size]).hexdigest()!=digest:
                raise ValueError('PCM helper complete private body differs')
        return raw,(),True
    expected=[(1,start,name) for name,(start,_,_) in OWNERS.items()]
    if (list(publics)!=expected or list(names)!=MODEL['externals']
            or len(raw)!=MODEL['owner_size']
            or sha256(raw).hexdigest()!=MODEL['owner_sha256']):
        raise ValueError('PCM complete owner CODE context differs')
    observed=[];occupied=set()
    for f in fixups:
        if (f.segment!=1 or f.width!=4 or f.location!=9 or f.relative
                or f.frame!=(1,2) or f.target[0]!=2
                or not 0<f.target[1]<len(names) or f.displacement
                or not 0<=f.offset<=len(raw)-4
                or occupied.intersection(range(f.offset,f.offset+4))):
            raise ValueError('Unsupported PCM DATA fixup form')
        occupied.update(range(f.offset,f.offset+4))
        name=names[f.target[1]]
        if name not in DATA:raise ValueError('PCM fixup is not DATA')
        observed.append([f.offset,name,int.from_bytes(raw[f.offset:f.offset+4],'little')])
    if observed!=MODEL['fixups']:
        raise ValueError('PCM complete fixup inventory or addends differ')
    return raw,tuple((site,name,addend) for site,name,addend in observed),False


def bind_section(blob,symbol,address=None,code_bindings=None):
    if code_bindings is not None and (not isinstance(code_bindings,dict) or code_bindings):
        raise ValueError('PCM requires empty CODE metadata')
    if symbol not in SECTIONS:raise ValueError('Unknown PCM section')
    public,begin,end,target=SECTIONS[symbol]
    if address!=target:raise ValueError('PCM section placement differs')
    raw,fields,helpers=verify_context(bytes(blob))
    if helpers:
        if symbol not in BYTE_SECTIONS or public not in HELPERS:
            raise ValueError('PCM helper cannot supply owner code')
        start,size,_=HELPERS[public]
        if not 0<=begin<end<size:raise ValueError('PCM private return cannot be placed')
    else:
        if symbol not in OWNER_SECTIONS or public not in OWNERS:
            raise ValueError('PCM owner cannot supply helper code')
        start,size,_=OWNERS[public]
        if not 0<=begin<end<=size:raise ValueError('PCM owner section extent differs')
    lo,hi=start+begin,start+end
    result=bytearray(raw[lo:hi]);refs={}
    for site,name,addend in fields:
        if any(site<boundary<site+4 for boundary in (lo,hi)):
            raise ValueError('PCM fixup crosses section boundary')
        if not lo<=site<hi:continue
        value=DATA[name]+addend
        if not 0<=value<=0xffffffff:raise ValueError('PCM DATA target overflow')
        refs[site-lo]=value;pack_into('<I',result,site-lo,value)
    return bytes(result),refs


def verified_context_tables(blob,rows):
    _,_,helpers=verify_context(bytes(blob))
    expected=BYTE_SECTIONS if helpers else OWNER_SECTIONS
    by_symbol={r['symbol']:r for r in rows}
    if len(rows)!=len(expected) or set(by_symbol)!=set(expected):
        raise ValueError('PCM attribution ownership differs')
    for symbol,(_,begin,end,address) in expected.items():
        body,refs=bind_section(blob,symbol,address,{})
        row=by_symbol[symbol]
        if (int(row['raw_offset'],16)!=address+0x25600 or row['bytes']!=end-begin
                or row['sha256']!=sha256(body).hexdigest() or row['le_pointers']!=len(refs)):
            raise ValueError('PCM attribution section differs')
    return ()
