"""Frozen video-menu context and original-address, branch-intact operations."""
from functools import lru_cache
from pathlib import Path
import json
MODEL=json.loads((Path(__file__).parent/'data/apply-video.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
SIZE=MODEL['size']
OWNER_BOUNDS=(0x37136,0x374b8)
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
import player_motion_context as guard
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
    return tuple((1,offset,size) for offset,size,_ in MODEL['tables'])


def bind_private(blob):
    """Bind the complete private body and its excluded tables for Unicorn only."""
    raw,fields=verify_context(blob)
    prefix=MODEL['table_prefix'];base=OWNER_BOUNDS[0]-prefix
    result=bytearray(raw)
    for site,name,relative,addend in fields:
        if name is None:value=base+addend
        elif relative:value=FUNCTIONS[name]+addend-(base+site+4)
        else:
            signed=addend if addend<0x80000000 else addend-0x100000000
            value=DATA[name]+0x80000+signed
        result[site:site+4]=(value&0xffffffff).to_bytes(4,'little')
    return bytes(result[prefix:]),bytes(result[:prefix])
