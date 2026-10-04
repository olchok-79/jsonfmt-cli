# jsonfmt-cli

Pretty-print JSON files in place, optionally sorting keys, and keep a SQLite ledger of every backup.

## Quick start

```sh
python jsonfmt.py config.json --sort --in-place
```

The original file is copied to `config.json.bak` before the rewrite. Use `--check` in CI to fail when a file would change.

## Flags

| Flag | Default | Behavior |
| --- | --- | --- |
| `--sort` | off | Sort object keys recursively |
| `--in-place` | off | Rewrite the file and keep a `.bak` copy |
| `--indent N` | `2` | Indent width from `0` to `8` |
| `--db PATH` | `.jsonfmt.sqlite3` | SQLite ledger for backup records |
| `--history` | off | Print the ten most recent ledger entries |
| `--check` | off | Exit `1` when a file is not formatted |

Exit codes: `0` clean, `1` check found a difference, `2` read, parse, or usage error.

## Sample

Input `config.json`:

```json
{"name":"demo","tags":["b","a"],"enabled":true}
```

Command:

```sh
python jsonfmt.py config.json --sort --in-place
```

Output `config.json`:

```json
{
  "enabled": true,
  "name": "demo",
  "tags": [
    "b",
    "a"
  ]
}
```

Backup: `config.json.bak`.

## Tests

```sh
python -m unittest discover -s tests -t .
```

The test suite covers key sorting, indent bounds, in-place backups, ledger rows, and check mode.
