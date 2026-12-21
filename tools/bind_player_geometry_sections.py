"""Checked compiler context for player geometry and turning."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-geometry-context.json').read_text())
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2b659,0x2b7c8)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
# The earlier compiler output still supplies independent comparison cases.
# Only SECTIONS may contribute bytes to the active build.
CONTROL_SECTIONS=tuple(tuple(row) for row in MODEL['control_sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS+CONTROL_SECTIONS,owner_bounds=OWNER_BOUNDS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS+CONTROL_SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
