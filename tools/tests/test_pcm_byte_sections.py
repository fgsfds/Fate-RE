"""Reject malformed PCM contexts, private returns and ambiguous ownership."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
from test_match_objects import record
import bind_pcm_byte_sections as pcm
import pcm_byte_layout as layout


def fixture(*,helpers=False,mutate=None,missing=None,wrong=None,extra_public=False,extra_bss=False):
    if helpers:
        raw=bytearray.fromhex('8a26c38a7e01c38a6601c38a3ec3')
        publics=[(name,start) for name,(start,_,_) in pcm.HELPERS.items()];fields=[];names=[None]
    else:
        raw=bytearray(b'\x90'*pcm.MODEL['owner_size'])
        publics=[(name,start) for name,(start,_,_) in pcm.OWNERS.items()]
        fields=pcm.MODEL['fixups'];names=pcm.MODEL['externals']
        for site,_,addend in fields:raw[site:site+4]=addend.to_bytes(4,'little')
    if mutate:mutate(raw)
    blob=record(0x96,b'\x05_TEXT\x04CODE\x06DGROUP\x04FLAT')
    blob+=record(0x99,b'\x69'+len(raw).to_bytes(4,'little')+b'\x01\x02\x00')
    blob+=record(0x9a,b'\x03')+record(0x9a,b'\x04')
    blob+=record(0x8c,b''.join(bytes((len(n),))+n.encode()+b'\x00' for n in names[1:]))
    for name,start in publics:
        n=name.encode();blob+=record(0x91,b'\x00\x01'+bytes((len(n),))+n+start.to_bytes(4,'little')+b'\x00')
    if extra_public:blob+=record(0x91,b'\x00\x01\x05extra'+b'\x00'*5)
    start=0
    while start<len(raw):
        end=min(start+900,len(raw))
        while any(site<end<site+4 for site,_,_ in fields):end-=1
        blob+=record(0xa1,b'\x01'+start.to_bytes(4,'little')+raw[start:end]);encoded=bytearray()
        for site,name,_ in fields:
            if not start<=site<end or site==missing:continue
            target=names.index(name);frame=2;relative=False
            if wrong and site==fields[0][0]:
                if wrong=='target':target=target%6+1
                elif wrong=='frame':frame=1
                elif wrong=='relative':relative=True
            off=site-start
            encoded+=bytes(((0xa4 if relative else 0xe4)|(off>>8),off&255,0x16,frame,target))
        blob+=record(0x9d,encoded);start=end
    if extra_bss:blob+=record(0x99,b'\x69\x01\x00\x00\x00\x01\x02\x00')
    return blob,sha256(raw).hexdigest()


class PcmByteContexts(unittest.TestCase):
    def setUp(self):pcm.verify_context.cache_clear()
    def tearDown(self):pcm.verify_context.cache_clear()

    def test_all_sections_partition_owner_bytes_and_fixups(self):
        total=fields=0
        for helpers,sections in ((False,pcm.OWNER_SECTIONS),(True,pcm.BYTE_SECTIONS)):
            blob,digest=fixture(helpers=helpers)
            with patch.dict(pcm.MODEL,{'owner_sha256':digest} if not helpers else {}):
                for symbol,(_,begin,end,address) in sections.items():
                    body,refs=pcm.bind_section(blob,symbol,address,{})
                    self.assertEqual(len(body),end-begin)
                    total+=len(body);fields+=len(refs)
                    for site,target in refs.items():
                        self.assertEqual(int.from_bytes(body[site:site+4],'little'),target)
        self.assertEqual((total,fields),(6976,480))

    def test_excluded_bytes_return_publics_and_bss_are_guarded(self):
        for helpers in (False,True):
            _,digest=fixture(helpers=helpers)
            for kwargs in (dict(mutate=lambda b:b.__setitem__(-1,b[-1]^1)),dict(extra_public=True),dict(extra_bss=True)):
                blob,_=fixture(helpers=helpers,**kwargs)
                with self.subTest(helpers=helpers,kwargs=kwargs),patch.dict(pcm.MODEL,{'owner_sha256':digest}),self.assertRaises(ValueError):
                    pcm.verify_context(blob)

    def test_fixup_names_frames_classes_presence_and_addends_are_guarded(self):
        site=pcm.MODEL['fixups'][0][0]
        for kwargs in (dict(wrong='target'),dict(wrong='frame'),dict(wrong='relative'),dict(missing=site),dict(mutate=lambda b:b.__setitem__(site,b[site]^1))):
            blob,digest=fixture(**kwargs)
            with self.subTest(kwargs=kwargs),patch.dict(pcm.MODEL,{'owner_sha256':digest}),self.assertRaises(ValueError):
                pcm.verify_context(blob)

    def test_private_return_wrong_object_placement_and_stale_code_rejected(self):
        blob,_=fixture(helpers=True);symbol=next(iter(pcm.BYTE_SECTIONS))
        public,begin,end,address=pcm.BYTE_SECTIONS[symbol]
        for args in ((blob,symbol,address+1,{}),(blob,symbol,address,{0:1}),(blob,next(iter(pcm.OWNER_SECTIONS)),next(iter(pcm.OWNER_SECTIONS.values()))[3],{})):
            with self.subTest(args=args[1:]),self.assertRaises(ValueError):pcm.bind_section(*args)
        with patch.dict(pcm.SECTIONS,{symbol:(public,begin,end+1,address)}),self.assertRaisesRegex(ValueError,'private return'):
            pcm.bind_section(blob,symbol,address,{})

    def test_owner_fixup_cannot_cross_a_selected_boundary(self):
        blob,digest=fixture();site=pcm.MODEL['fixups'][0][0]
        symbol=next(k for k,(p,a,b,_) in pcm.OWNER_SECTIONS.items()
                    if pcm.OWNERS[p][0]+a<=site<pcm.OWNERS[p][0]+b)
        public,begin,end,address=pcm.OWNER_SECTIONS[symbol]
        split=site-pcm.OWNERS[public][0]+1
        with patch.dict(pcm.MODEL,{'owner_sha256':digest}),patch.dict(pcm.SECTIONS,{symbol:(public,split,end,address)}),self.assertRaisesRegex(ValueError,'crosses'):
            pcm.bind_section(blob,symbol,address,{})

    def test_shared_route_rejects_data_code_and_target_overrides(self):
        from verify_c_leaf import bind_leaf_details
        blob,_=fixture(helpers=True);symbol=next(iter(pcm.BYTE_SECTIONS));address=pcm.BYTE_SECTIONS[symbol][3]
        name,value=next(iter(pcm.DATA.items()))
        for values,extra in (({name:value+1},{}),({},dict(absolute_code={name:value}))):
            with self.subTest(values=values,extra=extra),self.assertRaises(ValueError):
                bind_leaf_details(blob,symbol,values,address=address,**extra)

    def test_attribution_requires_complete_exact_ownership(self):
        blob,_=fixture(helpers=True);rows=[]
        for symbol,(_,begin,end,address) in pcm.BYTE_SECTIONS.items():
            code,refs=pcm.bind_section(blob,symbol,address,{})
            rows.append(dict(symbol=symbol,raw_offset=hex(address+0x25600),bytes=end-begin,sha256=sha256(code).hexdigest(),le_pointers=len(refs)))
        self.assertEqual(pcm.verified_context_tables(blob,rows),())
        for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[dict(rows[0],le_pointers=1)]):
            with self.subTest(bad=bad[-1]),self.assertRaises(ValueError):pcm.verified_context_tables(blob,bad)

    def test_layout_rejects_ambiguous_or_stray_placements(self):
        cases=[]
        for mutation in ('owner_overlap','owner_address','owner_duplicate','helper_duplicate','selection_duplicate','stray','crossing','private_ret','symbol_collision'):
            m=copy.deepcopy(pcm.MODEL)
            if mutation=='owner_overlap':m['owner_publics'][1][1]-=1
            elif mutation=='owner_address':m['owner_publics'][1][3]+=1
            elif mutation=='owner_duplicate':m['owner_publics'][1][0]=m['owner_publics'][0][0]
            elif mutation=='helper_duplicate':m['helpers'][1][0]=m['helpers'][0][0]
            elif mutation=='selection_duplicate':m['selections'][1][0]=m['selections'][0][0]
            elif mutation=='stray':m['selections'][0][4]=0
            elif mutation=='crossing':m['selections'][0][4]=m['owner_publics'][0][3]+m['owner_publics'][0][2]-1
            elif mutation=='private_ret':m['selections'][0][3]+=1
            elif mutation=='symbol_collision':m['selections'][0][0]=next(k for k in pcm.OWNER_SECTIONS if k in pcm.OWNERS)
            cases.append((mutation,m))
        for label,model in cases:
            with self.subTest(label=label),patch.object(Path,'read_text',return_value=json.dumps(model)),self.assertRaises(ValueError):
                runpy.run_path(layout.__file__)
