"""Run with python3 -B -m unittest test_verify beside the data files."""
import unittest
from pathlib import Path

from verify import inputs, records, verify


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.rows = records(Path('record.csv'))
        self.expected = inputs(Path('.'))

    def changed(self, run, event, **fields):
        return [dict(r, **fields) if (r['source'] + '/' + r['rule'], r['step']) == (run, str(event))
                else r for r in self.rows]

    def rejects(self, rows):
        with self.assertRaises(ValueError):
            verify(rows, *self.expected)

    def test_published_and_renumbered(self):
        verify(self.rows, *self.expected)
        for row in self.rows:
            for k in ('order','pending_origin','transfer','transfers'):
                row[k] = row[k].replace('P0', 'P9').replace('/IN/0','/IN/8')
        verify(self.rows, *self.expected)

    def test_incomplete_or_duplicate(self):
        self.rejects(self.rows[:-1])
        self.rejects(self.rows + self.rows[:1])
        self.rejects(self.rows[:1] + self.rows[:1] + self.rows[2:])
        self.rejects(self.changed('scan/matched', 1, source='model'))
        self.rejects(self.changed('scan/matched', 1, extra=''))

    def test_intermediate_changes_even_if_final_quantities_match(self):
        for k, v in dict(received='12', cartons='11', other='1', outstanding='1',
                         pending='0', pending_origin='', proposal='10', action='skip',
                         transfer='new', applied='2', completed='2', moves='10|0').items():
            with self.subTest(field=k):
                self.rejects(self.changed('scan/matched', 3, **{k: v}))

    def test_transfer_identity_and_closing_reference(self):
        self.rejects(self.changed('model/matched', 2, transfer='replacement'))
        self.rejects(self.changed('scan/matched', 5, sources='GRN-318|GRN-318'))
        self.rejects(self.changed('scan/reference', 5, sources='GRN-318|GRN-319'))
        self.rejects(self.changed('scan/balance', 2, moves='8|4'))
        self.rejects(self.changed('model/matched', 5, order='replaced'))
        self.rejects(self.changed('scan/matched', 4, transfers='unknown'))

    def test_proposal_and_effect_are_different(self):
        self.rejects(self.changed('model/reference', 4, proposal='2'))
        self.rejects(self.changed('model/reference', 4, applied='10'))
        self.rejects(self.changed('model/matched', 5, received='12', cartons='12'))
        self.rejects(self.changed('scan/balance', 2, applied='2.0000000000000000001'))


if __name__ == '__main__':
    unittest.main()
