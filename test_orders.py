import hashlib
import sqlite3
import unittest
from urllib.parse import parse_qs, urlsplit
from inspect_orders import ROOT, decisions


class QueryTest(unittest.TestCase):
    def test_browser_and_local_inputs(self):
        readme = (ROOT/'README.md').read_text(encoding='utf8')
        link = urlsplit(readme.split('in Datasette Lite](')[1].split(')')[0])
        self.assertEqual(link.netloc, 'lite.datasette.io')
        query = parse_qs(link.query)
        self.assertEqual(query['analytics'], ['off'])
        base = 'https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/e710361e8bc294e70f9ac8d10b2c46ad83bee14e/'
        self.assertEqual(query['csv'], [base+'record.csv', base+'events.csv'])
        self.assertEqual(parse_qs(link.fragment.split('?')[1])['sql'], [(ROOT/'inspect.sql').read_text().strip()])
        for name, digest in [
            ('record.csv','7da73dccbcc01818cbd631e0f4c2f2ca17276fee3e23e04ee08c67596e2fbc8e'),
            ('events.csv','3b85f8db5bc81acdf30878d56a9c695a8f0e45bdd607007b0523bedbcf23cdcf')]:
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), digest)

    def test_decisions(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        columns, rows = decisions(db)
        self.assertEqual(columns, ['po','outcome','source','rule','step','receipt','sku','received'])
        self.assertEqual([row[0] for row in rows], [f'P0000{i}' for i in range(2,8)])
        self.assertEqual([row[1] for row in rows], [
            'Repeated receipt','Wrong item','Correct delivery',
            'Repeated receipt','Wrong item','Held for review'])
        self.assertEqual([row[4] for row in rows], list('245245'))
        self.assertEqual([row[7] for row in rows], ['12.0'] * 5 + ['10.0'])
