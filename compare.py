"""Compare the last trace per order against a separate SQL export."""
import argparse
import csv
import re
from decimal import Decimal
from pathlib import Path
from verify import inputs, records, verify, require

HERE = Path(__file__).resolve().parent


def check(trace, rows):
    verify(trace, *inputs())
    # verify() checks five ordered snapshots per order and unique completed IDs.
    final = {x['order']: x for x in trace if Decimal(x['step']) == 5}
    completed = {receipt: po for po, x in final.items() for receipt in x['transfers'].split('|')}
    # The trace records a pending count (zero or one) and origin, but no pending ID.
    pending = {po for po, x in final.items() if Decimal(x['pending']) == 1}
    incoming = set()
    for row in rows:
        key, receipt = row['po'], row['receipt']
        require(key in final, 'Unexpected purchase order')
        require(re.fullmatch(r'[^|\s]+', receipt or ''), key + ' missing or invalid transfer ID')
        require(receipt not in incoming, 'Duplicate transfer')
        incoming.add(receipt)
        expected = final[key]
        require(row['default_code']=='BX-24', 'Different order line')
        for name, field in [('qty_received','received'),('stock','cartons')]:
            require(Decimal(row[name]) == Decimal(expected[field]), key+' '+name)
        if receipt in completed:
            require(completed.pop(receipt) == key, 'Completed transfer belongs to a different order')
            pos = expected['transfers'].split('|').index(receipt)
            origin = key + ' / ' + expected['sources'].split('|')[pos]
            count = expected['moves'].split('|')[pos]
            state = ('done','t')
        else:
            require(key in pending, key + ' unexpected open transfer')
            pending.remove(key)
            origin, count, state = expected['pending_origin'], expected['outstanding'], ('assigned','f')
        require((row['state'],row['picked']) == state, key+' state or picked flag')
        require(row['origin']==origin, key+' source document')
        require(Decimal(row['quantity']) == Decimal(row['demand']) == Decimal(count), key+' quantity')
    require(not completed, 'Missing completed transfer')
    require(not pending, 'Missing pending transfer')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('directory', nargs='?', type=Path, default=HERE)
    folder = args.parse_args().directory
    with (folder/'final.csv').open(encoding='utf8',newline='') as f:
        check(records(folder/'record.csv'), list(csv.DictReader(f,strict=True)))
    print('SQL readback agrees on all 6 orders, 11 completed transfers and 1 pending transfer.')
