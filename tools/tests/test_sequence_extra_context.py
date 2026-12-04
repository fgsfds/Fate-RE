"""Complete compiler contexts, excluded returns and shared interior entries."""
from pathlib import Path
import unittest
from unittest.mock import patch
from test_player_motion_sections import fixture as common_fixture
import bind_sequence_argument as argument
import bind_sequence_positive as positive
import bind_sequence_start as start

def fixture(module,name,**kwargs):
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=bytes.fromhex((Path(__file__).parent/'fixtures'/(name+'.hex')).read_text())
        if mutation:mutation(raw)
    blob,model=common_fixture(module,mutate=fill,**kwargs)
    model['sha256']=module.MODEL['sha256']
    return blob,model

class SequenceExtraContext(unittest.TestCase):
    def tearDown(self):
        for module in (argument,positive,start):module.verify_context.cache_clear()

    def test_both_complete_contexts_and_all_selected_fields(self):
        for module,name,size,expected in (
            (argument,'sequence-argument',1158,[(33,2),(15,0),(8,0)]),
            (positive,'sequence-positive-tile',24,[(18,1)])):
            blob,model=fixture(module,name)
            with patch.dict(module.MODEL,model):
                raw,_=module.verify_context(blob)
                self.assertEqual(len(raw),size)
                for (symbol,a,b,address),counts in zip(module.SECTIONS,expected):
                    body,fields=module.bind_section(blob,symbol,address,{})
                    self.assertEqual((len(body),len(fields)),counts)

    def test_all_omf_fields_reject_missing_wrong_target_and_frame(self):
        for module,name in ((argument,'sequence-argument'),(positive,'sequence-positive-tile')):
            for site,*_ in module.MODEL['fixups']:
                variants=[dict(missing=site),dict(wrong_frame=site)]
                if len(module.MODEL['externals'])>2:variants.append(dict(wrong_target=site))
                for kwargs in variants:
                    module.verify_context.cache_clear()
                    blob,model=fixture(module,name,**kwargs)
                    with patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                        module.verify_context(blob)

    def test_excluded_context_and_private_returns_remain_frozen(self):
        for module,name,sites in ((argument,'sequence-argument',(0,5,1157)),
                                  (positive,'sequence-positive-tile',(18,20,23))):
            for at in sites:
                module.verify_context.cache_clear()
                blob,model=fixture(module,name,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                    module.verify_context(blob)

    def test_argument_relative_append_call_cannot_change_opcode_or_addend(self):
        site=next(site for site,_,relative,_ in argument.MODEL['fixups'] if relative and 1120<=site<1135)
        for at in (site-1,site):
            argument.verify_context.cache_clear()
            blob,model=fixture(argument,'sequence-argument',mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(argument.MODEL,model),self.assertRaises(ValueError):
                argument.verify_context(blob)

    def test_retained_interior_targets_are_literal_contracts(self):
        for module,name,offset,message in (
                (argument,'sequence-argument',0x46a,'Sequence shared iterator entry differs'),
                (start,'sequence-start',0x1b6,'Sequence common floor entry differs')):
            blob,model=fixture(module,name)
            sections=tuple((symbol,a,b,address+1 if a<=offset<b else address)
                           for symbol,a,b,address in module.SECTIONS)
            with patch.dict(module.MODEL,model),patch.object(module,'SECTIONS',sections),self.assertRaisesRegex(
                    ValueError,'^'+message+'$'):
                module.verify_context(blob)
