import os
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(os.environ.get('CALENDAR_MAKER_EXECUTABLE'),
                     'set CALENDAR_MAKER_EXECUTABLE to test a built executable')
class StandaloneTests(unittest.TestCase):
    def setUp(self):
        self.executable = Path(os.environ['CALENDAR_MAKER_EXECUTABLE']).resolve()
        self.assertTrue(self.executable.is_file(), self.executable)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.directory = Path(self.temp_dir.name)

    def run_binary(self, *args):
        environment = os.environ.copy()
        environment.pop('PYTHONPATH', None)
        environment.pop('PYTHONHOME', None)
        return subprocess.run([str(self.executable), *args], cwd=self.directory,
                              env=environment, capture_output=True, text=True,
                              encoding='utf-8', timeout=90, check=False)

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_help(self):
        result = self.run_binary('--help')
        self.assert_success(result)
        self.assertIn('--starred-days-file', result.stdout)
        self.assertIn('--add-starred-day', result.stdout)

    def test_bundled_defaults_without_source_or_local_configuration(self):
        result = self.run_binary('--list-starred-days')
        self.assert_success(result)
        self.assertEqual(result.stdout, 'gregorian:\n  02-27\n  03-30\n  11-17\n  12-24\n'
                                       'lunar:\n  02-04\n  02-21\n  10-20\n  11-10\n')
        self.assertFalse((self.directory / 'starred_days.json').exists())

    def test_add_list_remove_and_explicit_configuration(self):
        self.assert_success(self.run_binary('--add-starred-day', 'gregorian', '06-15'))
        path = self.directory / 'starred_days.json'
        self.assertTrue(path.exists())
        result = self.run_binary('--starred-days-file', str(path), '--list-starred-days')
        self.assert_success(result)
        self.assertIn('  06-15\n', result.stdout)
        self.assertIn('  02-27\n', result.stdout)
        self.assert_success(self.run_binary('--remove-starred-day', 'gregorian', '06-15'))
        result = self.run_binary('--list-starred-days')
        self.assert_success(result)
        self.assertNotIn('  06-15\n', result.stdout)

    def test_errors_preserve_nonzero_exit_status(self):
        missing = self.run_binary('--starred-days-file', 'missing.json', '--list-starred-days')
        self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
        invalid = self.run_binary('--add-starred-day', 'gregorian', '02-30')
        self.assertEqual(invalid.returncode, 1, invalid.stdout + invalid.stderr)
        self.assertFalse((self.directory / 'starred_days.json').exists())


if __name__ == '__main__':
    unittest.main()
