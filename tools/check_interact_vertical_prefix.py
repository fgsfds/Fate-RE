"""Check the exact C prefix and typed LE bindings for sprite vertical distance."""
import sys
from pathlib import Path
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details,DATA_OFFSETS,verify_leaf_relocations

def check(exe,obj):
    values=dict(DATA_OFFSETS)
    values.update({'_sprite_tile_base':0x2040ae,'_sprite_z_base':0x2040a8,'_player_z_base':0x5ad1c,'_sprite_hitag_base':0x2040c8,'_interaction_state_729dc':0x729dc})
    code,refs=bind_leaf_details(obj,'interact_vertical_prefix_context_',values,address=0x2952a)
    target=exe[0x4eb2a:0x4eb2a+43]
    if code[:43]!=target:raise ValueError('Sprite vertical C prefix differs')
    bindings={site:value for site,value in refs.items() if site<43}
    if len(bindings)!=4:raise ValueError('Unexpected vertical prefix LE bindings')
    verify_leaf_relocations(code[:43],bindings,read_le_fixups(exe)['pointers'],0x2952a)
    print('PASS:43 exact native C bytes,4 typed LE targets; private context guarded by verify_c_leaf')

if __name__=='__main__':
    check(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes())
