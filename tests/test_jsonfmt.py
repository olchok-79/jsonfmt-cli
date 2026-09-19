import json
import tempfile
import unittest
from pathlib import Path

import jsonfmt
from store import BackupLedger


class FormatJsonTests(unittest.TestCase):
    def test_sort_keys_and_indent(self):
        text = json.dumps({'b': 1, 'a': [2, 3]}, separators=(',', ':'))
        expected = json.dumps({'a': [2, 3], 'b': 1}, indent=2, sort_keys=True) + chr(10)
        self.assertEqual(jsonfmt.format_json(text, sort_keys=True, indent=2), expected)

    def test_invalid_json_raises(self):
        with self.assertRaises(jsonfmt.JsonFormatError):
            jsonfmt.format_json('{', sort_keys=False, indent=2)

    def test_indent_bounds(self):
        with self.assertRaises(jsonfmt.JsonFormatError):
            jsonfmt.format_json('{}', sort_keys=False, indent=9)


class ProcessFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_in_place_writes_backup_and_ledger(self):
        path = self.root / 'config.json'
        original = json.dumps({'b': 2, 'a': 1}, separators=(',', ':'))
        path.write_text(original, encoding='utf-8')
        db = self.root / 'ledger.sqlite3'
        with BackupLedger(db) as ledger:
            code, message = jsonfmt.process_file(
                path,
                sort_keys=True,
                indent=2,
                in_place=True,
                check=False,
                ledger=ledger,
            )
        self.assertEqual(code, 0)
        self.assertIn('backup', message)
        expected = json.dumps({'a': 1, 'b': 2}, indent=2, sort_keys=True) + chr(10)
        self.assertEqual(path.read_text(encoding='utf-8'), expected)
        self.assertEqual((self.root / 'config.json.bak').read_text(encoding='utf-8'), original)
        with BackupLedger(db) as ledger:
            rows = ledger.recent()
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0][1].endswith('config.json.bak'))

    def test_check_reports_unformatted_file(self):
        path = self.root / 'config.json'
        path.write_text(json.dumps({'a': 1}, separators=(',', ':')), encoding='utf-8')
        code, message = jsonfmt.process_file(
            path,
            sort_keys=False,
            indent=2,
            in_place=False,
            check=True,
            ledger=None,
        )
        self.assertEqual(code, 1)
        self.assertIn('would reformat', message)

    def test_missing_file_returns_two(self):
        code, message = jsonfmt.process_file(
            self.root / 'missing.json',
            sort_keys=False,
            indent=2,
            in_place=False,
            check=False,
            ledger=None,
        )
        self.assertEqual(code, 2)
        self.assertIn('cannot read', message)


class MainTests(unittest.TestCase):
    def test_history_without_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = jsonfmt.main(['--history', '--db', str(Path(tmp) / 'missing.sqlite3')])
        self.assertEqual(code, 0)


if __name__ == '__main__':
    unittest.main()
