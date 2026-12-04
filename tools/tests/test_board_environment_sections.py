"""Exercise complete-context, relocation and branch guards for board triggers."""
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from struct import pack,unpack
from test_guarded_switch_sections import fixture as object_fixture
import bind_board_environment_sections as env


def fixture(**kwargs):
    fields=[[site,name,relative,0] for site,name,relative,_ in env.MODEL['fixups']]
    cfg=SimpleNamespace(GROUP_SIZE=env.SIZE,EXTERNALS=env.MODEL['externals'],PUBLIC=env.PUBLIC,PREFIX=0,
        FIXUPS=[[1,site,4,9,relative,[1,2],[2,env.MODEL['externals'].index(name)],0,name,0]
                for site,name,relative,_ in fields])
    mutate=kwargs.pop('mutate',None)
    def fill(raw):
        # NOPs and synthetic field words provide a decodable test context.
        occupied={p for site,_,relative,_ in fields for p in range(site-int(relative),site+4)}
        for off in range(len(raw)):
            if off not in occupied:raw[off]=0x90
        for site,target in env.MODEL['branches']:
            displacement=target-site-2
            if -128<=displacement<=127:raw[site:site+2]=bytes((0xeb,displacement&255))
            else:raw[site:site+5]=b'\xe9'+pack('<i',target-site-5)
        if mutate:mutate(raw)
    blob,digest=object_fixture(cfg,mutate=fill,**kwargs)
    return blob,dict(sha256=digest,fixups=fields)


class BoardEnvironmentSections(unittest.TestCase):
    def setUp(self):env.verify_context.cache_clear()
    def tearDown(self):env.verify_context.cache_clear()

    def bind(self,blob,index=0):
        symbol,_,_,address=env.SECTIONS[index]
        return env.bind_section(blob,symbol,address,{})

    def test_all_sections_bind_data_and_forward_backward_calls(self):
        blob,model=fixture();total=fields=calls=0
        with patch.dict(env.MODEL,model):
            for i,(_,begin,end,address) in enumerate(env.SECTIONS):
                body,refs=self.bind(blob,i);total+=len(body);fields+=len(refs)
                for site,name,relative,_ in model['fixups']:
                    if relative and begin<=site<end:
                        displacement=unpack('<i',body[site-begin:site-begin+4])[0]
                        self.assertEqual(address+site-begin+4+displacement,env.FUNCTIONS[name]);calls+=1
        self.assertEqual((total,fields,calls),(220,17,4))

    def test_excluded_body_frame_and_epilogue_are_frozen(self):
        _,expected=fixture()
        for offset in (8,0x6a,env.SIZE-1):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(offset,raw[offset]^1))
            with self.subTest(offset=offset),patch.dict(env.MODEL,expected),self.assertRaisesRegex(ValueError,'complete CODE'):
                self.bind(blob)
        blob,model=fixture(extra_public=True)
        with patch.dict(env.MODEL,model),self.assertRaisesRegex(ValueError,'layout'):
            self.bind(blob)

    def test_all_fixup_targets_frames_and_presence_are_frozen(self):
        selected=lambda site:any(a<=site<b for _,a,b,_ in env.SECTIONS)
        site=next(row[0] for row in env.MODEL['fixups'] if not selected(row[0]))
        for kwargs in (dict(wrong_target=site),dict(wrong_frame=site),dict(missing=site)):
            blob,model=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.dict(env.MODEL,model),self.assertRaises(ValueError):
                self.bind(blob)

    def test_rehashed_addend_and_branch_target_still_rejected(self):
        site=env.MODEL['fixups'][0][0]
        for mutate in (lambda raw:raw.__setitem__(site,1),lambda raw:raw.__setitem__(16,raw[16]+1)):
            blob,model=fixture(mutate=mutate)
            with patch.dict(env.MODEL,model),self.assertRaises(ValueError):self.bind(blob)

    def test_boundary_placement_code_metadata_and_relative_overflow(self):
        blob,model=fixture();symbol,begin,end,address=env.SECTIONS[0]
        with patch.dict(env.MODEL,model):
            for addr,codes in ((address+1,{}),(address,{0:1})):
                with self.subTest(addr=addr,codes=codes),self.assertRaises(ValueError):env.bind_section(blob,symbol,addr,codes)
            name=next(name for site,name,relative,_ in model['fixups'] if relative and begin<=site<end)
            with patch.dict(env.FUNCTIONS,{name:0xffffffff}),self.assertRaisesRegex(ValueError,'overflow'):
                self.bind(blob)
            with patch.object(env,'SECTIONS',((symbol,begin+3,end,address+3),)),self.assertRaises(ValueError):
                env.bind_section(blob,symbol,address+3,{})

    def test_shared_route_rejects_data_code_and_target_overrides(self):
        from verify_c_leaf import bind_leaf_details
        blob,model=fixture();symbol,_,_,address=env.SECTIONS[0]
        name,value=next(iter(env.DATA.items()))
        with patch.dict(env.MODEL,model):
            for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value}))):
                with self.subTest(values=values),self.assertRaises(ValueError):
                    bind_leaf_details(blob,symbol,values,address=address,**extra)

    def test_attribution_requires_complete_ownership_and_matching_fields(self):
        blob,model=fixture();rows=[]
        with patch.dict(env.MODEL,model):
            for symbol,begin,end,address in env.SECTIONS:
                code,refs=env.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=end-begin,raw_offset=hex(address+0x25600),sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(env.verified_context_tables(blob,rows),())
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],le_pointers=0)]):
                with self.subTest(bad=bad[-1]),self.assertRaises(ValueError):env.verified_context_tables(blob,bad)
