"""Keep the two private stack operations and signed history reference exact."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

import bind_player_turn as turn
import bind_player_entry_sections as entry
import bind_player_geometry_sections as geometry
import bind_player_geometry_fields as fields
from test_player_geometry_sections import fixture


def sample(mutate=None, **kwargs):
    def frame(raw):
        raw[:3] = bytes.fromhex('53 51 52')
        raw[-6:] = bytes.fromhex('5a 59 5b c2 0c 00')
        if mutate:
            mutate(raw)
    return fixture(turn, mutate=frame, **kwargs)


class TurnSections(TestCase):
    def setUp(self):
        turn.verify_context.cache_clear()
        self.addCleanup(turn.verify_context.cache_clear)

    def test_only_one_owner_for_keyboard_turns(self):
        name, a, b, pc = turn.SECTIONS[0]
        self.assertEqual((a, b, pc), (3, 203, 0x2b700))
        parts = []
        for unit in (entry, geometry, fields):
            parts.extend(unit.CONTROL_SECTIONS)
            for _, x, y, address in unit.SECTIONS:
                self.assertTrue(address + y - x <= pc or address >= pc + 200)
        self.assertEqual(len(parts), 27)
        prior = [byte for _, x, y, address in parts for byte in range(address, address + y - x)]
        self.assertEqual(len(set(prior)), 184)
        self.assertTrue(set(prior) <= set(range(pc, pc + 200)))
        blob, model = sample()
        with patch.dict(turn.MODEL, model):
            data, refs = turn.bind_section(blob, name, pc, {})
            self.assertEqual((len(data), len(refs), refs[max(refs)]), (200, 11, 0x85258))
            row = dict(symbol=name, raw_offset='0x50d00', bytes=200,
                       sha256=sha256(data).hexdigest(), le_pointers=11)
            self.assertEqual(turn.verified_context_tables(blob, [row]), ())
            with self.assertRaises(ValueError):
                turn.verified_context_tables(blob, [row, row])
            with self.assertRaises(ValueError):
                turn.bind_section(blob, name, pc + 1, {})

    def test_private_saves_return_cleanup_and_continuation(self):
        for pos in (0, 1, 2, -6, -5, -4, -3, -2, -1):
            blob, model = sample(lambda raw: raw.__setitem__(pos, 0x90))
            with self.subTest(position=pos), patch.dict(turn.MODEL, model), self.assertRaises(ValueError):
                turn.verify_context(blob)
        blob, model = sample()
        with patch.dict(turn.MODEL, dict(model, continuations={'203': 0x2b7c7})), self.assertRaises(ValueError):
            turn.verify_context(blob)

    def test_idle_signed_addend_is_required(self):
        site = turn.MODEL['fixups'][-1][0]
        for kwargs in (dict(missing=site), dict(wrong_target=site), dict(wrong_frame=site),
                       dict(mutate=lambda raw: raw.__setitem__(site, 0xfc))):
            blob, model = sample(**kwargs)
            with self.subTest(options=kwargs), patch.dict(turn.MODEL, model), self.assertRaises(ValueError):
                turn.verify_context(blob)
