"""Checked compiler context for water-current live fields and outgoing clip argument homes."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-vertical-water-fields.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2b86d,0x2b9b2)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
