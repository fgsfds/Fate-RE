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

DESTINATION_OWNER_BOUNDS=(0x26a2a,0x276e5)
DESTINATION_SECTIONS=(
    ('initialize_destination_sector_and_actor_indices_',0x100,0x175,0x26ba4),
    ('initialize_destination_map_spawn_prefix_',0x17b,0x1af,0x26c1f),
)
DESTINATION_MODEL=MODEL|{
    'owner_bounds':list(DESTINATION_OWNER_BOUNDS),
    'owner_boundaries':[int(value,16) for value in (
        '26a2a','26ba4','26ba9','26baf','26bb4','26bb9','26bc0','26bc2',
        '26bc5','26bc7','26bce','26bd3','26bd8','26bda','26bdf','26be1',
        '26be2','26bea','26bf0','26bf2','26bf7','26bf9','26bfb','26bfc',
        '26c04','26c0a','26c0c','26c11','26c19','26c1f','26c26','26c2b',
        '26c2d','26c32','26c35','26c3a','26c3e','26c43','26c4a','26c4e',
        '26c51','26c53','276e5')],
    'sections':[list(row) for row in DESTINATION_SECTIONS],
    'continuations':{},
    'branches':[[0x13b,0x146,0x26bea],[0x14c,0x13d,0x26be1],
                [0x155,0x160,0x26c04],[0x166,0x157,0x26bfb]],
}
@lru_cache(maxsize=8)
def verify_destination_context(blob):
    return guard.verify_context(bytes(blob),DESTINATION_MODEL,DESTINATION_SECTIONS,
        owner_bounds=DESTINATION_OWNER_BOUNDS,return_cleanups=((0,SIZE,4),))

def bind_section(blob,symbol,address=None,code_bindings=None):
    if symbol in {row[0] for row in DESTINATION_SECTIONS}:
        return guard.bind_section(blob,symbol,address,code_bindings,
            model=DESTINATION_MODEL,sections=DESTINATION_SECTIONS,verify=verify_destination_context)
    return guard.bind_section(blob,symbol,address,code_bindings,model=MODEL,sections=SECTIONS,verify=verify_context)
def verified_context_tables(blob,rows):
    by_symbol={row['symbol']:row for row in rows}
    primary={row[0] for row in SECTIONS}
    destination={row[0] for row in DESTINATION_SECTIONS}
    if set(by_symbol)==primary:
        return guard.verified_context_tables(blob,rows,sections=SECTIONS,bind=bind_section)
    if set(by_symbol)!=(primary|destination):
        raise ValueError('Numbered board attribution ownership differs')
    guard.verified_context_tables(blob,[by_symbol[name] for name in sorted(primary)],
                                  sections=SECTIONS,bind=bind_section)
    return guard.verified_context_tables(blob,[by_symbol[name] for name in sorted(destination)],
                                         sections=DESTINATION_SECTIONS,bind=bind_section)
