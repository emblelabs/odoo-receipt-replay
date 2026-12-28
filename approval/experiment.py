"""Disposable Odoo 19 shell exercise. See protocol.md and replay.sh before use."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from start import counts, post, saved, setup


def rows(name):
    with open(name, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def write(name, records):
    with open(name, "x", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def draft(order):
    return order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")).ensure_one()


def read(order):
    transfer = draft(order)
    move = transfer.move_ids.ensure_one()
    order.env.cr.execute("SELECT revision FROM lab_state WHERE po=%s", [order.name])
    revision, = order.env.cr.fetchone()
    ref = transfer.origin.removeprefix(order.name + " / ")
    return dict(po=order.name, transfer=transfer.name, sku=move.product_id.default_code,
                ref=ref, units=int(move.quantity), revision=revision)


def edit(order, change):
    transfer = draft(order)
    if change == "note":
        transfer.note = "Blue wrap on the cartons."
    elif change == "replace":
        transfer.origin = order.name + " / GRN-321"
    elif change in ("one", "two"):
        transfer.move_ids.ensure_one().quantity = 1 if change == "one" else 2
    else:
        raise ValueError(change)
    if change != "note":
        order.env.cr.execute("UPDATE lab_state SET revision=revision+1 WHERE po=%s", [order.name])


def approve(order, key):
    order.env.cr.execute(
        "INSERT INTO lab_approval(po, approval, reviewed) VALUES (%s,%s,%s)",
        [order.name, key, json.dumps(read(order))])


def apply(order, key, rule):
    # The connector journal and stock move share one transaction.
    cr = order.env.cr
    cr.execute("""SELECT reviewed, outcome FROM lab_approval
                  WHERE po=%s AND approval=%s FOR UPDATE""", [order.name, key])
    reviewed, result = cr.fetchone()
    if result:
        return "recovered-" + result
    current = read(order)
    required = ["po"]
    if rule in ("fields", "revision"):
        required.extend(["transfer", "sku", "ref", "units"])
    if rule == "revision":
        required.append("revision")
    result = "hold"
    if all(current[k] == reviewed[k] for k in required):
        if post(order, current["ref"], current["units"]) != current["transfer"]:
            raise RuntimeError("Unexpected receipt")
        result = "post"
    cr.execute("""UPDATE lab_approval SET compared=%s, outcome=%s
                  WHERE po=%s AND approval=%s""",
               [json.dumps(current), result, order.name, key])
    return result


def run(root):
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    if (root.cr.fetchone() != ("emble_approval", "emble_lab", None, "")
            or root["purchase.order"].search_count([])):
        raise RuntimeError("Use a fresh private database made with approval/replay.sh")
    event = rows("events.csv")[-1]
    scan = int(event["units"])
    if (event["receipt"], event["sku"], scan, counts()[event["message"]]) != ("GRN-319", "BX-24", 2, 10):
        raise ValueError("Expected the original count disagreement")
    with root.registry.cursor() as cr:
        cr.execute("CREATE TABLE lab_state(po text PRIMARY KEY, revision int NOT NULL)")
        cr.execute("""CREATE TABLE lab_approval(
            po text REFERENCES lab_state, approval text, reviewed jsonb NOT NULL,
            compared jsonb, outcome text, PRIMARY KEY(po,approval))""")
    changes, attempts = [], []
    for rule in ("order", "fields", "revision"):
        for case in rows("cases.csv"):
            name = case["scenario"]
            with root.registry.cursor() as cr:
                oid, other = setup(root(cr=cr), rule+" "+name)
            def load_order(cursor):
                return root(cr=cursor)["purchase.order"].browse(oid)
            with root.registry.cursor() as cr:
                order = load_order(cr)
                post(order, "GRN-318", 10)
                transfer = draft(order)
                transfer.origin = order.name + " / " + event["receipt"]
                transfer.move_ids.ensure_one().quantity = scan
                cr.execute("INSERT INTO lab_state VALUES (%s, 1)", [order.name])
                approve(order, "A")
            for change in ["approved"] + case["edits"].split("|"):
                if change not in ("approved", "none"):
                    with root.registry.cursor() as cr:
                        edit(load_order(cr), change)
                with root.registry.cursor() as cr:
                    order = load_order(cr)
                    changes.append(dict(rule=rule, scenario=name, edit=change,
                                        note=int(bool(draft(order).note)), **read(order)))
            for key in ("A", "B"):
                if key == "B":
                    with root.registry.cursor() as cr:
                        approve(load_order(cr), key)
                for number in (1, 2):
                    with root.registry.cursor() as cr:
                        result = apply(load_order(cr), key, rule)
                    # Replay even after a hold. No action depends on the first response.
                    with root.registry.cursor() as cr:
                        state = saved(root(cr=cr), oid, other)
                        attempts.append(dict(rule=rule, scenario=name, approval=key,
                                             attempt=number, outcome=result, **state))
                if result == "recovered-post":
                    break
    write("history.csv", changes)
    write("attempts.csv", attempts)


if "env" in globals():
    run(env)
