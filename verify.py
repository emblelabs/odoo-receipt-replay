"""Offline comparison against the published six Odoo traces. Python 3.10+.

Run python3 verify.py [record.csv]. A match includes the early closures and
holds in the experiment. It does not certify the policies or query a database.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
EVENT_HASH = '3b85f8db5bc81acdf30878d56a9c695a8f0e45bdd607007b0523bedbcf23cdcf'
FIELDS = ('source rule step receipt proposal action applied transfer order received cartons '
          'other outstanding pending pending_origin completed transfers sources moves').split()
# Independent expectations: actions in order, event completing the order (if any).
RUNS = {
    ('scan', 'balance'):    ('validate validate closed closed closed', 2),
    ('model', 'balance'):   ('validate validate closed closed closed', 2),
    ('scan', 'reference'):  ('validate skip skip validate closed', 4),
    ('model', 'reference'): ('validate skip skip validate closed', 4),
    ('scan', 'matched'):    ('validate recover review-change review-item validate', 5),
    ('model', 'matched'):   ('validate recover review-change review-item review-count', None),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), 'Duplicate JSON key')
    return dict(pairs)


def inputs(folder=HERE):
    text = (folder / 'events.csv').read_text(encoding='utf-8')
    require(sha256(text.encode()).hexdigest() == EVENT_HASH, 'Changed five-event fixture')
    events = list(csv.DictReader(text.splitlines()))
    notes = list(dict.fromkeys(row['message'] for row in events))
    observed = {}
    for line in (folder / 'observations.jsonl').read_text(encoding='utf-8').splitlines():
        item = json.loads(line, object_pairs_hook=unique)
        require(isinstance(item, dict) and set(item) == {'note','status','output'}
                and item['status'] == 'stop' and item['note'] in notes
                and item['note'] not in observed and isinstance(item['output'], str),
                'Unexpected model observation')
        observed[item['note']] = json.loads(item['output'], object_pairs_hook=unique)
    expected = dict(zip(notes, [{'choice': v} for v in ('10','2','10','10')], strict=True))
    require(observed == expected, 'Model outputs differ from the four published replies')
    return events, [observed[e['message']]['choice'] for e in events]


def records(path):
    with path.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        require(reader.fieldnames == FIELDS, 'Unexpected columns')
        return list(reader)


def verify(rows, events, proposals):
    groups = {key: [] for key in RUNS}
    for row in rows:
        require(set(row) == set(FIELDS) and None not in row.values(), 'Malformed receipt row')
        key = row['source'], row['rule']
        require(key in groups, 'Unexpected run')
        groups[key].append(row)
    orders, transfers = set(), set()
    for (source, rule), (actions, end) in RUNS.items():
        group = groups[source, rule]
        name = source + '/' + rule
        require(len(group) == 5, name + ' needs five events')
        order = group[0]['order']
        require(re.fullmatch(r'[^|\s]+', order) and order not in orders, name + ' order')
        orders.add(order)
        ids = []
        for i, (row, event, action) in enumerate(zip(group, events, actions.split(), strict=True), 1):
            label = f'{name} event {i}'
            if action == 'validate':
                ticket = row['transfer']
                require(re.fullmatch(r'[^|\s]+', ticket) and ticket not in transfers, label + ' transfer')
                transfers.add(ticket)
                ids.append(ticket)
            closed = end is not None and i >= end
            total = 12 if closed else 10
            expected = dict(step=str(i), receipt=event['receipt'], order=order, action=action,
                            proposal=int(event['units'] if source == 'scan' else proposals[i-1]),
                            applied=10 if i == 1 else 2 if i == end else 0,
                            transfer=ids[-1] if action in ('validate','recover') else '',
                            received=total, cartons=total, other=0, outstanding=12-total,
                            pending=int(not closed), pending_origin='' if closed else order + ' / GRN-318',
                            completed=len(ids), transfers='|'.join(ids),
                            sources='GRN-318' + ('|' + events[end-1]['receipt'] if closed else ''))
            for key, value in expected.items():
                matches = (re.fullmatch(fr'{value}(?:\.0+)?', row[key])
                           if isinstance(value, int) else row[key] == value)
                require(matches, f'{label} {key} should be {value!r}')
            pattern = r'10(?:\.0+)?' + (r'\|2(?:\.0+)?' if closed else '')
            require(re.fullmatch(pattern, row['moves']), label + ' move quantities')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record', nargs='?', type=Path, default=HERE/'record.csv')
    try:
        verify(records(parser.parse_args().record), *inputs())
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print('All 30 snapshots match. Both balance runs closed on the retry, both reference runs '
          'on the wrong item. Matched scan closed on GRN-319. Matched model held two open.')
