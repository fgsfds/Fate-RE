"""Full tile owner and independent mode oracle with real CALL/RET."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from test_guarded_switch_sections import fixture as object_fixture
from verify_c_leaf import (DATA_OFFSETS,LEAF_CODE_SLICES,LEAF_CONTEXT_RECORDS,
                           bind_leaf_details, LEAVES, LEAF_CONTEXT_SHA256,
                           LEAF_CONTEXT_RECORD_SHA256)

RAW=bytes.fromhex((Path(__file__).parent/'fixtures/tile-view-modes.hex').read_text())
NAMES=[None,'_restored_stereo_mode','_saved_stereo_mode','_chainstat','_saved_chainstat']

def fixture(**kwargs):
    records=LEAF_CONTEXT_RECORDS['tile_modes_context_']['fixups']
    cfg=SimpleNamespace(GROUP_SIZE=43,EXTERNALS=NAMES,PUBLIC='tile_modes_context_',PREFIX=0,
                        FIXUPS=[row+[0] for row in records])
    mutation=kwargs.pop('mutate',None)
    def fill(raw):
        raw[:]=RAW
        if mutation:mutation(raw)
    return object_fixture(cfg,mutate=fill,**kwargs)[0]

class TileViewModes(unittest.TestCase):
    def test_private_oracle_keeps_its_return_and_all_six_data_fields(self):
        whole,fields=bind_leaf_details(fixture(),'tile_modes_context_',DATA_OFFSETS,address=0x5d32e)
        self.assertEqual(len(whole),43)
        self.assertEqual(whole[-1:],b'\xc3')
        self.assertEqual(len(fields),6)
        self.assertNotIn('tile_modes_context_',LEAVES)

    def test_all_fields_keep_presence_frame_and_target(self):
        for site in (r[1] for r in LEAF_CONTEXT_RECORDS['tile_modes_context_']['fixups']):
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                with self.subTest(site=site,kwargs=kwargs),self.assertRaises(ValueError):
                    bind_leaf_details(fixture(**kwargs),'tile_modes_context_',DATA_OFFSETS,address=0x5d32e)

    def test_complete_raw_context_including_private_ret_is_frozen(self):
        for at in (0,14,42):
            with self.subTest(at=at),self.assertRaises(ValueError):
                bind_leaf_details(fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1)),
                                  'tile_modes_context_',DATA_OFFSETS,address=0x5d32e)

    def test_extra_public_cannot_shorten_context(self):
        with self.assertRaises(ValueError):
            bind_leaf_details(fixture(extra_public=True),'tile_modes_context_',DATA_OFFSETS,address=0x5d32e)

    def test_one_frozen_public_owns_the_complete_tile_save(self):
        self.assertEqual(LEAVES['setviewtotile_'], (0x828f4, 377))
        self.assertIn('setviewtotile_', LEAF_CONTEXT_SHA256)
        self.assertIn('setviewtotile_', LEAF_CONTEXT_RECORD_SHA256)
        for old in ('tile_view_retained_prefix', 'tile_view_native_modes', 'tile_view_retained_suffix'):
            self.assertNotIn(old, LEAVES)
            self.assertNotIn(old, LEAF_CODE_SLICES)
