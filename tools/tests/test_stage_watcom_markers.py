"""Check serial marker staging without running DOSBox."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from stage_watcom_markers import marker_batches, run_staged


class MarkerBatches(TestCase):
    def test_partition(self):
        self.assertEqual(marker_batches(list(range(5)), 2), [[0, 1], [2, 3], [4]])
        with self.assertRaises(ValueError):
            marker_batches([1], 0)
        with self.assertRaises(ValueError):
            marker_batches([], 2)

    def test_serial_runs_require_completion(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / 'count.bat').write_text('@echo off\nwcc386 a.c\nwcc386 b.c\n')
            (directory / 'count.conf').write_text('call count.bat\n')
            calls = []

            def complete(*args, **kwargs):
                self.assertEqual((directory / 'part.txt').read_text(), 'PENDING')
                calls.append((directory / 'part.bat').read_text())
                (directory / 'part.txt').write_text(f'PART{len(calls) - 1}')

            with patch('stage_watcom_markers.subprocess.run', side_effect=complete):
                run_staged(directory, Path('dosbox.exe'), 1)
            self.assertEqual(len(calls), 2)
            self.assertIn('wcc386 a.c', calls[0])
            self.assertIn('wcc386 b.c', calls[1])
            self.assertEqual((directory / 'done.txt').read_text().strip(), 'DONE')

    def test_incomplete_batch_is_rejected(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / 'count.bat').write_text('wcc386 a.c\n')
            (directory / 'count.conf').write_text('call count.bat\n')
            with patch('stage_watcom_markers.subprocess.run'):
                with self.assertRaisesRegex(ValueError, 'did not complete'):
                    run_staged(directory, Path('dosbox.exe'), 1)
            self.assertFalse((directory / 'done.txt').exists())
