"""Guard the complete private sequence-start context and its exact placements."""
from functools import lru_cache
from pathlib import Path
import json
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/sequence-start.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
SIZE=MODEL['size']
OWNER_BOUNDS=(0x11fdd,0x123d6)
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    if not any(a<=0x1b6<b and address+0x1b6-a==0x121a9 for _,a,b,address in SECTIONS):
        raise ValueError('Sequence common floor entry differs')
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
