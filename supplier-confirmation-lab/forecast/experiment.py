"""Run only from the opt-in, socket-only Odoo 19 sandbox in ../run.sh."""
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def scenario(db):
    db.cr.execute("SELECT current_database(),current_user,inet_server_addr(),current_setting('listen_addresses')")
    require(db.cr.fetchone() == ('emble_inbox','emble_lab',None,''), 'Local lab only')
    original = db['purchase.order'].search([])
    require(len(original) == 1 and original.name == 'P00001' and original.state == 'purchase',
            'Run the buyer scenario first')
    accepted = original.order_line.sorted('id')
    require([(line.product_qty, line.price_unit, line.date_planned.date().isoformat()) for line in accepted] ==
            [(8, 10.5, '2027-01-08'), (2, 10.5, '2027-01-08'), (2, 10.5, '2027-01-15')],
            'Unexpected approved split')
    require(not db['mrp.production'].search_count([]), 'Expected empty manufacturing queue')

    # Move the dates of a separate copy into the future. Odoo calculates historical
    # cutoffs from completed moves. Relative dates keep all snapshots forward-looking.
    anchor = datetime.now(timezone.utc).replace(tzinfo=None, hour=9, minute=0, second=0, microsecond=0)
    def day(offset):
        return anchor + timedelta(days=offset)

    component = db['product.product'].create(dict(name='Fictional component', is_storable=True))
    output = db['product.product'].create(dict(name='Fictional assembly', is_storable=True))
    bom = db['mrp.bom'].create(dict(product_tmpl_id=output.product_tmpl_id.id, product_qty=1,
        bom_line_ids=[(0, 0, dict(product_id=component.id, product_qty=1))]))
    order = db['purchase.order'].create(dict(partner_id=original.partner_id.id, date_order=day(3),
        order_line=[(0, 0, dict(product_id=component.id, product_qty=l.product_qty,
                                price_unit=l.price_unit, date_planned=day(7))) for l in accepted]))
    order.button_confirm()
    lines = order.order_line.sorted('id')
    require(len(lines) == 3 and all(len(l.move_ids) == 1 for l in lines), 'Unexpected move split')
    warehouse = order.picking_type_id.warehouse_id

    def build(units, offset):
        mo = db['mrp.production'].create(dict(bom_id=bom.id, product_id=output.id,
            product_qty=units, date_start=day(offset)))
        mo.action_confirm()
        require(mo.state == 'confirmed' and len(mo.move_raw_ids) == 1
                and mo.move_raw_ids.product_id == component and mo.move_raw_ids.product_uom_qty == units,
                'Expected one component per assembly')
        return mo

    rows = []
    def capture(phase, cutoff=10):
        db.flush_all()
        db.invalidate_all()
        through = day(cutoff).replace(hour=23, minute=59, second=59)
        moves = lines.move_ids
        require(all(m.state in ('assigned','confirmed','waiting','partially_available')
                    for m in moves), 'Expected open incoming moves')
        product = component.with_context(warehouse_id=warehouse.id, to_date=through)
        due = sum(l.product_qty for l in lines if l.date_planned <= through)
        deadline = sum(m.product_uom_qty for m in moves if m.date_deadline <= through)
        scheduled = sum(m.product_uom_qty for m in moves if m.date <= through)
        count = db['mrp.production'].search_count([('state', '=', 'confirmed')])
        outgoing = product.outgoing_qty
        on_hand = product.qty_available
        values = [cutoff, count, on_hand, due, deadline, scheduled, product.incoming_qty,
                  outgoing, product.virtual_available, max(0, outgoing - on_hand - due)]
        require(all(n == int(n) for n in values), 'Whole components only')
        rows.append([phase, *map(int, values)])

    build(10, 10)
    capture('requested')
    # Transfer the approved split to the copy using relative days.
    for source, target in zip(accepted, lines):
        revised = day(7 + (source.date_planned - accepted[0].date_planned).days)
        if target.date_planned != revised:
            target.date_planned = revised
    capture('split_approved')
    build(2, 9)
    capture('earlier_commitment')
    # Deliberate planning intervention. Odoo did not take this step automatically.
    late = lines[-1].move_ids
    require(late.date_deadline == day(14) and late.date == day(7), 'Review the late stock move')
    late.date = late.date_deadline
    capture('schedule_aligned')
    capture('later_cutoff', 14)
    require(not db['mail.mail'].search_count([]), 'Unexpected outbound mail')
    require(not any(lines.mapped('qty_received')), 'No deliveries expected')
    return rows


def test_forecast(db):
    try:
        rows = scenario(db)
    finally:
        db.cr.rollback()
        db.invalidate_all()
    require(db['purchase.order'].search_count([]) == 1 and not db['mrp.production'].search_count([]),
            'Expected rollback to the original purchase order')
    with Path('forecast.csv').open('x', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow('phase,cutoff_day,builds,on_hand,po_due,move_deadline,scheduled,incoming,demand,forecast,promise_short'.split(','))
        writer.writerows(rows)


test_forecast(env(context={**env.context, 'tracking_disable':True, 'mail_create_nolog':True,
                           'mail_create_nosubscribe':True, 'mail_notify_force_send':False}))
