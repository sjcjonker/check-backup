"""Backup status parsing and Nagios exit status regressions, no remote access."""
import contextlib
from importlib.machinery import SourceFileLoader
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
loader = SourceFileLoader('backup', str(ROOT / 'check_backup'))
backup = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(backup)

class BackupTests(unittest.TestCase):
    def test_age_boundaries_and_failed_backup(self):
        for age, result in ((0, 0), (3599, 0), (3600, 1), (7199, 1), (7200, 2)):
            with self.subTest(age=age):
                self.assertEqual(backup.assess(10000-age, 0, 3600, 7200, 10000)[0], result)
        self.assertEqual(backup.assess(9999, 1, 3600, 7200, 10000)[0], 2)
        self.assertEqual(backup.assess(10001, 0, 3600, 7200, 10000)[0], 3)
        self.assertEqual(backup.assess(10000-3600, 0, 3600, 3600, 10000)[0], 2)

    def test_legacy_daily_and_weekly_arguments(self):
        for days in (2, 7):
            self.assertEqual(backup.parse_args([f'd{days}', 'h2', 'x2', 'f/status']),
                             (Path('/status'), days*86400+7200, (days*86400+7200)*2))

    def test_invalid_inputs_cannot_be_evaluated_as_shell(self):
        for argv in ([], ['d0', 'f/x'], ['h1', 'x0', 'f/x'], ['h1', 'h2', 'f/x'],
                     ['h1;echo BAD', 'f/x'], ['h1', 'uuser@host', 'f/x']):
            with self.subTest(argv=argv), self.assertRaises(ValueError):backup.parse_args(argv)

    def test_bounded_strict_status_file_and_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'backup status'
            path.write_text('100 0\n')
            self.assertEqual(backup.read_status(path), (100, 0))
            for data in ('', '100', '100 0 extra', '-100 0', '100 x', '0'*4097):
                path.write_text(data)
                with self.subTest(data=data[:20]), self.assertRaises(ValueError):backup.read_status(path)
            with self.assertRaises(ValueError):backup.read_status(Path(folder))

    def test_special_files_are_rejected_before_open(self):
        with tempfile.TemporaryDirectory() as folder:
            fifo = Path(folder) / 'fifo'
            os.mkfifo(fifo)
            for path in (Path(folder), fifo):
                with self.subTest(path=path), patch.object(backup.os, 'open') as opened:
                    with self.assertRaises(ValueError):
                        backup.read_status(path)
                    opened.assert_not_called()

    def test_opened_object_is_checked_and_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'status'
            path.write_text('100 0')
            fifo = Path(folder) / 'fifo'
            os.mkfifo(fifo)
            descriptor = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
            with patch.object(backup.os, 'open', return_value=descriptor):
                with self.assertRaises(ValueError):
                    backup.read_status(path)
            with self.assertRaises(OSError):
                os.fstat(descriptor)

    def test_symlink_to_regular_status_remains_supported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'status'
            path.write_text('100 0')
            link = Path(folder) / 'status-link'
            link.symlink_to(path)
            self.assertEqual(backup.read_status(link), (100, 0))

    def test_cli_preserves_exit_status(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'status';path.write_text('100 0')
            with patch.object(backup.time, 'time', return_value=200), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(backup.main(['h1', 'f'+str(path)]), 0)
                path.write_text('100 2')
                self.assertEqual(backup.main(['h1', 'f'+str(path)]), 2)
                path.unlink()
                self.assertEqual(backup.main(['h1', 'f'+str(path)]), 3)
