import unittest

from compare_watcom_runtime_probes import compare_probe, run
from test_watcom_marker_retry import object_with_code


class RuntimeProbeComparison(unittest.TestCase):
    def test_compares_only_body_before_compiler_return(self):
        blob = object_with_code(b'\x31\xc0\xc3')
        result = compare_probe(blob, 'test', b'xx\x31\xc0\xeb', 2, 2)
        self.assertTrue(result['matches_original_body'])
        self.assertTrue(result['compiler_return_excluded'])
        self.assertFalse(compare_probe(blob, 'test', b'\x90\x90', 0, 2)['matches_original_body'])

    def test_rejects_wrong_layout_and_bounds(self):
        blob = object_with_code(b'\x31\xc0\xc3')
        for public, offset, size in [('other', 0, 2), ('test', -1, 2), ('test', 1, 2), ('test', 0, 1)]:
            with self.subTest(public=public, offset=offset, size=size), self.assertRaises(ValueError):
                compare_probe(blob, public, b'xx', offset, size)

    def test_rejects_unpinned_reference_before_compilation(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'original.exe'
            path.write_bytes(b'not the original')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                run(path, path.parent, path.parent)
