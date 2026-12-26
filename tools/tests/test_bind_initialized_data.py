from struct import pack, pack_into
import unittest
from unittest.mock import patch

from bind_initialized_data import bind_data_fields, bind_initialized_data, local_string, verify_data_span
from omf_fixups import Fixup


class InitializedDataBinding(unittest.TestCase):
    def bind(self, fixes, symbols=None, payload=b'\x04\0\0\0'):
        segments = [None, {'cls': 'DATA', 'data': payload}]
        with patch('bind_initialized_data.read_object', return_value=(segments, [(1, 0, '_table')])), \
             patch('bind_initialized_data.read_externals', return_value=[None, '_table']), \
             patch('bind_initialized_data.read_fixups', return_value=fixes):
            return bind_initialized_data(b'', '_table', len(payload),
                                         {'_table': 0x100} if symbols is None else symbols)

    def test_external_with_addend(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        self.assertEqual(self.bind([fix]), (b'\x04\x01\0\0', {0: 0x104}))

    def test_unknown_target(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        with self.assertRaisesRegex(ValueError, 'Unknown DATA pointer'):
            self.bind([fix], {})

    def test_private_callback_uses_target_frame_only_when_requested(self):
        symbol = '_no_support_loaded_'
        fixtures = [Fixup(4, k, 4, 9, False, (5, None), (2, 1), 0) for k in (0, 4)]
        params = (4, bytes(8), [None, symbol], fixtures, {symbol: 23})
        with self.assertRaisesRegex(ValueError, 'Unsupported DATA'):
            bind_data_fields(*params)
        self.assertEqual(bind_data_fields(*params, frame=(5, None)), (pack('<II', 23, 23), {0: 23, 4: 23}))

    def test_small_model_fallback_message(self):
        pool = dict(name='CONST', cls='DATA', data=b'Floating-point support not loaded\r\n\0')
        field = Fixup(1, 2, 4, 9, False, (1, 1), (0, 2), 0)
        args = ('_no_support_loaded_', [None, None, pool], field)
        self.assertEqual(local_string(*args, b'\xb8' + bytes(4)), '_float_support_message')
        with self.assertRaises(ValueError):
            local_string(*args, b'\xb8\1' + bytes(3))

    def test_small_model_dpmi_vendor_and_frame(self):
        pool = dict(name='CONST', cls='DATA', data=b'RATIONAL DOS/4G\0')
        insn = b'\xbe' + bytes(4)
        def bind(group, data=pool, load=insn):
            fix = Fixup(1, 0, 4, 9, False, (1, group), (0, 2), 0)
            return local_string('__hook387', [None, None, data], fix, load)
        self.assertEqual(bind(1), '_dpmi_vendor')
        with self.assertRaises(ValueError):
            bind(2)
        with self.assertRaises(ValueError):
            bind(1, dict(pool, data=pool['data'].lower()))
        with self.assertRaises(ValueError):
            bind(1, load=b'\xbb' + insn[1:])

    def test_crt_callbacks_and_last_loaded_byte(self):
        from bind_crt_records import TARGETS
        from verify_initialized_suite import verify_crt_records
        raw, base, header = 0xb4fb4, 0x999b4, 0x80
        priorities = (32, 1, 2, 32, 32, 32, 1, 32)

        def records(bias):
            return b''.join(pack('<BBI', 0, p, t - bias)
                            for p, t in zip(priorities, TARGETS, strict=True))

        table = records(0x10000)
        exe = bytearray(raw) + table[:-1]
        pack_into('<I', exe, 0x3c, header)
        pack_into('<I', exe, header + 0x14, 1)
        pack_into('<II', exe, header + 0x28, 4096, 47)
        pack_into('<I', exe, header + 0x80, raw)
        loaded = bytearray(base) + records(0)
        pointers = {base + 6*i + 2: t for i, t in enumerate(TARGETS)}
        with patch('bind_crt_records.bind_crt_records', return_value=table) as bind:
            report = verify_crt_records(exe, b'', loaded, pointers)
            self.assertEqual((report['bytes'], report['loaded_bytes'], report['le_targets']), (47, 48, 8))
            for i in (1, 6):
                swapped = {**pointers, base + 6*i + 2: TARGETS[7-i]}
                with self.subTest(index=i), self.assertRaisesRegex(ValueError, 'CRT table DATA'):
                    verify_crt_records(exe, b'', loaded, swapped)
            with self.assertRaisesRegex(ValueError, 'CRT table DATA'):
                verify_crt_records(exe + b'\0', b'', loaded, pointers)
            loaded[-1] = 1
            with self.assertRaisesRegex(ValueError, 'Loaded CRT'):
                verify_crt_records(exe, b'', loaded, pointers)
            bind.return_value = table[:-1] + b'\1'
            with self.assertRaisesRegex(ValueError, '^CRT table DATA'):
                verify_crt_records(exe, b'', loaded, pointers)

    def test_menu_records_share_names_without_pointer_addends(self):
        from verify_menu_records import bind_captions
        def caption(index, label=1):
            return Fixup(4, index, 4, 9, False, (1, 2), (2, label), 0)

        def bind(values=bytes(12), labels=(1, 4), second=2):
            return bind_captions(4, values, b'\0ON\0OFF\0', 0x100,
                                 dict(zip(('_on', '_off'), labels)), [None, '_on', '_off'],
                                 [caption(0), caption(4, second), caption(8)], 2)

        self.assertEqual(bind()[1], {0: 0x101, 4: 0x104, 8: 0x101})
        for offsets in ((0, 4), (1, 5), (1, 1), (1, 8)):
            with self.subTest(offsets=offsets), self.assertRaises(ValueError):
                bind(labels=offsets)
        with self.assertRaisesRegex(ValueError, 'addend'):
            bind(values=b'\1' + bytes(11))
        with self.assertRaisesRegex(ValueError, 'Unreferenced'):
            bind(second=1)

    def test_pooled_and_external_data_fields(self):
        fixes = [Fixup(4, 0, 4, 9, False, (1, 2), (0, 2), 0),
                 Fixup(4, 4, 4, 9, False, (1, 2), (2, 1), 0)]
        actual = bind_data_fields(4, b'\x03\0\0\0\x10\0\0\0', [None, '_rows'], fixes,
                                  {'_rows': 0x100, '_names': 0x200},
                                  constants={2: ('_names', b'AB\0C\0')})
        self.assertEqual(actual, (b'\x03\x02\0\0\x10\x01\0\0', {0: 0x203, 4: 0x110}))

    def test_rejects_unknown_pool_and_non_string_offsets(self):
        for segment, addend in ((3, 0), (2, 1), (2, 2), (2, 5), (2, 0xffffffff)):
            fix = Fixup(4, 0, 4, 9, False, (1, 2), (0, segment), 0)
            with self.subTest(segment=segment, addend=addend), self.assertRaises(ValueError):
                bind_data_fields(4, addend.to_bytes(4, 'little'), [None], [fix],
                                 {'_names': 8}, constants={2: ('_names', b'AB\0C\0')})

    def test_key_menu_checks_label_opcodes_and_pool_boundaries(self):
        name = 'run_key_binding_menu_'
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (0, 2), 0)
        pool = dict(name='CONST', cls='DATA', data=bytes(852))
        push = b'\x68' + bytes(4)
        self.assertEqual(local_string(name, [None, None, pool], fix, push), '_key_blank_name')
        for bad in (dict(pool, name='_DATA'), dict(pool, cls='CODE'),
                    dict(pool, data=b'x' + bytes(851)), dict(pool, data=bytes(851))):
            with self.assertRaises(ValueError):
                local_string(name, [None, None, bad], fix, push)
        with self.assertRaises(ValueError):
            local_string(name, [None, None, pool], fix, b'\x68\1\0\0\0')
        pool['data'] = b'\0PRESS A KEY\0'.ljust(852, b'\0')
        load = b'\xb9\1\0\0\0'
        self.assertEqual(local_string(name, [None, None, pool], fix, load), '_key_blank_name')
        for bad in [b'\x68' + load[1:], b'\xb9\2\0\0\0', b'\xb9' + bytes([255]) * 4, load[:-1]]:
            with self.assertRaises(ValueError):
                local_string(name, [None, None, pool], fix, bad)
        with self.assertRaises(ValueError):
            local_string('run_keyboard_settings_', [None, None, pool], fix, load)

    def test_filename_loads_belong_to_their_driver(self):
        fix = Fixup(1, 32, 4, 9, False, (1, 2), (0, 2), 0)
        pool = dict(name='CONST', cls='DATA', data=b'hmidrv.386\0')
        load = b'\xba' + bytes(4)
        for name, anchor, data in (('load_audio_driver_image_', '_driver_filename', pool['data']),
                                   ('open_audio_detector_', '_detector_filename', b'hmidet.386\0')):
            parts = [None, None, dict(pool, data=data)]
            self.assertEqual(local_string(name, parts, fix, load), anchor)
            for insn in (b'\x68' + bytes(4), b'\xba\1\0\0\0', b'\xba'):
                with self.assertRaises(ValueError):
                    local_string(name, parts, fix, insn)
        with self.assertRaises(ValueError):
            local_string('open_audio_detector_', [None, None, pool], fix, load)

    def test_driver_state_requires_all_message_slots_and_ordered_callbacks(self):
        import verify_hmi_state as hmi
        names = ('_driver_state_start', '_audio_system', '_audio_timers', '_audio_detector',
                 '_audio_errors', '_dma_count_ports', '_audio_driver_services', '_driver_state_end')
        base = hmi.DATA_OFFSETS[names[0]]
        publics = [(4, hmi.DATA_OFFSETS[s] - base, s) for s in names]
        services = [None] + [f'service_audio_driver_{n}_' for n in range(5)]
        pool = dict(name='CONST', cls='DATA', data=bytes(562))
        state = dict(name='_DATA', cls='DATA', data=bytes(1384))

        def resolve(messages=1232, callbacks=1360, order=(1, 2, 3, 4, 5)):
            fixes = [Fixup(4, messages + 4*i, 4, 9, False, (1, 2), (0, 2), 0) for i in range(24)]
            fixes += [Fixup(4, callbacks + 4*i, 4, 9, False, (1, 2), (2, n), 0) for i, n in enumerate(order)]
            obj = [None, None, pool, None, state], publics
            with patch.object(hmi, 'read_object', return_value=obj), \
                 patch.object(hmi, 'read_externals', return_value=services), \
                 patch.object(hmi, 'read_fixups', return_value=fixes):
                return hmi.sections('hmidata', b'obj')['_DATA']

        self.assertEqual(resolve()[-1], set(range(1360, 1380, 4)))
        with self.assertRaisesRegex(ValueError, 'message pointer'):
            resolve(messages=1228)
        with self.assertRaisesRegex(ValueError, 'callback order'):
            resolve(callbacks=1364)
        with self.assertRaisesRegex(ValueError, 'callback order'):
            resolve(order=(1, 3, 2, 4, 5))

    def test_bridge_blocks_exclude_alignment_and_require_exact_publics(self):
        import verify_hmi_state as hmi
        lengths = {'dmstate': (250, 14), 'mixstate': (72, 15)}
        for name, (size, count) in lengths.items():
            _, _, expected = hmi.STORAGE[name]
            public = [(4, offset, symbol) for symbol, offset in expected]
            self.assertEqual((len(public), public[-1][1]), (count, size - 4))
            data = dict(name='_DATA', cls='DATA', data=bytes(size))
            obj = [None, None, None, None, data], public
            with patch.object(hmi, 'read_object', return_value=obj), \
                 patch.object(hmi, 'read_externals', return_value=[None]), \
                 patch.object(hmi, 'read_fixups', return_value=[]) as fixups:
                _, base, raw, targets, code = hmi.sections(name, b'obj')['_DATA']
                self.assertEqual(base, hmi.DATA_OFFSETS[expected[0][0]])
                self.assertEqual((len(raw), targets, code), (size, {}, set()))
                data['data'] = bytes(size + 2)
                with self.assertRaisesRegex(ValueError, 'layout'):
                    hmi.sections(name, b'obj')
                data['data'] = bytes(size)
                fixups.return_value = [Fixup(4, 0, 4, 9, False, (1, 2), (0, 4), 0)]
                with self.assertRaisesRegex(ValueError, 'pointer'):
                    hmi.sections(name, b'obj')
                fixups.return_value = []
                public[-1] = (4, size - 2, public[-1][2])
                with self.assertRaisesRegex(ValueError, 'layout'):
                    hmi.sections(name, b'obj')

    def test_table_with_code_and_data_pointers(self):
        payload = pack('<II', 64, 32)
        targets = {0: 64, 4: 32}
        exe = bytes(0x9b600) + payload
        pointers = {0x80000: 0x80040, 0x80004: 0x10020}
        loaded = bytes(0x80000) + pack('<II', *pointers.values())

        def verify(sites, image=loaded):
            return verify_data_span(exe, b'obj', 'example.obj', 'mixed', 0, payload, targets,
                                    code_sites=sites, pointers=pointers, loaded=image)

        self.assertEqual(verify({4})['le_targets'], 2)
        with self.assertRaisesRegex(ValueError, 'missing CODE pointer'):
            verify({4, 8})
        for sites in (set(), {0}, {0, 4}):
            with self.assertRaisesRegex(ValueError, 'LE targets differ'):
                verify(sites)
        with self.assertRaisesRegex(ValueError, 'loaded bytes differ'):
            verify({4}, loaded[:-1])

    def test_rejects_overlaps_and_relative_fixups(self):
        fix = Fixup(1, 0, 4, 9, False, (1, 2), (2, 1), 0)
        relative = Fixup(1, 0, 4, 9, True, (1, 2), (2, 1), 0)
        for fixes in ([fix, fix], [relative]):
            with self.subTest(fixes=fixes), self.assertRaisesRegex(ValueError, 'Unsupported DATA pointer'):
                self.bind(fixes)
