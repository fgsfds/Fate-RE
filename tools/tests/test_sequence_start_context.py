"""Sound/enqueue boundaries, complete OMF inventory and relative calls."""
from pathlib import Path
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_sequence_start as seq

def fixture(**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures/sequence-start.hex').read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(seq,mutate=fill,**kwargs)
    model['sha256']=seq.MODEL['sha256']
    return blob,model

class SequenceStartContext(unittest.TestCase):
    def setUp(self):seq.verify_context.cache_clear()
    tearDown=setUp

    def test_complete_context_binds_all_sound_and_queue_fields(self):
        blob,model=fixture()
        symbol,a,b,address=next(row for row in seq.SECTIONS
                                if row[0]=='sequence_start_sound_and_enqueue')
        sound_a,sound_b=a,b
        sound_address=address
        with patch.dict(seq.MODEL,model):
            raw,fixups=seq.verify_context(blob)
            self.assertEqual((len(raw),len(fixups)),(971,63))
            body,fields=seq.bind_section(blob,symbol,address,{})
            self.assertEqual((len(body),len(fields)),(141,11))
            sound_body=body
            symbol,a,b,address=next(row for row in seq.SECTIONS
                                    if row[0]=='sequence_start_entry_lotag')
            body,fields=seq.bind_section(blob,symbol,address,{})
            self.assertEqual((len(body),len(fields)),(29,1))
            self.assertEqual(body.hex(),'53515256575583ec2050986bc02c0fbf80c64020002500ff0000c1f808')
            self.assertEqual(fields,{17:0x2040c6})
            symbol,a,b,address=next(row for row in seq.SECTIONS
                                    if row[0]=='sequence_start_epilogue')
            body,fields=seq.bind_section(blob,symbol,address,{})
            self.assertEqual(body.hex(),'83c4245d5f5e5a595b')
            self.assertEqual(fields,{})
            expected={
                'sequence_start_spawn_index':'0fbfc26bc02c',
                'sequence_start_default_speed_a':'6800040000',
                'sequence_start_default_speed_b':'6800040000',
            }
            for name,code in expected.items():
                symbol,a,b,address=next(row for row in seq.SECTIONS if row[0]==name)
                body,fields=seq.bind_section(blob,symbol,address,{})
                self.assertEqual(body.hex(),code)
                self.assertEqual(fields,{})
            calls=0
            for site,name,relative,_ in seq.MODEL['fixups']:
                if relative and sound_a<=site<sound_b:
                    at=site-sound_a;calls+=1
                    self.assertEqual(sound_address+at+4+unpack('<i',sound_body[at:at+4])[0],seq.FUNCTIONS[name])
            self.assertEqual(calls,4)
            rows=[]
            for symbol,a,b,address in seq.SECTIONS:
                body,fields=seq.bind_section(blob,symbol,address,{})
                rows.append(dict(symbol=symbol,bytes=len(body),raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(fields)))
            self.assertEqual(seq.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):seq.verified_context_tables(blob,[])

    def test_every_selected_call_keeps_target_frame_presence_opcode_and_zero_addend(self):
        for site,_,relative,_ in seq.MODEL['fixups']:
            if not relative or not 87<=site<228:continue
            for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),
                           dict(mutate=lambda raw:raw.__setitem__(site,1))):
                seq.verify_context.cache_clear();blob,model=fixture(**kwargs)
                with patch.dict(seq.MODEL,model),self.assertRaises(ValueError):seq.verify_context(blob)

    def test_excluded_context_fields_are_still_guarded(self):
        site=next(r[0] for r in seq.MODEL['fixups'] if r[0]<87)
        for kwargs in (dict(missing=site),dict(wrong_target=site),dict(wrong_frame=site),
                       dict(mutate=lambda raw:raw.__setitem__(site,39))):
            seq.verify_context.cache_clear();blob,model=fixture(**kwargs)
            with patch.dict(seq.MODEL,model),self.assertRaises(ValueError):seq.verify_context(blob)

    def test_private_entry_sequence_home_and_return_are_frozen(self):
        _,model=fixture()
        for at in (0,82,seq.SIZE-1):
            blob,_=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(seq.MODEL,model),self.assertRaises(ValueError):seq.verify_context(blob)

    def test_internal_sound_and_overflow_branches_cannot_be_redirected(self):
        blob,model=fixture();self.assertEqual(len(seq.MODEL['branches']),2)
        import copy
        branches=copy.deepcopy(seq.MODEL['branches']);branches[0][2]+=1
        with patch.dict(seq.MODEL,dict(model,branches=branches)),self.assertRaises(ValueError):seq.verify_context(blob)

    def test_extra_public_and_foreign_owner_rejected(self):
        blob,model=fixture(extra_public=True)
        with patch.dict(seq.MODEL,model),self.assertRaises(ValueError):seq.verify_context(blob)
        blob,model=fixture()
        with patch.dict(seq.MODEL,dict(model,owner_bounds=[0x11fdd,0x12400])),self.assertRaises(ValueError):seq.verify_context(blob)


    def test_spawn_and_shade_operations_have_exact_lengths_and_data_fields(self):
        blob,model=fixture()
        expected={'sequence_spawn_source_index':(7,0),
                  'sequence_spawn_position':(44,4),'sequence_special_shade':(14,1)}
        with patch.dict(seq.MODEL,model):
            for symbol,a,b,address in seq.SECTIONS:
                if symbol not in expected:continue
                body,fields=seq.bind_section(blob,symbol,address,{})
                self.assertEqual((len(body),len(fields)),expected[symbol])
            raw,_=seq.verify_context(blob)
            self.assertEqual(raw[551:558],bytes.fromhex('0fbf14246bd22c'))
            self.assertEqual(raw[562:568],bytes.fromhex('8b8200000000'))

    def test_every_selected_spawn_frame_and_shade_byte_is_frozen(self):
        for a,b in ((551,558),(562,606),(317,331)):
            for at in range(a,b):
                seq.verify_context.cache_clear()
                blob,model=fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(seq.MODEL,model),self.assertRaises(ValueError):
                    seq.verify_context(blob)
