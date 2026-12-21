"""Independent full-prefix mouse/horizon oracle and exact placement checks."""
from pathlib import Path
from struct import pack_into,unpack_from
from importlib import import_module
import argparse
import check_player_entry as base
from check_start_hook import DS,image
from le_fixups import pointer_range,read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from bind_player_mouse_sections import DATA,FUNCTIONS
ENTRY,END,EXIT=0x2b3ed,0x2b86d,0x2c433
ADDR={**base.ADDR,**{k:DS+v for k,v in dict(mouse=0x7def2,status=0x6319c,horizon=0x62f8c,counter=0x77118,flag=0x6793d).items()}}
def state(case,memory):
    initial,arrays,frame,expected,expected_frame,calls=base.state(case,memory)
    player=case.get('player',0)
    extra=dict(mouse=bytearray(base.pack('<h',case.get('mouse',0))),
        status=bytearray(base.pack('<16i',*range(16))),
        horizon=bytearray(base.pack('<16i',*range(16))),
        counter=bytearray(base.pack('<I',0xa5aa3c91)),flag=bytearray(b'\x73'))
    pack_into('<i',extra['status'],4*player,case.get('status',0))
    pack_into('<i',extra['horizon'],4*player,case.get('horizon',100))
    arrays.update(extra);expected.update({k:bytearray(v) for k,v in extra.items()})
    mouse=case.get('mouse',0);old=unpack_from('<H',expected['angles'],2*player)[0]
    pack_into('<H',expected['angles'],2*player,(old+mouse-(mouse>>2))&2047)
    if case.get('status',0)<0:
        expected['counter'][:]=bytes(4);expected['flag'][:]=b'\x01'
    else:
        h=case.get('horizon',100);buttons=case.get('buttons',0)
        if buttons&8 and h>0:h-=4
        if buttons&4 and h<200:h+=4
        pack_into('<i',expected['horizon'],4*player,h)
    return initial,arrays,frame,expected,expected_frame,calls
def phase_cases():
    out=[]
    for mouse in (-32768,-32767,-5,-4,-3,-1,0,1,3,4,5,32767):
        for angle in (-32768,-1,0,2047,32767):
            out.append(dict(mouse=mouse,angle=angle,player=len(out)%16,buttons=0,horizon=100))
    for buttons in (0,4,8,12,0xffff):
        for horizon in (-2147483648,-4,-1,0,1,3,4,196,199,200,201,2147483647):
            out.append(dict(mouse=-3,angle=2047,buttons=buttons,horizon=horizon,player=len(out)%16))
    for status in (-2147483648,-1,0,2147483647):
        out.append(dict(status=status,mouse=32767,angle=-32768,buttons=12,horizon=100,player=15))
    return out
def cases():
    out=[dict(c,mouse=(-32768 if n%2 else 32767),buttons=(c.get('buttons',0)|12),horizon=(199 if n%2 else 1)) for n,c in enumerate(base.CASES)]
    out.extend(dict(dict(name='mouse and horizon phase '+str(n),forward=0,strafe=0,turn=0,index=0),**c) for n,c in enumerate(phase_cases()))
    return out
def replay(memory,code,case,private=False):
    negative=case.get('status',0)<0
    return base.replay(memory,code,case,private,state_factory=state,end=EXIT if negative else END,
        expected_esi=0 if negative else case.get('player',0),addresses=ADDR)

def main(exe,build):
    reference=exe.read_bytes();assert base.checksum(reference)==TARGET_SHA256
    owner=reference[0x509ed:0x509ed+4176]
    assert base.checksum(owner)=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    memory=image(reference);pointers=read_le_fixups(reference)['pointers']
    mixed=bytearray(owner);refs=pointer_range(pointers,ENTRY,len(owner));claimed=set()
    total=data=0
    for module,unit in (('bind_player_horizontal_sections','phoriz'),('bind_player_motion_fields','pmfields'),
            ('bind_player_geometry_sections','pgeom'),('bind_player_geometry_fields','pgfields'),
            ('bind_player_turn','pturn'),
            ('bind_player_prefix_tail_fields','pptail'),('bind_player_prefix_fields','pprefix'),('bind_player_horizontal_lane_fields','phlane'),
            ('bind_player_entry_sections','pentry'),('bind_player_strafe_sections','pstrafe'),
            ('bind_player_mouse_sections','pmouse')):
        binder=import_module(module);blob=(build/(unit+'.obj')).read_bytes();binder.verify_context(blob)
        for symbol,a,b,address in binder.SECTIONS:
            body,fields=binder.bind_section(blob,symbol,address,{})
            at=address-ENTRY
            assert not claimed.intersection(range(at,at+len(body)))
            claimed.update(range(at,at+len(body)))
            assert body==owner[at:at+len(body)]
            verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
            mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
            refs={p:v for p,v in refs.items() if not at<=p<at+len(body)}
            refs.update({at+p:v+DS for p,v in fields.items()})
    assert (total,data)==(1086,79) and mixed==owner
    assert refs==pointer_range(pointers,ENTRY,len(owner)) and len(refs)==305
    size=END-ENTRY
    original=base.load(owner[:size],pointer_range(pointers,ENTRY,size))
    placed=base.load(mixed[:size],{p:v for p,v in refs.items() if p<size})
    private,fields=bind_leaf_details((build/'pmouse.obj').read_bytes(),'update_player_mouse_',DATA,address=base.PRIVATE,functions=FUNCTIONS)
    private=base.load(private,{at:v+DS for at,v in fields.items()});assert len(private)==1271
    for case in cases():
        pin=replay(memory,original,case);after=replay(memory,placed,case)
        proposal=replay(memory,private,case,True)
        assert pin==after
        assert pin['calls']==proposal['calls'] and pin['tables']==proposal['tables']
    variants=[]
    # The independent oracle must detect rounding, mask, sequential-step and exit mutations.
    bad=bytearray(original);at=0x2b7d3-ENTRY;assert bad[at]==2
    bad[at]=1;variants.append((bad,dict(name='bad signed quarter',forward=0,strafe=0,mouse=-5)))
    bad=bytearray(original);at=0x2b7f8-ENTRY;assert bad[at]==7
    bad[at]=3;variants.append((bad,dict(name='bad angle mask',forward=0,strafe=0,mouse=0,angle=2047)))
    bad=bytearray(original);at=0x2b83c-ENTRY;assert bad[at]==0xfc
    bad[at]=0xfb;variants.append((bad,dict(name='bad down step',forward=0,strafe=0,buttons=12,horizon=1)))
    bad=bytearray(original);at=0x2b80f-ENTRY;assert bad[at]==1
    bad[at]=2;variants.append((bad,dict(name='bad exit flag',forward=0,strafe=0,status=-1)))
    for bad,case in variants:
        try:replay(memory,bytes(bad),case)
        except AssertionError:pass
        else:raise AssertionError('Mouse oracle accepted mutation')
    print('PASS:142 mouse C bytes,11 DATA;1086 combined player C bytes;146 original/placed/private prefix triples;4 mutations;private locals projected;callbacks ABI-stubbed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
