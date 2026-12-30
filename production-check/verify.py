"""Match offline presets to the five recorded Odoo snapshots. Python 3, standard library."""
from pathlib import Path
import csv
import hashlib
import json
import re


def main():
    directory = Path(__file__).resolve().parent
    file = directory / 'emble-odoo-production-check.html'
    source = directory.parent / 'supplier-confirmation-lab/forecast/forecast.csv'
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != '871b0733f4cb4a7144b0efe83c3782bfe82c4ba4fad6657f02f18bc666700c66':
        raise SystemExit('Forecast changed. Compare with the five original snapshots first.')
    copies = re.findall(r'<script id="snapshots" type="application/json">(.*?)</script>', file.read_text(encoding='utf8'))
    if len(copies) != 1:
        raise SystemExit('Expected exactly one group of snapshots')
    presets = json.loads(copies[0])
    rows = list(csv.DictReader(raw.decode('ascii').splitlines()))
    if len(rows) != 5 or len(presets) != len(rows):
        raise SystemExit('Expected five complete snapshots')
    for values, row in zip(presets, rows):
        expected = [int(row[name]) for name in ('on_hand', 'incoming', 'po_due', 'demand')]
        if values != expected:
            raise SystemExit('Inputs differ at ' + row['phase'])
        stock, incoming, promised, required = values
        if stock + incoming - required != int(row['forecast']):
            raise SystemExit('Scheduled balance differs at ' + row['phase'])
        if max(0, required - stock - promised) != int(row['promise_short']):
            raise SystemExit('Shortage differs at ' + row['phase'])
    print('Five presets match the source inputs, scheduled balances and calculated shortages.')


if __name__ == '__main__':
    main()
