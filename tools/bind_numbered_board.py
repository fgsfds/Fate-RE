"""Complete numbered-board private ABI and selected original operations."""
from functools import lru_cache
from pathlib import Path
import json
MODEL=json.loads((Path(__file__).parent/'data/numbered-board.json').read_text(encoding='utf-8'))
PUBLICS=tuple(row[2] for row in MODEL['publics'])
SIZE=MODEL['size']
OWNER_BOUNDS=(0x276e5,0x27a8c)
DATA,FUNCTIONS=MODEL['data'],MODEL['functions']
SECTIONS=tuple(tuple(row) for row in MODEL['sections'])
import player_motion_context as guard
@lru_cache(maxsize=8)
def verify_context(blob):
    if not any(a<=881<b and address+881-a==0x27a5a for _,a,b,address in SECTIONS):
        raise ValueError('Numbered scan initial CMP entry differs')
    return guard.verify_context(bytes(blob),MODEL,SECTIONS,owner_bounds=OWNER_BOUNDS,
                                return_cleanups=((0,SIZE,4),))

def bind_section(blob, symbol, address=None, code_bindings=None):
    return guard.bind_section(blob, symbol, address, code_bindings,
                              model=MODEL, sections=SECTIONS, verify=verify_context)


def verified_context_tables(blob, rows):
    return guard.verified_context_tables(blob, rows, sections=SECTIONS, bind=bind_section)
