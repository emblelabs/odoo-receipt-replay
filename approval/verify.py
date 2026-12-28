"""Cross-check recorded Odoo moves and connector approval records, offline."""
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = ("order", "fields", "revision")
# These are observed implementation choices, including the four premature posts.
HOLDS = {"order": set(), "fields": {"quantity", "reference"},
         "revision": {"quantity", "reference", "restored"}}


# Fixed column sets for this specific lab. Blank pending_origin is legitimate.
COLUMNS = {
    "history": "rule scenario edit note po transfer sku ref units revision",
    "attempts": "rule scenario approval attempt outcome order received cartons other outstanding pending pending_origin completed transfers sources moves",
    "decisions": "po approval checked_transfer checked_ref checked_units checked_version active_transfer active_ref active_units active_version outcome",
    "final": "po qty_received default_code stock receipt state origin demand quantity picked",
    "cases": "scenario edits expected_first expected_final",
}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        expected = COLUMNS[path.stem].split()
        check(reader.fieldnames == expected, path.stem+" fields")
        rows = list(reader)
        check(all(None not in r and None not in r.values() for r in rows), path.stem+" width")
        return rows


def check(condition, context):
    if not condition:
        raise ValueError(context)


def select(rows, **wanted):
    return [r for r in rows if all(r[k] == v for k, v in wanted.items())]


def verify(path=HERE):
    history, attempts, journal, final = [read(path / (name + ".csv"))
                                         for name in ("history", "attempts", "decisions", "final")]
    cases = read(HERE / "cases.csv")
    check([len(t) for t in (history, attempts, journal, final)] == [33, 40, 20, 33], "row counts")
    check([r["scenario"] for r in cases] == ["unchanged", "note", "quantity", "reference", "restored"], "cases")
    receipts = [r["receipt"] for r in final]
    check(all(re.fullmatch(r"WH/IN/[0-9]{5}", ref) and int(ref[-5:]) > 0
              for ref in receipts), "missing or malformed receipt ID")
    check(len(set(receipts)) == len(receipts), "duplicate receipt ID")
    seen, totals = set(), {}
    for rule in RULES:
        early = first = last = 0
        for case in cases:
            name = case["scenario"]
            states = select(history, rule=rule, scenario=name)
            check([r["edit"] for r in states] == ["approved"]+case["edits"].split("|"), name+" edits")
            initial, current = states[0], states[-1]
            po, transfer = initial["po"], initial["transfer"]
            check(re.fullmatch(r"P[0-9]{5}", po) and transfer and po not in seen, "order identity")
            seen.add(po)
            ref, units, rev = "GRN-319", 2, 1
            for row in states:
                edit = row["edit"]
                if edit in ("one", "two", "replace"):
                    rev += 1
                if edit == "replace":
                    ref = "GRN-321"
                if edit in ("one", "two"):
                    units = 1 if edit == "one" else 2
                check((row["po"], row["transfer"], row["sku"], row["ref"], row["units"],
                       row["revision"], row["note"]) == (po, transfer, "BX-24", ref, str(units),
                       str(rev), str(int(edit == "note"))), po+" draft")
            held = name in HOLDS[rule]
            expected = case["expected_first"]
            check(expected == ("hold" if rev > 1 else "post"), name+" first expectation")
            early += int(expected == "hold" and not held)
            keys = ["A", "B"] if held else ["A"]
            moves = select(attempts, order=po)
            check([(m["approval"], m["attempt"]) for m in moves] ==
                  [(a, n) for a in keys for n in ("1", "2")], po+" attempt order")
            for key in keys:
                outcome = "hold" if key == "A" and held else "post"
                saved = select(journal, po=po, approval=key)
                check(len(saved) == 1 and saved[0]["outcome"] == outcome, po+" journal")
                for prefix, draft in [("checked", initial if key == "A" else current), ("active", current)]:
                    for field in ["transfer", "ref", "units", "version"]:
                        check(saved[0][prefix+"_"+field] == draft["revision" if field=="version" else field],
                              po+" snapshot "+key)
                one, retry = select(moves, approval=key)
                check(one["outcome"] == outcome and retry["outcome"] == "recovered-"+outcome, po+" outcome")
                check(all(one[k] == retry[k] for k in one if k not in ("attempt", "outcome")), po+" retry")
                posted = outcome == "post"
                total = 10 + (units if posted else 0)
                check(one["rule"] == rule and one["scenario"] == name, po+" label")
                check([Decimal(one[k]) for k in ("received", "cartons", "other", "outstanding",
                      "pending", "completed")] == [total, total, 0, 12-total, int(total<12), 1+posted], po+" stock")
                check(one["sources"] == "GRN-318"+("|"+ref if posted else ""), po+" source")
                check(one["moves"] == "10.0"+("|"+str(units)+".0" if posted else ""), po+" quantities")
                check(one["pending_origin"] == (po+" / "+ref if total<12 else ""), po+" pending")
                if key == "A":
                    first += total
            last += total
            check(int(case["expected_final"]) == total, po+" final expectation")
            stock = select(final, po=po)
            done = select(stock, state="done")
            active = select(stock, state="assigned")
            check(len(done) == 2 and len(stock) == 2+int(total<12) and len(active) == int(total<12), po+" rows")
            # SQL rows can arrive in any order. Identify the approved transfer by its ID.
            by_id = {row["receipt"]: row for row in done}
            check(transfer in by_id, po+" transfer")
            done = [next(r for r in done if r["receipt"] != transfer), by_id[transfer]]
            for row in moves:
                check(row["transfers"].split("|") == [d["receipt"] for d in done][:int(row["completed"])],
                      po+" saved transfer IDs")
            for r in stock:
                check(r["default_code"]=="BX-24" and Decimal(r["stock"])==Decimal(r["qty_received"])==total,
                      po+" final order")
            for r, amount, label in zip(done+active, [10, units, 1], ["GRN-318", ref, ref]):
                check(r["origin"] == po+" / "+label and Decimal(r["quantity"]) == Decimal(r["demand"]) == amount
                      and r["picked"] == ("t" if r["state"] == "done" else "f"), po+" final move")
        totals[rule] = (early, first, last)
    return totals


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
    for rule, (early, first, last) in result.items():
        print(f"{rule}: {early} early posts, {first} received after A, {last} after review")
    print("Verified 15 orders, 20 decisions, 20 retries and 33 transfers.")
