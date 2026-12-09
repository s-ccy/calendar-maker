import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from calendar_maker import main
from calendar_maker.gen_calendar import CalendarSource, create_svg_calendar, run_calendar_maker
from calendar_maker.utils.starred_days import (
    is_starred_day,
    load_starred_days,
    parse_starred_date,
    save_starred_days,
)


class StarredDaysTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / 'stars.json'
        self.data = {'gregorian': {(2, 27)}, 'lunar': {(2, 4)}}
        save_starred_days(self.path, self.data)

    def test_round_trip_and_matching(self):
        loaded = load_starred_days(self.path)
        self.assertEqual(loaded, self.data)
        self.assertTrue(is_starred_day(2, 27, starred_days=loaded))
        self.assertTrue(is_starred_day(2, 4, 'lunar', loaded))
        self.assertFalse(is_starred_day(2, 4, 'gregorian', loaded))
        self.assertFalse(is_starred_day(2, 27, 'unknown', loaded))
        self.assertEqual(json.loads(self.path.read_text()),
                         {'gregorian': ['02-27'], 'lunar': ['02-04']})

    def test_default_file_precedence_and_original_dates(self):
        previous_dir = Path.cwd()
        os.chdir(self.temp_dir.name)
        try:
            defaults = load_starred_days()
            self.assertEqual(defaults, {
                'gregorian': {(2, 27), (3, 30), (11, 17), (12, 24)},
                'lunar': {(2, 4), (2, 21), (10, 20), (11, 10)},
            })
            save_starred_days(Path('starred_days.json'), self.data)
            self.assertEqual(load_starred_days(), self.data)
        finally:
            os.chdir(previous_dir)

    def test_date_validation(self):
        for calendar, value, expected in [('gregorian', '02-29', (2, 29)),
                                           ('lunar', '12-30', (12, 30)),
                                           ('lunar', '2-4', (2, 4))]:
            with self.subTest(calendar=calendar, value=value):
                self.assertEqual(parse_starred_date(calendar, value), expected)
        for calendar, value in [('gregorian', '02-30'), ('gregorian', '04-31'),
                                ('lunar', '02-31'), ('lunar', '13-01'),
                                ('lunar', '00-01'), ('lunar', '01-00'),
                                ('other', '02-04'), ('gregorian', '2026-02-04'),
                                ('gregorian', 'x-y'), ('gregorian', '-1-01')]:
            with self.subTest(calendar=calendar, value=value):
                with self.assertRaises(ValueError):
                    parse_starred_date(calendar, value)

    def test_invalid_configuration_is_not_ignored(self):
        invalid_data = [[], {}, {'gregorian': [], 'lunar': [], 'extra': []},
                        {'gregorian': '02-27', 'lunar': []},
                        {'gregorian': [True], 'lunar': []},
                        {'gregorian': ['02-30'], 'lunar': []},
                        {'gregorian': [], 'lunar': ['2-4', '02-04']}]
        for data in invalid_data:
            with self.subTest(data=data):
                self.path.write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'configuration'):
                    load_starred_days(self.path)
        self.path.write_text('{broken', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'configuration'):
            load_starred_days(self.path)
        self.path.unlink()
        with self.assertRaisesRegex(OSError, 'cannot read'):
            load_starred_days(self.path)

    def test_empty_lists_and_utf8_bom(self):
        self.path.write_text('{"gregorian": [], "lunar": []}', encoding='utf-8-sig')
        self.assertEqual(load_starred_days(self.path), {'gregorian': set(), 'lunar': set()})

    def test_failed_atomic_replace_preserves_existing_file(self):
        before = self.path.read_bytes()
        with patch.object(Path, 'replace', side_effect=PermissionError('read only')):
            with self.assertRaises(PermissionError):
                save_starred_days(self.path, {'gregorian': set(), 'lunar': set()})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_source_matches_gregorian_and_lunar_dates(self):
        with patch('calendar_maker.gen_calendar.get_chinese_calendar_day',
                   side_effect=lambda current: {
                       'lunar_month': 2, 'lunar_day': 4 if current.day == 1 else 5,
                       'festivals': [],
                   }), patch.object(CalendarSource, 'holidays', return_value={'hk': {}, 'uk': {}}):
            days = CalendarSource(self.data).month(2026, 2)
        self.assertEqual([day['day'] for day in days if day['starred']], [1, 27])

    def test_svg_renders_only_configured_star(self):
        source = CalendarSource({'gregorian': {(2, 27)}, 'lunar': set()})
        output = self.path.parent / 'february.svg'
        with patch.object(source, 'holidays', return_value={'hk': {}, 'uk': {}}):
            create_svg_calendar(source, 2026, 2, output)
        root = ElementTree.parse(output).getroot()
        text = [element.text for element in root.iter('{http://www.w3.org/2000/svg}text')]
        self.assertEqual(text.count('\u2605'), 1)


class StarredDaysCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / 'stars.json'
        save_starred_days(self.path, {'gregorian': set(), 'lunar': set()})
        self.base_args = ['--starred-days-file', str(self.path), '--log-dir', self.temp_dir.name]
        self.logging_patch = patch('calendar_maker.gen_calendar.setup_logging')
        self.logging_patch.start()
        self.addCleanup(self.logging_patch.stop)

    def test_add_list_remove_without_generation(self):
        with patch('calendar_maker.gen_calendar.generate_year') as generate:
            self.assertEqual(run_calendar_maker(self.base_args + ['--add-starred-day', 'lunar', '2-4']), 0)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(run_calendar_maker(self.base_args + ['--list-starred-days']), 0)
            self.assertEqual(output.getvalue(), 'gregorian:\nlunar:\n  02-04\n')
            self.assertEqual(run_calendar_maker(self.base_args + ['--remove-starred-day', 'lunar', '02-04']), 0)
            generate.assert_not_called()
        self.assertEqual(load_starred_days(self.path), {'gregorian': set(), 'lunar': set()})

    def test_invalid_edits_fail_without_changing_file(self):
        commands = [
            ['--remove-starred-day', 'gregorian', '02-27'],
            ['--add-starred-day', 'gregorian', '02-30'],
            ['--add-starred-day', 'other', '02-27'],
        ]
        for command in commands:
            with self.subTest(command=command):
                before = self.path.read_bytes()
                with self.assertLogs(level='ERROR'):
                    self.assertEqual(run_calendar_maker(self.base_args + command), 1)
                self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(run_calendar_maker(self.base_args + ['--add-starred-day', 'gregorian', '02-27']), 0)
        before = self.path.read_bytes()
        with self.assertLogs(level='ERROR'):
            self.assertEqual(run_calendar_maker(self.base_args + ['--add-starred-day', 'gregorian', '2-27']), 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_missing_explicit_file_fails_instead_of_using_defaults(self):
        self.path.unlink()
        with self.assertLogs(level='ERROR'):
            self.assertEqual(run_calendar_maker(self.base_args + ['--list-starred-days']), 1)
        self.assertFalse(self.path.exists())

    def test_first_default_edit_seeds_local_file(self):
        previous_dir = Path.cwd()
        os.chdir(self.temp_dir.name)
        try:
            self.assertEqual(run_calendar_maker(['--add-starred-day', 'gregorian', '01-01']), 0)
            data = load_starred_days(Path('starred_days.json'))
            self.assertIn((1, 1), data['gregorian'])
            self.assertIn((2, 27), data['gregorian'])
            self.assertIn((2, 4), data['lunar'])
        finally:
            os.chdir(previous_dir)

    def test_generation_uses_selected_configuration_and_deduplicates_years(self):
        with patch('calendar_maker.gen_calendar.generate_year') as generate:
            self.assertEqual(run_calendar_maker(self.base_args + ['2026', '2026', '2027']), 0)
        self.assertEqual([call.args[1] for call in generate.call_args_list], [2026, 2027])
        self.assertEqual(generate.call_args.args[0]._starred_days, load_starred_days(self.path))

    def test_management_rejects_years_and_multiple_actions(self):
        for args in [['2026', '--list-starred-days'],
                     ['--list-starred-days', '--add-starred-day', 'lunar', '02-04']]:
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    run_calendar_maker(args)
                self.assertEqual(error.exception.code, 2)

    def test_entry_point_propagates_failure(self):
        with patch('calendar_maker.run_calendar_maker', return_value=1):
            self.assertEqual(main(), 1)


if __name__ == '__main__':
    unittest.main()
