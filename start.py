"""Odoo 19 shell entry point. Only for a new disposable test database."""
import csv
import json
from pathlib import Path


def counts():
    notes = {}
    with open("observations.jsonl", encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            message = row["note"]
            if message in notes:
                raise ValueError("Duplicate model result")
            try:
                reply = json.loads(row["output"]) if row["status"] == "stop" else {}
            except (TypeError, KeyError, ValueError):
                reply = {}
            value = reply.get("choice") if isinstance(reply,dict) else None
            notes[message] = int(value) if value in ("2","10") else None
    return notes


def decision(rule, prior, sku, scan, proposed, remaining):
    if rule == "matched" and prior:
        return ("recover" if prior == (sku, scan) and scan == proposed else "review-change", 0)
    if rule == "reference" and prior:
        return "skip", 0
    if not proposed:
        return "review-count", 0
    if remaining <= 0:
        return "closed", 0
    if rule == "matched":
        if sku != "BX-24":
            return "review-item", 0
        if proposed != scan or proposed > remaining:
            return "review-count", 0
    return "validate", min(proposed, remaining)


def setup(e, label):
    vendor = e["res.partner"].create({"name": "Carton fixture " + label})
    box, other = e["product.product"].create([
        {"name": label + " " + sku, "is_storable": True, "default_code": sku}
        for sku in ("BX-24","BX-42")])
    order = e["purchase.order"].create({
        "partner_id": vendor.id,
        "order_line": [(0, 0, {"product_id": box.id, "product_qty": 12, "price_unit": 1})]})
    order.button_confirm()
    return order.id, other.id


def post(order, receipt, quantity):
    transfer = order.picking_ids.filtered(lambda x: x.state not in ("done","cancel")).ensure_one()
    move = transfer.move_ids.ensure_one()
    if move.product_id != order.order_line.product_id or move.product_uom_qty < quantity:
        raise RuntimeError("Check purchase order and transfer")
    transfer.origin = order.name + " / " + receipt
    move.quantity = quantity
    move.picked = True
    action = transfer.button_validate()
    if isinstance(action,dict) and action.get("res_model") == "stock.backorder.confirmation":
        order.env["stock.backorder.confirmation"].with_context(action["context"]).process()
    if transfer.state != "done":
        raise RuntimeError("Receipt was not completed")
    return transfer.name


def completed(order):
    return order.picking_ids.filtered(lambda x: x.state == "done").sorted("id")


def saved(e, order_id, other_id):
    order = e["purchase.order"].browse(order_id)
    line = order.order_line.ensure_one()
    other = e["product.product"].browse(other_id)
    done = completed(order)
    active = order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
    return dict(order=order.name, received=line.qty_received, cartons=line.product_id.qty_available,
                other=other.qty_available, outstanding=sum(active.move_ids.mapped("product_uom_qty")),
                pending=len(active), pending_origin="|".join(active.mapped("origin")),
                completed=len(done), transfers="|".join(done.mapped("name")),
                sources="|".join(p.origin.split(" / ")[-1] for p in done),
                moves="|".join(str(p.move_ids.ensure_one().quantity) for p in done))


def run(root):
    # A dedicated role and database protect the operator against an accidental run on a working instance.
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    name, user, addr, listening = root.cr.fetchone()
    if (name not in ("emble_stock_46", "emble_stock_copy") or user != "emble_lab"
            or addr is not None or listening or root["purchase.order"].search_count([])):
        raise RuntimeError("Use an empty isolated local Odoo lab with TCP disabled")
    with open("events.csv", encoding="utf8", newline="") as f:
        events = list(csv.DictReader(f))
    model = counts()
    if set(model) != {r["message"] for r in events} or len(events) != 5:
        raise ValueError("Expected one result per distinct note and five events")
    data = []
    for source in ("scan", "model"):
        for rule in ("balance", "reference", "matched"):
            with root.registry.cursor() as cr:
                oid, other = setup(root(cr=cr), source+" "+rule)
            for event in events:
                ref = event["receipt"]
                scan = int(event["units"])
                proposed = scan if source == "scan" else model[event["message"]]
                with root.registry.cursor() as cr:
                    order = root(cr=cr)["purchase.order"].browse(oid)
                    line = order.order_line.ensure_one()
                    prior = completed(order).filtered(lambda p: p.origin == order.name+" / "+ref)
                    link = prior[:1].move_ids
                    previous = (link.product_id.default_code, link.quantity) if link else None
                    status, quantity = decision(rule, previous, event["sku"], scan, proposed,
                                                line.product_qty - line.qty_received)
                    transfer = post(order, ref, quantity) if quantity else ""
                    if status == "recover":
                        transfer = prior.ensure_one().name
                # Cursor exit committed the change. A new transaction reads the resulting records.
                with root.registry.cursor() as cr:
                    result = saved(root(cr=cr), oid, other)
                data.append(dict(source=source,rule=rule,step=event["step"],receipt=ref,
                                 proposal=proposed,action=status,applied=quantity,transfer=transfer,**result))
    with Path("record.csv").open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


if "env" in globals():
    run(env)
