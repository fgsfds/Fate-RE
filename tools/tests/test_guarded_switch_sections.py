"""Adversarial guards for full-frame and video selected compiler contexts."""
import copy
from hashlib import sha256
import unittest
from unittest.mock import patch
from test_match_objects import record
import bind_menu_local52_sections as local
import video_prompt_fixture as video

def fixture(cfg, *, mutate=None, missing=None, wrong_target=None, wrong_frame=None, extra_public=False):
    raw=bytearray(cfg.GROUP_SIZE)
    rows=copy.deepcopy(cfg.FIXUPS)
    for row in rows:
        site=row[1];raw[site:site+4]=row[9].to_bytes(4,'little')
        if row[4]:raw[site-1]=0xe8
        if wrong_target is not None and site==wrong_target:
            old=row[6][1]
            row[6][1]=next(i for i in range(1,len(cfg.EXTERNALS)) if i!=old)
        if site==wrong_frame:row[5][1]=1
    if mutate:mutate(raw)
    blob=record(0x96,b'\x05_TEXT\x04CODE\x06DGROUP\x04FLAT')
    blob+=record(0x99,b'\x69'+len(raw).to_bytes(4,'little')+b'\x01\x02\x00')
    blob+=record(0x9a,b'\x03')+record(0x9a,b'\x04')
    blob+=record(0x8c,b''.join(bytes((len(n),))+n.encode()+b'\x00' for n in cfg.EXTERNALS[1:]))
    public=cfg.PUBLIC.encode()
    blob+=record(0x91,b'\x00\x01'+bytes((len(public),))+public+cfg.PREFIX.to_bytes(4,'little')+b'\x00')
    if extra_public:blob+=record(0x91,b'\x00\x01\x05extra'+(cfg.PREFIX+1).to_bytes(4,'little')+b'\x00')
    start=0
    while start<len(raw):
        end=min(start+900,len(raw))
        while any(r[1]<end<r[1]+4 for r in rows):end-=1
        blob+=record(0xa1,b'\x01'+start.to_bytes(4,'little')+raw[start:end])
        encoded=bytearray()
        for row in rows:
            _,site,width,location,relative,frame,target,displacement,name,addend=row
            if not start<=site<end or site==missing:continue
            assert width==4 and location==9 and not displacement and frame[0]==1
            off=site-start
            encoded+=bytes(((0xa4 if relative else 0xe4)|(off>>8),off&255,
                            0x16 if target[0]==2 else 0x14,frame[1],target[1]))
        blob+=record(0x9d,encoded);start=end
    return blob,sha256(raw).hexdigest()

