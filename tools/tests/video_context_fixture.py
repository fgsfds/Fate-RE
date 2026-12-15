"""Regression fixture for partial context verification before full menu recovery."""
from functools import lru_cache
from pathlib import Path
import json
MODEL=json.loads((Path(__file__).parent/'fixtures/apply-video.json').read_text(encoding='utf-8'))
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
