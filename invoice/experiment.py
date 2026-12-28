"""Fictional draft invoices and connector routing. Run only via replay.sh."""
import csv
import hashlib
from pathlib import Path

QUIET = dict(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True,
             mail_notify_force_send=False, mail_activity_quick_update=True, no_reset_password=True)
REVIEW = "Route receipt discrepancies"


def require(value):
    if not value:
        raise ValueError("Wrong fixture or unexpected Odoo state. Start a new isolated replay.")


def fixture():
    with open("events.csv", encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    # Scripted receiving decision for this exercise. Keep the first ten after
    # recount, disregard the retry and decline the later proposed correction.
    require([r["step"] for r in rows] == list("12345"))
    return {r["receipt"]: (r["sku"], int(r["units"])) for r in (rows[0], rows[3], rows[4])}


def setup(db):
    db.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(db.cr.fetchone() == ("emble_stock_copy", "emble_lab", None, ""))
    orders = db["purchase.order"].search([]).sorted("id")
    require(len(orders) == 6 and not db["account.move"].search_count([]))
    require({o.partner_id.name for o in orders} == {
        f"Carton fixture {s} {r}" for s in ("scan", "model") for r in ("balance", "reference", "matched")})
    role = db["res.groups"].create(dict(name=REVIEW))
    for who in ("clerk", "reviewer", "purchasing"):
        groups = [db.ref("base.group_user").id]
        if who == "reviewer":
            groups.append(role.id)
        if who == "purchasing":
            groups.append(db.ref("account.group_account_invoice").id)
        db["res.users"].create(dict(name="Lab " + who, login=who, group_ids=[(6, 0, groups)]))
    ids = []
    for order in orders:
        line = order.order_line.ensure_one()
        require(order.state == "purchase" and line.product_qty == 12 and line.product_id.default_code == "BX-24")
        # The supplier's first draft asks for 11. Save its fingerprint before
        # changing the claim to 12, independently of the amount received.
        bill = db["account.move"].create(dict(order._prepare_invoice(), ref="LAB-" + order.name,
            invoice_line_ids=[(0, 0, dict(line._prepare_account_move_line(), quantity=11))]))
        ids.append(bill.id)
    db.cr.execute("""CREATE TABLE routing_log (
        attempt integer, draft integer REFERENCES account_move(id), actor integer REFERENCES res_users(id),
        permitted boolean, presented text, current_version text, outcome text, tasks integer,
        PRIMARY KEY(draft,attempt))""")
    return ids, role.id


def evidence(bill, scans):
    line = bill.invoice_line_ids.ensure_one()
    po = line.purchase_line_id.ensure_one()
    require(bill.state == "draft" and bill.move_type == "in_invoice")
    require(po.order_id.partner_id == bill.partner_id and po.product_id == line.product_id)
    require(line.product_uom_id == po.product_uom_id)
    sku = po.product_id.default_code
    parts = [po.order_id.name, bill.ref, sku, po.product_qty, po.qty_received, line.quantity]
    issue = "quantity gap" if not po.product_qty == po.qty_received == line.quantity else ""
    refs = set()
    moves = po.order_id.picking_ids.filtered(lambda p: p.state == "done").sorted("id")
    for pick in moves:
        move = pick.move_ids.ensure_one()
        require(move.purchase_line_id == po and move.product_id == po.product_id)
        order, ref = pick.origin.split(" / ")
        require(order == po.order_id.name and ref in scans)
        item, units = scans[ref]
        parts.extend([pick.name, ref, move.quantity, item, units])
        if ref in refs:
            issue = "repeated receipt"
        elif item != sku:
            issue = "wrong item"
        elif units != move.quantity:
            issue = "count changed"
        refs.add(ref)
    require(len(refs) and sum(p.move_ids.quantity for p in moves) == po.qty_received)
    token = hashlib.sha256("|".join(map(str, parts)).encode("ascii")).hexdigest()
    return token, issue


def user(db, login):
    return db["res.users"].search([("login", "=", login)]).ensure_one()


def route(db, draft, scans, role_id, attempt, actor, presented):
    # The connector runs as the fixture service. Actor identities are scripted.
    # Membership comes from Odoo. This is not Odoo's payment or approval policy.
    bill = db["account.move"].browse(draft)
    version, reason = evidence(bill, scans)
    allowed = role_id in actor.all_group_ids.ids
    domain = [("res_model", "=", "account.move"), ("res_id", "=", draft)]
    tasks = db["mail.activity"]
    if not allowed:
        result = "wrong role"
    elif version != presented:
        result = "outdated"
    elif not reason:
        result = "no exception"
    elif tasks.search_count(domain + [("summary", "=", reason), ("user_id", "=", user(db, "purchasing").id),
                                      ("note", "like", version)]):
        result = "already routed"
    else:
        tasks.create(dict(res_model_id=db["ir.model"]._get_id("account.move"), res_id=draft,
            activity_type_id=db.ref("mail.mail_activity_data_todo").id,
            summary=reason, note=version, user_id=user(db, "purchasing").id))
        result = "routed"
    db.cr.execute("INSERT INTO routing_log VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                  (attempt, draft, actor.id, allowed, presented, version, result, tasks.search_count(domain)))


def run(root):
    def connect(cr):
        return root(cr=cr, context={**root.context, **QUIET})

    scans = fixture()
    with root.registry.cursor() as cr:
        ids, role = setup(connect(cr))
    with root.registry.cursor() as cr:
        db = connect(cr)
        bills = db["account.move"].browse(ids)
        old = {b.id: evidence(b, scans)[0] for b in bills}
        bills.invoice_line_ids.write({"quantity": 12})
    with root.registry.cursor() as cr:
        db = connect(cr)
        new = {b.id: evidence(b, scans)[0] for b in db["account.move"].browse(ids)}
        require(all(new[i] != old[i] for i in ids))
    for step, (who, tokens) in enumerate([("clerk", new), ("reviewer", old),
                                           ("reviewer", new), ("reviewer", new)], 1):
        for draft in ids:
            with root.registry.cursor() as cr:
                db = connect(cr)
                route(db, draft, scans, role, step, user(db, who), tokens[draft])
    with root.registry.cursor() as cr:
        db = connect(cr)
        owner = user(db, "purchasing")
        tasks = db["mail.activity"].with_user(owner).search([("res_model", "=", "account.move")])
        require(len(tasks) == 5 and all(t.user_id.id == owner.id for t in tasks))
        readable = db["account.move"].with_user(owner).browse(tasks.mapped("res_id")).read(["ref", "state"])
        require(len(readable) == 5 and all(row["state"] == "draft" for row in readable))
        require(not db["mail.mail"].search_count([]))
        for key in ("drafts", "attempts"):
            cr.execute(Path(key + ".sql").read_text())
            with open(key + ".csv", "x", newline="", encoding="utf8") as f:
                out = csv.writer(f, lineterminator="\n")
                out.writerow([c[0] for c in cr.description])
                out.writerows(cr.fetchall())


if "env" in globals():
    run(env)
