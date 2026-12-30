"""Regression checks for the fixed, fictional supplier scenario. No ERP needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check import check

DATA = Path(__file__).with_name('forecast.csv')


class ForecastTest(unittest.TestCase):
    def test_saved(self):
        self.assertIn('12 needed', check(DATA))

    def test_every_cell_matters(self):
        rows = DATA.read_text().splitlines()
        with TemporaryDirectory() as d:
            export = Path(d) / 'trial.csv'
            for row, line in enumerate(rows):
                for pos in range(len(line.split(','))):
                    with self.subTest(row=row, field=pos):
                        edited = rows.copy()
                        fields = line.split(',')
                        fields[pos] = 'x'
                        edited[row] = ','.join(fields)
                        export.write_text('\n'.join(edited))
                        with self.assertRaises(ValueError):
                            check(export)

    def test_no_final_row_shortcut(self):
        rows = DATA.read_text().splitlines()
        with TemporaryDirectory() as d:
            export = Path(d) / 'trial.csv'
            for changed in ([], rows[:1] + rows[-1:], rows + rows[-1:], rows[:3] + rows[4:]):
                export.write_text('\n'.join(changed))
                with self.assertRaises(ValueError):
                    check(export)


if __name__ == '__main__':
    unittest.main()
