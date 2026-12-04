"""Guard the ordinary sine helper in the shared moving-sprite owner."""
from functools import lru_cache
from pathlib import Path
import json
import player_motion_context as guard
from bind_moving_sprite_physics import MODEL as OWNER_MODEL
MODEL=dict(OWNER_MODEL,**json.loads((Path(__file__).parent/'data/moving-sprite-kick.json').read_text(encoding='utf-8')))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
SIZE=MODEL['size']
OWNER_BOUNDS=(0x13860,0x13d9f)
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
