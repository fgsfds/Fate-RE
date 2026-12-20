"""Complete pose, use and activation body with two private coordinate locals and one shared exit."""
from functools import lru_cache
import json
from pathlib import Path
import player_motion_context as guard
MODEL=json.loads((Path(__file__).parent/'data/player-activation-context.json').read_text())
PUBLICS=tuple(row[2] for row in MODEL['publics'])
OWNER_BOUNDS=(0x2bbee, 0x2c27a)
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS,
                                phase_frame=(bytes.fromhex('83 ec 08'),bytes.fromhex('83 c4 08 c3')))
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
