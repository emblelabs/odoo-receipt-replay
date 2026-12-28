import csv
import unittest
from compare import HERE, check, records


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.trace = records(HERE / 'record.csv')
        with (HERE / 'final.csv').open(encoding='utf8', newline='') as f:
            self.rows = list(csv.DictReader(f))
        self.pending, = (r for r in self.rows if r['state'] == 'assigned')
        self.closing, = (r for r in self.rows if r['origin'] == 'P00003 / GRN-320')

    def test_reordered_and_renumbered(self):
        check(self.trace, self.rows[::-1])
        for row in self.trace + self.rows:
            for field in ('order', 'pending_origin', 'transfer', 'transfers', 'po', 'origin', 'receipt'):
                if field in row:
                    row[field] = row[field].replace('P0', 'P9').replace('WH/IN/0', 'WH/IN/8')
        check(self.trace, self.rows[::-1])

    def test_closing_receipt_cannot_become_another_orders_backorder(self):
        # Leave every transfer ID in the export, but lose P00003's closing move.
        wrong = dict(self.pending, receipt=self.closing['receipt'])
        rows = [wrong if row == self.closing else row for row in self.rows]
        with self.assertRaises(ValueError):
            check(self.trace, rows)

    def test_pending_transfer_needs_its_own_id(self):
        for receipt in ('', '  ', 'A|B', self.closing['receipt']):
            with self.subTest(receipt=receipt), self.assertRaises(ValueError):
                self.pending['receipt'] = receipt
                check(self.trace, self.rows)

    def test_missing_duplicate_and_extra_transfers(self):
        for row in (self.pending, self.closing):
            with self.subTest(missing=row['receipt']), self.assertRaises(ValueError):
                check(self.trace, [r for r in self.rows if r != row])
            with self.subTest(duplicate=row['receipt']), self.assertRaises(ValueError):
                check(self.trace, self.rows + [row])
        with self.assertRaises(ValueError):
            check(self.trace, self.rows + [dict(self.pending, receipt='WH/IN/00999')])

    def test_pending_details(self):
        for field, value in [('state', 'done'), ('stock', '12'), ('origin', 'GRN-319'), ('picked', 't')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                bad = dict(self.pending, **{field: value})
                check(self.trace, [bad if r == self.pending else r for r in self.rows])
