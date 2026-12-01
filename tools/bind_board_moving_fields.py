"""Checked C compiler context for moving-sector frame fields."""
from functools import lru_cache
import json
from pathlib import Path
import board_pulse_context as guard
MODEL=json.loads((Path(__file__).parent/'data/board-moving-fields.json').read_text())
PUBLIC=MODEL.get('public')
PUBLICS=tuple(row[2] for row in MODEL.get('publics',[(1,0,PUBLIC)]))
SIZE=MODEL['size']
DATA,FUNCTIONS=MODEL['data'],{}
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
@lru_cache(maxsize=8)
def verify_context(blob):
    return guard.verify_context(bytes(blob),MODEL,SECTIONS)
def bind_section(blob,symbol,address=None,code_bindings=None):
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
