"""Odoo 19 shell. Use replay.sh only. Two scripted connectors, two isolated orders."""
import csv
from datetime import datetime, date

FIRST = datetime(2027, 1, 8, 9)
LATER = datetime(2027, 1, 15, 9)
BUILD = date(2027, 1, 11)
QUIET = dict(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True,
             mail_notify_force_send=False, mail_activity_quick_update=True)


def require(ok):
    if not ok:
        raise RuntimeError("Unexpected sandbox or record. Use a fresh local replay.")


def save(db):
    db.flush_all()
    db.cr.commit()
    db.invalidate_all()


def setup(db, mode):
    vendor = db['res.partner'].create({'name': 'Fixture ' + mode})
    item = db['product.product'].create({'name': 'Carton ' + mode,
                                        'default_code': 'BX-24', 'is_storable': True})
    order = db['purchase.order'].create({
        'partner_id': vendor.id, 'date_order': datetime(2027,1,4,9),
        'order_line': [(0,0,dict(product_id=item.id, product_qty=n,
                                 date_planned=FIRST, price_unit=1)) for n in (8,2,2)]})
    order.button_confirm()
    db.cr.execute("INSERT INTO build_plan VALUES (%s,%s,%s,%s,10,0,0)",(order.id, mode, FIRST.date(), BUILD))
    save(db)
    return order.id


def transition(mode, seen, applied, action, rev, quantities, offers):
    if min(quantities) < 0 or sum(quantities)!=12 or quantities[0] not in (8,10):
        return 'review-quantity'
    if rev in offers and offers[rev] != quantities:
        return 'review-conflict'
    if action == 'approve' and rev not in offers:
        return 'unknown-offer'
    if mode == 'version':
        if rev < seen:
            return 'block-stale'
        if rev == applied or (action=='offer' and rev == seen):
            return 'duplicate'
    return 'write' if action=='approve' else 'review'


def run(db, mode, order_id, event):
    step, action, rev, early, late = event
    db.cr.execute('SELECT latest, applied FROM build_plan WHERE po=%s FOR UPDATE',(order_id,))
    seen, applied = db.cr.fetchone()
    db.cr.execute('SELECT revision, early, late FROM offers WHERE po=%s',(order_id,))
    offers = {v:(a,b) for v,a,b in db.cr.fetchall()}
    result = transition(mode,seen,applied,action,rev,(early,late),offers)
    order = db['purchase.order'].browse(order_id)
    def pending():
        return order.activity_ids.filtered(lambda a: a.summary == 'Review supplier dates')
    if result == 'review':
        db.cr.execute("INSERT INTO offers VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                      (order_id,rev,early,late))
        seen = max(seen,rev)
        # Reuse the purchasing review task when a new version arrives.
        values = dict(note='Revision %d. January 11 build needs %d more.'%(rev,max(0,10-early)))
        if pending():
            pending().write(values)
        else:
            order.activity_schedule('mail.mail_activity_data_todo', summary='Review supplier dates',
                                    user_id=db.uid, date_deadline=date(2027,1,7), **values)
    elif result == 'write':
        applied = rev
        pending().unlink()
        boundary = 0
        for line in order.order_line.sorted('id'):
            boundary += int(line.product_qty)
            line.date_planned = FIRST if boundary <= early else LATER
    db.cr.execute("UPDATE build_plan SET latest=%s,applied=%s WHERE po=%s",(seen,applied,order_id))
    save(db)
    # Query committed rows afresh. A requested date alone is not a supplier commitment.
    db.cr.execute("""
    SELECT p.latest,p.applied, SUM(l.product_qty) FILTER (WHERE l.date_planned::date<=p.needed),
        SUM(l.product_qty), SUM(l.qty_received), SUM(l.product_qty) FILTER (WHERE l.date_planned::date>p.requested)
      FROM build_plan p JOIN purchase_order_line l ON p.po=l.order_id
      WHERE p.po=%s GROUP BY p.po""",(order_id,))
    latest, used, ontime, total, received, after = db.cr.fetchone()
    require(total==12 and received==0)
    row = (mode, order.name, step, action, rev, result, latest, used or '', int(ontime),
           max(0,10-int(ontime)) if used else '', int(after or 0) if used else '',
           len(pending()), int(received))
    return row


def replay(db):
    db.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(db.cr.fetchone()==('emble_revisions','emble_lab',None,''))
    require(not db['purchase.order'].search_count([]))
    db.cr.execute("""CREATE TABLE build_plan(po integer PRIMARY KEY REFERENCES purchase_order,
        policy text UNIQUE, requested date, needed date, demand integer, latest integer, applied integer);
        CREATE TABLE offers(po integer REFERENCES purchase_order,revision integer,
        early integer,late integer,PRIMARY KEY(po,revision))""")
    with open('events.csv', newline='') as src:
        inputs=[(int(r['step']),r['action'],int(r['revision']),int(r['jan08']),int(r['jan15']))
                for r in csv.DictReader(src)]
    require([r[0] for r in inputs]==list(range(1,10)) and
            all(r[1] in ('offer','approve') and r[2]>0 for r in inputs))
    with open('trace.csv','w', newline='') as dest:
        writer=csv.writer(dest, lineterminator='\n')
        writer.writerow('policy,order,step,event,revision,result,latest,approved,po_by_build,short,late,tasks,received'.split(','))
        for mode in ('order','version'):
            po=setup(db,mode)
            for event in inputs:
                writer.writerow(run(db,mode,po,event))
    require(not db['mail.mail'].search_count([]))


replay(env(context={**env.context, **QUIET}))
