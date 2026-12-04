"""Complete native mode context, discarded RET and exact DATA forms."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from test_guarded_switch_sections import fixture as object_fixture
from verify_c_leaf import (DATA_OFFSETS,LEAF_CODE_SLICES,LEAF_CONTEXT_RECORDS,
                           bind_leaf_details,_tile_mode_contexts)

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
    def test_whole_context_and_selected_body_keep_six_data_fields(self):
        blob=fixture()
        whole,fields=bind_leaf_details(blob,'tile_modes_context_',DATA_OFFSETS,address=0x5d32e)
        placed,selected=bind_leaf_details(blob,'tile_view_native_modes',DATA_OFFSETS,address=0x5d32e)
        self.assertEqual(whole,placed+b'\xc3')
        self.assertEqual(fields,selected);self.assertEqual(len(fields),6)
        self.assertEqual(LEAF_CODE_SLICES['tile_view_native_modes'],('tile_modes_context_',0,42,43))

    def test_all_fields_keep_presence_frame_and_target(self):
        for site in (r[1] for r in LEAF_CONTEXT_RECORDS['tile_modes_context_']['fixups']):
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site)):
                with self.subTest(site=site,kwargs=kwargs),self.assertRaises(ValueError):
                    bind_leaf_details(fixture(**kwargs),'tile_view_native_modes',DATA_OFFSETS,address=0x5d32e)

    def test_complete_raw_context_including_private_ret_is_frozen(self):
        for at in (0,14,42):
            with self.subTest(at=at),self.assertRaises(ValueError):
                bind_leaf_details(fixture(mutate=lambda raw:raw.__setitem__(at,raw[at]^1)),
                                  'tile_view_native_modes',DATA_OFFSETS,address=0x5d32e)

    def test_extra_public_cannot_shorten_context(self):
        with self.assertRaises(ValueError):
            bind_leaf_details(fixture(extra_public=True),'tile_view_native_modes',DATA_OFFSETS,address=0x5d32e)

    def test_retained_owner_has_complete_context_and_excludes_mode_bytes(self):
        self.assertEqual(_tile_mode_contexts['setviewtotile_']['size'],335)
        self.assertEqual(LEAF_CODE_SLICES['tile_view_retained_prefix'],('setviewtotile_',0,58,335))
        self.assertEqual(LEAF_CODE_SLICES['tile_view_retained_suffix'],('setviewtotile_',58,335,335))