class GuardedSwitchSections(unittest.TestCase):
    def bind(self,cfg,blob,index=0):
        symbol,_,_,address=cfg.SECTIONS[index]
        code={};body,refs=cfg.bind_section(blob,symbol,address,code)
        return body,refs,code

    def test_positive_sections_bind_calls_and_separate_code_from_data(self):
        for cfg,total,code_count in ((local,240,0),(video,388,4)):
            blob,digest=fixture(cfg)
            with self.subTest(cfg=cfg.PUBLIC),patch.object(cfg,'CONTEXT_SHA256',digest):
                count=0;found_code=0
                for i,(symbol,begin,end,address) in enumerate(cfg.SECTIONS):
                    body,refs,codes=self.bind(cfg,blob,i)
                    count+=len(body);found_code+=len(codes)
                    self.assertEqual(len(body),end-begin)
                    for row in cfg.FIXUPS:
                        site=row[1]
                        if not begin<=site<end:continue
                        if row[4]:
                            off=site-begin
                            self.assertEqual(body[off-1],0xe8)
                            self.assertEqual(address+off+4+int.from_bytes(body[off:off+4],'little',signed=True),cfg.FUNCTIONS[row[8]])
                        elif row[8] in cfg.EXTERNAL_CODE:
                            self.assertEqual(codes[site-begin],cfg.EXTERNAL_CODE[row[8]]+row[9])
                self.assertEqual((count,found_code),(total,code_count))

    def test_excluded_code_and_table_cannot_change_without_digest(self):
        for cfg in (local,video):
            _,digest=fixture(cfg)
            for site in (0,cfg.PREFIX+5):
                blob,_=fixture(cfg,mutate=lambda raw:raw.__setitem__(site,raw[site]^1))
                with self.subTest(cfg=cfg.PUBLIC,site=site),patch.object(cfg,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'complete CODE'):
                    self.bind(cfg,blob)

    def test_inline_addend_is_checked_even_with_rehashed_code(self):
        for cfg in (local,video):
            blob,digest=fixture(cfg,mutate=lambda raw:raw.__setitem__(0,raw[0]^1))
            with self.subTest(cfg=cfg.PUBLIC),patch.object(cfg,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'complete fixup'):
                self.bind(cfg,blob)

    def test_unselected_external_target_frame_and_missing_fixup(self):
        for cfg in (local,video):
            site=next(r[1] for r in cfg.FIXUPS
                      if r[6][0]==2 and not any(a<=r[1]<b for _,a,b,_ in cfg.SECTIONS))
            for changes in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=0)):
                blob,digest=fixture(cfg,**changes)
                with self.subTest(cfg=cfg.PUBLIC,changes=changes),patch.object(cfg,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'complete fixup'):
                    self.bind(cfg,blob)

    def test_extra_public_rejected(self):
        for cfg in (local,video):
            blob,digest=fixture(cfg,extra_public=True)
            with self.subTest(cfg=cfg.PUBLIC),patch.object(cfg,'CONTEXT_SHA256',digest),self.assertRaisesRegex(ValueError,'layout'):
                self.bind(cfg,blob)

    def test_wrong_placement_and_stale_code_output_rejected(self):
        for cfg in (local,video):
            blob,digest=fixture(cfg);symbol,a,b,address=cfg.SECTIONS[0]
            with patch.object(cfg,'CONTEXT_SHA256',digest):
                with self.subTest(cfg=cfg.PUBLIC),self.assertRaisesRegex(ValueError,'placement'):
                    cfg.bind_section(blob,symbol,address+1,{})
                with self.assertRaisesRegex(ValueError,'empty CODE'):
                    cfg.bind_section(blob,symbol,address,{0:1})

    def test_section_cannot_split_pointer_or_leave_context(self):
        for cfg in (local,video):
            blob,digest=fixture(cfg);site=next(r[1] for r in cfg.FIXUPS if r[1]>=cfg.PREFIX)
            with patch.object(cfg,'CONTEXT_SHA256',digest):
                for a,b,reason in ((site+1,site+5,'boundary'),(-1,2,'extent')):
                    with patch.object(cfg,'SECTIONS',(('bad_',a,b,0x40000),)),self.subTest(cfg=cfg.PUBLIC,a=a),self.assertRaisesRegex(ValueError,reason):
                        cfg.bind_section(blob,'bad_',0x40000,{})

    def test_shared_route_rejects_wrong_binding_namespaces(self):
        import verify_c_leaf as leaf
        for cfg in (local,video):
            blob,digest=fixture(cfg);symbol,a,b,address=cfg.SECTIONS[0]
            tests=[({next(iter(cfg.DATA)):1},{},{'placeholder':1}),
                   ({},{next(iter(cfg.FUNCTIONS)):1},{})]
            if cfg.EXTERNAL_CODE:
                name,target=next(iter(cfg.EXTERNAL_CODE.items()))
                tests.extend([({name:target},{},{}),({},{name:target},{}),({},{},{name:target+1})])
            mapping={symbol:(cfg.PUBLIC,a-cfg.PREFIX,b-cfg.PREFIX,cfg.GROUP_SIZE-cfg.PREFIX)}
            with (patch.object(cfg,'CONTEXT_SHA256',digest),
                  patch.dict(leaf.LEAF_CODE_SLICES,mapping),
                  patch('restoration_registry.section_binders',return_value={cfg.PUBLIC:cfg.__name__})):
                for values,functions,code in tests:
                    with self.subTest(cfg=cfg.PUBLIC,values=values,functions=functions,code=code),self.assertRaisesRegex(ValueError,'fixed bindings'):
                        leaf.bind_leaf_details(blob,symbol,values,address=address,functions=functions,absolute_code=code,code_bindings={})

if __name__=='__main__':unittest.main()

