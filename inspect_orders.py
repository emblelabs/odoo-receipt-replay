"""Show the closing or held step for each order in the published Emble Labs exercise.

This query explains six fixtures. It assumes the first delivery carries the ordered
item, and cannot verify an arbitrary purchase order. Run verify.py for the full audit.
"""
import csv
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent


def decisions(db):
    for name in ('record', 'events'):
        with (ROOT / (name + '.csv')).open(encoding='utf8', newline='') as file:
            rows = csv.reader(file)
            names = next(rows)
            if not all(n.isidentifier() for n in names):
                raise ValueError('Unexpected field name')
            cols = ', '.join('"' + n + '" text' for n in names)
            db.execute(f'CREATE TABLE {name} ({cols})')
            placeholders = ','.join('?' for n in names)
            db.executemany(f'INSERT INTO {name} VALUES ({placeholders})', rows)
    result = db.execute((ROOT / 'inspect.sql').read_text(encoding='utf8'))
    return [s[0] for s in result.description], result.fetchall()


if __name__ == '__main__':
    db = sqlite3.connect(':memory:')
    columns, data = decisions(db)
    db.close()
    csv.writer(sys.stdout, lineterminator='\n').writerows([columns, *data])
