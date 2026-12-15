"""Guard the initialized actor block and the shared record operands."""
from unittest import TestCase
from unittest.mock import patch

from test_verify_interaction_configuration import consumer
import verify_actor_initial_state as state


class ActorRecords(TestCase):
    def test_real_consumers_require_symbol_and_field(self):
        for unit, operands in state.CONSUMERS.items():
            with self.subTest(unit=unit):
                state.check_consumer(unit, consumer(operands))
                first, value = operands[0]
                for invalid in ([(first, value + 1), *operands[1:]], operands[:-1], operands[::-1]):
                    with self.assertRaisesRegex(ValueError, 'bindings'):
                        state.check_consumer(unit, consumer(invalid))

    def test_old_field_alias_does_not_count_as_record_base(self):
        with patch.dict(state.DATA_OFFSETS, {'_old_y': state.DS + 68}):
            with self.assertRaisesRegex(ValueError, 'alias'):
                state.check_consumer('agoal0', consumer([('_patrol_points', 0), ('_old_y', 0)]))

    @patch('verify_actor_initial_state.verify_scalars')
    @patch('verify_actor_initial_state.read_le_fixups')
    def test_all_fields_and_template_interior_references(self, read, scalars):
        base = 0x80000 + state.DS
        # Reference multiplicities from the original state, including two
        # save transfers of the complete waypoint and template arrays.
        counts = (14, 6, 7, 8, 5, 6, 4, 5, 6, 1, 1, 1, 1, 12, 5, 9,
                  11, 1, 1, 1, 1, 9, 0, 1, 0, 0, 0, 0, 0, 15, 5, 28)
        addresses = [base + i * 2 for i, n in enumerate(counts) for _ in range(n)]
        addresses.extend([base + 64] * 5 + [base + 68] * 3)
        addresses.extend(base + 2112 + off for off in (0, 0, 0, 2, 3, 4, 5, 6, 6, 7, 8, 11, 13, 15, 17, 19, 21, 25))
        self.assertEqual(len(addresses), 190)
        read.return_value = {'pointers': dict(enumerate(addresses))}
        self.assertIs(state.verify(b'', b''), scalars.return_value)
        read.return_value['pointers'][189] += 1
        with self.assertRaisesRegex(ValueError, 'references'):
            state.verify(b'', b'')
        with patch.dict(state.DATA_OFFSETS, {'_actor_templates': state.DS + 2111}):
            with self.assertRaisesRegex(ValueError, 'offset'):
                state.verify(b'', b'')
        for routine in state.SAVE_FIELD_LAYOUT['routines']:
            points = next(row for run in routine['runs'] for row in run['records'] if row['name'] == 'patrol_points')
            with patch.dict(points, size=2047), self.assertRaisesRegex(ValueError, 'transfers'):
                state.verify(b'', b'')
