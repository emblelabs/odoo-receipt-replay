"""Read saved evidence without Odoo. Run with Python 3.10+. No online dependencies."""
from pathlib import Path
from csv import DictReader
import sys


def read(folder, name):
    with (Path(folder)/name).open(newline='',encoding='utf-8') as f:
        return list(DictReader(f))


def need(ok, field):
    if not ok:
        raise ValueError(f'Check {field}')


def verify(events, trace, final):
    need(len(events)==9 and len(trace)==18 and len(final)==6, 'row counts')
    need(len({r['line'] for r in final})==6 and len({r['move'] for r in final})==6, 'line and move IDs')
    need(len({r['po'] for r in final})==2,'purchase orders')
    expected = [('offer',1),('offer',2),('offer',1),('approve',1),('approve',2),
                ('offer',1),('approve',1),('offer',2),('approve',2)]
    for i, (event, (action, rev)) in enumerate(zip(events, expected),1):
        need(event == dict(step=str(i), action=action, revision=str(rev), jan08=str(6+2*rev),
                           jan15=str(6-2*rev)), f'event {i}')
    counts=[]
    for mode in ('order','version'):
        rows=[r for r in trace if r['policy']==mode]
        lines=[r for r in final if r['policy']==mode]
        need(len(rows)==9 and len(lines)==3,mode)
        po=lines[0]['po']
        need(po and all(r['po']==po for r in lines),mode+' ID')
        actions = ('review review review write write review write review write' if mode=='order'
                   else 'review review block-stale block-stale write block-stale block-stale duplicate duplicate')
        plan, task = '', '0'
        stale = 0
        for row, event, decision in zip(rows,events,actions.split()):
            rev = event['revision']
            if decision=='review':
                task='1'
            if decision=='write':
                task='0'
                plan=rev
                stale+=int(rev=='1')
            quantity, short, late={'':('12','',''),'1':('8','2','4'),'2':('10','0','2')}[plan]
            fields = {'policy':mode,'order':po,'step':event['step'],'event':event['action'],
                      'revision':rev,'result':decision,'latest':'1' if event['step']=='1' else '2',
                      'approved':plan,'po_by_build':quantity,'short':short,'late':late,'tasks':task,'received':'0'}
            need(row==fields, mode+' step '+event['step'])
        for row in lines:
            need(row['requested']=='2027-01-08' and row['needed']=='2027-01-11' and
                 row['demand']=='10' and row['latest']==row['applied']=='2','plan')
            need(int(row['line'])>0 and int(row['move'])>0 and row['move_units']==row['units'] and
                 row['move_state']=='assigned' and row['promised']==row['deadline'] and
                 row['review_tasks']==row['received']=='0','stock movements')
        need(sorted((r['promised'],int(r['units'])) for r in lines)==
             [('2027-01-08',2),('2027-01-08',8),('2027-01-15',2)],'dates and quantities')
        counts.append((mode,actions.count('write'),stale))
    return counts


if __name__=='__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
    for mode,writes,stale in verify(*(read(folder,n+'.csv') for n in ('events','trace','final'))):
        print(f'{mode}: {writes} schedule writes, {stale} obsolete approvals applied. Final plan 10 + 2. Received 0.')
