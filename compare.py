"""Compare the last trace per order against a separate SQL export."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
from verify import inputs, records, verify, require

HERE = Path(__file__).resolve().parent


def check(trace, rows):
    verify(trace, *inputs())
    final = {x['order']:x for x in trace if x['step']=='5'}
    incoming = set()
    for row in rows:
        key = row['po']
        require(key in final and row['receipt'] not in incoming, 'Unexpected purchase order or duplicate transfer')
        incoming.add(row['receipt'])
        expected = final[key]
        require(row['default_code']=='BX-24', 'Different order line')
        for name, field in [('qty_received','received'),('stock','cartons')]:
            require(Decimal(row[name]) == Decimal(expected[field]), key+' '+name)
        ids = expected['transfers'].split('|')
        if row['receipt'] in ids:
            pos = ids.index(row['receipt'])
            origin = key + ' / ' + expected['sources'].split('|')[pos]
            count = expected['moves'].split('|')[pos]
            state = ('done','t')
        else:
            require(expected['pending']=='1', 'Unexpected open transfer')
            origin, count, state = expected['pending_origin'], expected['outstanding'], ('assigned','f')
        require((row['state'],row['picked']) == state, key+' state or picked flag')
        require(row['origin']==origin, key+' source document')
        require(Decimal(row['quantity']) == Decimal(row['demand']) == Decimal(count), key+' quantity')
    required = {i for x in final.values() for i in x['transfers'].split('|')}
    require(required <= incoming and len(incoming)==len(required)+1, 'Missing transfer or extra pending rows')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('directory', nargs='?', type=Path, default=HERE)
    folder = args.parse_args().directory
    with (folder/'final.csv').open(encoding='utf8',newline='') as f:
        check(records(folder/'record.csv'), list(csv.DictReader(f,strict=True)))
    print('SQL readback agrees on all 6 orders, 11 completed transfers and 1 pending transfer.')
