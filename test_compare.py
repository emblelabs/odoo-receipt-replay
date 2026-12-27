import csv
import unittest
from compare import HERE, check, records


class ExportTest(unittest.TestCase):
    def test_transfers(self):
        trace = records(HERE/'record.csv')
        with (HERE/'final.csv').open(encoding='utf8',newline='') as f:
            rows = list(csv.DictReader(f))
        check(trace, rows[::-1])
        invalid = [rows[:-1], rows+[rows[-1]]]
        for field,value in [('state','done'), ('stock','12'), ('origin','GRN-319'), ('picked','t')]:
            invalid.append(rows[:-1]+[dict(rows[-1],**{field:value})])
        for bad in invalid:
            with self.assertRaises(ValueError):
                check(trace, bad)
