'''Pretty-print and sort JSON files with backups.'''
from __future__ import annotations

import argparse
import json
from pathlib import Path

from store import BackupLedger


class JsonFormatError(Exception):
    '''Raised when a file cannot be parsed or written.'''


def format_json(text: str, *, sort_keys: bool, indent: int) -> str:
    if indent < 0 or indent > 8:
        raise JsonFormatError('indent must be between 0 and 8')
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise JsonFormatError(f'invalid JSON at line {exc.lineno} column {exc.colno}: {exc.msg}') from exc
    return json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False) + chr(10)


def backup_path(path: Path) -> Path:
    return path.with_name(path.name + '.bak')


def process_file(
    path: Path,
    *,
    sort_keys: bool,
    indent: int,
    in_place: bool,
    check: bool,
    ledger: BackupLedger | None,
) -> tuple[int, str]:
    try:
        original = path.read_text(encoding='utf-8')
    except OSError as exc:
        return 2, f'{path}: cannot read: {exc}'
    try:
        formatted = format_json(original, sort_keys=sort_keys, indent=indent)
    except JsonFormatError as exc:
        return 2, f'{path}: {exc}'
    if check:
        if original == formatted:
            return 0, f'{path}: formatted'
        return 1, f'{path}: would reformat'
    if not in_place:
        return 0, formatted.rstrip(chr(10))
    if original == formatted:
        return 0, f'{path}: unchanged'
    backup = backup_path(path)
    try:
        backup.write_text(original, encoding='utf-8')
        path.write_text(formatted, encoding='utf-8')
    except OSError as exc:
        return 2, f'{path}: cannot write: {exc}'
    if ledger is not None:
        ledger.record(path, backup, len(original.encode('utf-8')))
    return 0, f'{path}: formatted, backup {backup}'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='jsonfmt', description='Pretty-print and sort JSON files.')
    parser.add_argument('files', nargs='*', type=Path, help='JSON files to format')
    parser.add_argument('--sort', action='store_true', help='sort object keys')
    parser.add_argument('--in-place', action='store_true', help='write changes back and keep a .bak copy')
    parser.add_argument('--indent', type=int, default=2, help='indent width, 0..8 (default: 2)')
    parser.add_argument('--db', type=Path, default=Path('.jsonfmt.sqlite3'), help='backup ledger database')
    parser.add_argument('--history', action='store_true', help='show recent backup ledger entries')
    parser.add_argument('--check', action='store_true', help='exit 1 when files are not formatted')
    return parser


def print_history(ledger: BackupLedger) -> int:
    rows = ledger.recent(10)
    if not rows:
        print('no backups recorded')
        return 0
    for source, backup, byte_count, recorded_at in rows:
        print(f'{recorded_at} {byte_count:>8} {source} -> {backup}')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.indent < 0 or args.indent > 8:
        parser.error('--indent must be between 0 and 8')
    if args.history:
        if not args.db.exists():
            print('no backups recorded')
            return 0
        with BackupLedger(args.db) as ledger:
            return print_history(ledger)
    if not args.files:
        parser.error('at least one JSON file is required')
    if args.check and args.in_place:
        parser.error('--check and --in-place cannot be combined')
    ledger = None
    if args.in_place:
        ledger = BackupLedger(args.db)
    try:
        status = 0
        for path in args.files:
            code, message = process_file(
                path,
                sort_keys=args.sort,
                indent=args.indent,
                in_place=args.in_place,
                check=args.check,
                ledger=ledger,
            )
            print(message)
            status = max(status, code)
        return status
    finally:
        if ledger is not None:
            ledger.close()


if __name__ == '__main__':
    raise SystemExit(main())
