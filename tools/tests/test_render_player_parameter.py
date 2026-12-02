"""Guard parameter constructors, epilogues and intentional source reuse."""
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_render_player_parameter as parameter
import bind_render_world_z_field as world_z

class RenderParameterContexts(unittest.TestCase):
    def tearDown(self):
        parameter.verify_context.cache_clear()
        world_z.verify_context.cache_clear()

    def test_parameter_constructor_and_cleanup_are_not_placed(self):
        blob,model=fixture(parameter)
        with patch.dict(parameter.MODEL,model):
            parts=[parameter.bind_section(blob,n,at,{}) for n,a,b,at in parameter.SECTIONS]
        self.assertEqual(sum(len(body) for body,_ in parts),24)
        self.assertEqual({(a,b) for n,a,b,at in parameter.SECTIONS},{(1,5),(10,14),(19,23)})
        self.assertEqual(len(parameter.MODEL['source_reuse']),4)

    def test_every_constructor_read_cleanup_and_return_byte_is_frozen(self):
        for module in (parameter,world_z):
            _,model=fixture(module)
            for at in range(module.SIZE):
                module.verify_context.cache_clear()
                blob,_=fixture(module,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
                with patch.dict(module.MODEL,model),self.assertRaises(ValueError):
                    module.verify_context(blob)

    def test_parameter_reuse_must_list_all_pairs(self):
        blob,model=fixture(parameter)
        model['source_reuse']=parameter.MODEL['source_reuse'][:-1]
        with patch.dict(parameter.MODEL,model),self.assertRaises(ValueError):
            parameter.verify_context(blob)

    def test_world_z_cannot_include_private_return(self):
        blob,model=fixture(world_z);name,a,b,at=world_z.SECTIONS[0]
        with patch.dict(world_z.MODEL,model),patch.object(world_z,'SECTIONS',((name,a,b+1,at),)),self.assertRaises(ValueError):
            world_z.verify_context(blob)
