"""Shared PCM placement metadata; no executable bytes are modified here."""
import json
from pathlib import Path

MODEL = json.loads((Path(__file__).parent/'data/pcm-byte-context.json').read_text())
DATA, FUNCTIONS = MODEL['data'], {}
OWNERS = {name: (start,size,address) for name,start,size,address in MODEL['owner_publics']}
HELPERS = {name: (start,size,digest) for name,start,size,digest in MODEL['helpers']}
PUBLICS = tuple(OWNERS) + tuple(HELPERS)
BYTE_SECTIONS = {symbol: (public,start,start+size,address)
                 for symbol,public,start,size,address in MODEL['selections']}
if (len(OWNERS)!=len(MODEL['owner_publics']) or len(HELPERS)!=len(MODEL['helpers'])
        or len(BYTE_SECTIONS)!=len(MODEL['selections']) or set(OWNERS)&set(HELPERS)):
    raise ValueError('Duplicate PCM context or placement names')
_position=0
_base=min(address for _,_,address in OWNERS.values())
for _start,_size,_address in sorted(OWNERS.values()):
    if _start!=_position or _size<=0 or _address!=_base+_start:
        raise ValueError('PCM owners must partition both compiler and image code')
    _position+=_size
if _position!=MODEL['owner_size']:
    raise ValueError('PCM owner extent differs')
for symbol,(public,begin,end,target) in BYTE_SECTIONS.items():
    containing=[(address,size) for _,size,address in OWNERS.values()
                if address<=target<address+size]
    if (len(containing)!=1 or public not in HELPERS or begin!=0
            or end!=HELPERS[public][1]-1
            or target+end-begin>containing[0][0]+containing[0][1]):
        raise ValueError('PCM placement must belong to exactly one complete owner')
OWNER_SECTIONS = {}
for public,(_,size,address) in OWNERS.items():
    cuts=sorted((target-address,target-address+end-start)
                for _,start,end,target in BYTE_SECTIONS.values()
                if address<=target<address+size)
    pos=0
    for begin,end in cuts+[(size,size)]:
        if not 0<=pos<=begin<=end<=size:
            raise ValueError('Overlapping PCM byte selections')
        if pos<begin:
            symbol=public if not cuts else f'pcm_body_{address+pos:x}_'
            OWNER_SECTIONS[symbol]=(public,pos,begin,address+pos)
        pos=end
if set(OWNER_SECTIONS)&set(BYTE_SECTIONS):
    raise ValueError('PCM owner/helper section names overlap')
SECTIONS = OWNER_SECTIONS | BYTE_SECTIONS

