"""Compare a trusted local export from the exact fictional forecast experiment."""
import csv
import io
from pathlib import Path
import sys

FIELDS = 'phase,cutoff_day,builds,on_hand,po_due,move_deadline,scheduled,incoming,demand,forecast,promise_short'
EXPECTED = (
    'requested,10,1,0,12,12,12,12,10,2,0',
    'split_approved,10,1,0,10,10,12,12,10,2,0',
    'earlier_commitment,10,2,0,10,10,12,12,12,0,2',
    'schedule_aligned,10,2,0,10,10,10,10,12,-2,2',
    'later_cutoff,14,2,0,12,12,12,12,12,0,0',
)


def check(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 4096:
        raise ValueError('Use a regular test export up to 4 KiB')
    with path.open('rb') as source:
        content = source.read(4097)
    if len(content) > 4096:
        raise ValueError('Unexpected size')
    actual = list(csv.reader(io.StringIO(content.decode('utf-8')), strict=True))
    if len(actual) != len(EXPECTED) + 1 or actual[0] != FIELDS.split(','):
        raise ValueError('Expected the exact header and five forecast rows')
    for row, expected in zip(actual[1:], EXPECTED):
        if row != expected.split(','):
            raise ValueError('Check the ' + expected.split(',')[0] + ' snapshot')
    return 'Day 10 | 10 promised, 12 needed | forecast 0 before alignment, -2 after | day 14 forecast 0'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 -B check.py forecast.csv')
    try:
        print(check(Path(sys.argv[1])))
    except (OSError, ValueError, csv.Error) as exc:
        sys.exit('Review required: ' + str(exc))
