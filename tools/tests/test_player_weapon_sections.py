"""Weapon suffix, inventory calls and complete branch/fixup contracts."""
from hashlib import sha256
from struct import unpack
import unittest
from unittest.mock import patch
from test_player_use_sections import fixture
import bind_player_weapon_sections as weapon

class PlayerWeaponSections(unittest.TestCase):
    def setUp(self):weapon.verify_context.cache_clear()
    def tearDown(self):self.setUp()

    def test_complete_body_binds_forty_data_sites_and_two_calls(self):
        blob,model=fixture(weapon);total=data=calls=0;rows=[]
        with patch.dict(weapon.MODEL,model):
            weapon.verify_context(blob)
            for symbol,a,b,address in weapon.SECTIONS:
                body,refs=weapon.bind_section(blob,symbol,address,{})
                total+=len(body);data+=len(refs)
                for site,name,relative,_ in weapon.MODEL['fixups']:
                    if relative and a<=site<b:
                        at=site-a;self.assertNotIn(at,refs)
                        self.assertEqual(address+at+4+unpack('<i',body[at:at+4])[0],weapon.FUNCTIONS[name]);calls+=1
                rows.append(dict(symbol=symbol,bytes=b-a,raw_offset=hex(address+0x25600),sha256=sha256(body).hexdigest(),le_pointers=len(refs)))
            self.assertEqual(weapon.verified_context_tables(blob,rows),())
            with self.assertRaises(ValueError):weapon.verified_context_tables(blob,rows[:-1])
        self.assertEqual((total,data,calls),(441,40,2))

    def test_complete_private_prologue_frame_and_return_are_frozen(self):
        _,model=fixture(weapon)
        for at in (0,3,0x161,0x174,0x1ad,weapon.SIZE-1):
            blob,_=fixture(weapon,mutate=lambda raw:raw.__setitem__(at,raw[at]^1))
            with patch.dict(weapon.MODEL,model),self.assertRaises(ValueError):weapon.verify_context(blob)

    def test_selected_calls_keep_e8_zero_addend_target_and_frame(self):
        for site,_,relative,_ in weapon.MODEL['fixups']:
            if not relative or not any(a<=site<b for _,a,b,_ in weapon.SECTIONS):continue
            for kwargs in (dict(missing=site),dict(wrong_frame=site),dict(wrong_target=site),
                           dict(mutate=lambda raw:raw.__setitem__(site-1,0xe9)),dict(mutate=lambda raw:raw.__setitem__(site,1))):
                blob,model=fixture(weapon,**kwargs)
                with patch.dict(weapon.MODEL,model),self.assertRaises(ValueError):weapon.verify_context(blob)

    def test_all_twenty_three_selected_branches_stay_mapped_with_no_extra_anchors(self):
        blob,model=fixture(weapon)
        self.assertEqual(len(weapon.MODEL['branches']),23);self.assertEqual(weapon.MODEL['continuations'],{})
        with patch.dict(weapon.MODEL,dict(model,branches=weapon.MODEL['branches'][:-1])),self.assertRaises(ValueError):weapon.verify_context(blob)
        source,target,address=weapon.MODEL['branches'][0]
        with patch.dict(weapon.MODEL,dict(model,continuations={str(target):address})),self.assertRaises(ValueError):weapon.verify_context(blob)

    def test_key_tests_and_primary_clear_keep_target_and_frame(self):
        sites = [site for site, name, _, _ in weapon.MODEL['fixups'] if name == '_weapon_key_state']
        self.assertEqual(len(sites), 5)
        for site in sites:
            for kwargs in (dict(missing=site), dict(wrong_frame=site), dict(wrong_target=site)):
                blob, model = fixture(weapon, **kwargs)
                with patch.dict(weapon.MODEL, model), self.assertRaises(ValueError):
                    weapon.verify_context(blob)

    def test_inventory_callback_is_eax_only_and_both_calls_are_pinned(self):
        self.assertEqual(weapon.FUNCTIONS,{'refresh_inventory_':0x2944b})
        self.assertEqual(sum(bool(r[2]) for r in weapon.MODEL['fixups']),2)

    def test_phase_cannot_expand_into_activation_or_owner_return(self):
        blob,model=fixture(weapon)
        for bounds in ([0x2c061,0x2c433],[0x2c27a,0x2c43d]):
            with patch.dict(weapon.MODEL,dict(model,owner_bounds=bounds)),self.assertRaises(ValueError):weapon.verify_context(blob)

    def test_placed_weapon_body_cannot_overlap_another_section(self):
        blob, model = fixture(weapon)
        body, = weapon.SECTIONS
        sections = (body, ('overlap', 0, 2, body[3]))
        with patch.dict(weapon.MODEL, model), patch.object(weapon, 'SECTIONS', sections):
            with self.assertRaises(ValueError):
                weapon.verify_context(blob)

    def test_only_the_private_return_is_excluded(self):
        self.assertEqual(weapon.SIZE, 442)
        self.assertEqual(weapon.SECTIONS, (('player_weapon_input', 0, 441, 0x2c27a),))
        blob, model = fixture(weapon)
        sections = (('player_weapon_input', 0, 442, 0x2c27a),)
        with patch.dict(weapon.MODEL, model), patch.object(weapon, 'SECTIONS', sections):
            with self.assertRaises(ValueError):
                weapon.verify_context(blob)
