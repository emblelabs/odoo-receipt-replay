"""Check one supplier's fictional receipt export against the five approval cases. Offline."""
import argparse
import csv
from io import StringIO
from pathlib import Path
import re
import sys

HEADERS = {
    "history": "rule scenario edit note po transfer sku ref units revision",
    "attempts": ("rule scenario approval attempt outcome order received cartons other outstanding "
                 "pending pending_origin completed transfers sources moves"),
    "decisions": ("po approval checked_transfer checked_ref checked_units checked_version "
                  "active_transfer active_ref active_units active_version outcome"),
    "final": "po qty_received default_code stock receipt state origin demand quantity picked",
}
# The buyer's fixed cases. No expected outcomes are loaded from the supplier folder.
EDITS = {
    "unchanged": ("none",), "note": ("note",), "quantity": ("one",),
    "reference": ("replace",), "restored": ("one", "two"),
}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}")


class Unverified(Exception):
    """Only pass fixed messages to this exception. Never echo supplied fields."""


def need(condition, message):
    if not condition:
        raise Unverified(message)


def read(folder, name):
    path = folder / (name + ".csv")
    need(not path.is_symlink() and path.is_file(), name + " file missing or invalid")
    with path.open("rb") as stream:
        data = stream.read(65537)
    need(len(data) <= 65536, name + " file too large")
    lines = csv.reader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    fields = HEADERS[name].split()
    need(next(lines, None) == fields, name + " header")
    rows = []
    for values in lines:
        need(len(values) == len(fields), name + " row width")
        rows.append(dict(zip(fields, values)))
    return rows


def group(rows, key):
    result = {}
    for row in rows:
        result.setdefault(row[key], []).append(row)
    return result


def quantity(value, expected):
    return re.fullmatch(str(expected) + r"(?:\.0+)?", value) is not None


def draft(history, case):
    """Verify each material edit, including the intermediate value in the restored case."""
    need([r["edit"] for r in history] == ["approved", *EDITS[case]], "edit history")
    transfer = history[0]["transfer"]
    need(IDENTIFIER.fullmatch(transfer), "reviewed transfer ID")
    ref, units, revision = "GRN-319", 2, 1
    for row in history:
        edit = row["edit"]
        if edit in ("one", "two", "replace"):
            revision += 1
        if edit == "replace":
            ref = "GRN-321"
        if edit in ("one", "two"):
            units = 1 if edit == "one" else 2
        need(row["transfer"] == transfer and row["sku"] == "BX-24" and row["ref"] == ref
             and row["units"] == str(units) and row["revision"] == str(revision)
             and row["note"] == str(int(edit == "note")), "draft fields or revision")
    return transfer, ref, units, revision


def journal(row, prefix, snapshot):
    for field in ("transfer", "ref", "units", "version"):
        source = "revision" if field == "version" else field
        need(row[prefix + "_" + field] == snapshot[source], prefix + " approval snapshot")


def stock(rows, po, transfer, ref, units):
    """Join by receipt ID and source instead of the order of the SQL rows."""
    original = [r for r in rows if r["origin"] == po + " / GRN-318"]
    need(len(original) == 1, "original delivery")
    first = original[0]["receipt"]
    need(first != transfer and len(rows) == 2 + (units == 1), "stock transfer count")
    need(any(r["receipt"] == transfer for r in rows), "approved transfer missing")
    for row in rows:
        receipt = row["receipt"]
        pending = receipt not in (first, transfer)
        amount = 10 if receipt == first else (1 if pending else units)
        need(row["origin"] == po + " / " + ("GRN-318" if receipt == first else ref),
             "stock source")
        need(row["state"] == ("assigned" if pending else "done")
             and row["picked"] == ("f" if pending else "t"), "stock state")
        need(row["default_code"] == "BX-24" and quantity(row["stock"], 10 + units)
             and quantity(row["qty_received"], 10 + units)
             and quantity(row["demand"], amount) and quantity(row["quantity"], amount),
             "stock item or quantity")
    return first


def movement(row, posted, po, first, transfer, ref, units):
    total = 10 + (units if posted else 0)
    need(quantity(row["received"], total) and quantity(row["cartons"], total)
         and quantity(row["other"], 0) and quantity(row["outstanding"], 12 - total),
         "stock after decision")
    need(row["completed"] == ("2" if posted else "1")
         and row["pending"] == str(int(total < 12))
         and row["pending_origin"] == (po + " / " + ref if total < 12 else ""),
         "backorder after decision")
    need(row["transfers"] == first + ("|" + transfer if posted else "")
         and row["sources"] == "GRN-318" + ("|" + ref if posted else ""), "posted receipts")
    moves = row["moves"].split("|")
    need(len(moves) == 1 + posted and quantity(moves[0], 10)
         and (not posted or quantity(moves[1], units)), "posted quantities")


def evaluate(case, po, history, attempts, decisions, final):
    transfer, ref, units, revision = draft(history, case)
    first = stock(final, po, transfer, ref, units)
    # Accept complete evidence of a policy miss. A missing retry is inconclusive.
    need(attempts and attempts[0]["outcome"] in ("hold", "post"), "first decision")
    held = attempts[0]["outcome"] == "hold"
    keys = ["A", "B"] if held else ["A"]
    need([(r["approval"], r["attempt"]) for r in attempts] ==
         [(key, n) for key in keys for n in ("1", "2")], "attempt sequence")
    saved = group(decisions, "approval")
    need(len(decisions) == len(keys) and set(saved) == set(keys), "decision journal")
    for i, key in enumerate(keys):
        event, retry = attempts[2*i:2*i + 2]
        outcome = "hold" if held and key == "A" else "post"
        record = saved[key][0]
        journal(record, "checked", history[0] if key == "A" else history[-1])
        journal(record, "active", history[-1])
        need(record["outcome"] == event["outcome"] == outcome, "decision outcome")
        need(retry["outcome"] == "recovered-" + outcome, "outcome changed on retry")
        # Verify both snapshots against the same inventory and approved transfer.
        # An export may format an unchanged quantity as 12.0 on one row and 12.00 on the next.
        for row in (event, retry):
            movement(row, outcome == "post", po, first, transfer, ref, units)
    result = "PASS"
    if held != (revision > 1):
        result = "FAIL unnecessary hold" if held else "FAIL early post"
    return result, 10 if held else 10 + units, 10 + units


def score(folder, rule):
    history, attempts, decisions, final = (read(folder, name) for name in HEADERS)
    drafts, moves = group(history, "po"), group(attempts, "order")
    saved, inventory = group(decisions, "po"), group(final, "po")
    need(drafts and drafts.keys() == moves.keys() == saved.keys() == inventory.keys(),
         "missing or unexpected orders")
    receipts = [r["receipt"] for r in final]
    need(all(IDENTIFIER.fullmatch(x) for x in receipts)
         and len(receipts) == len(set(receipts)), "blank, invalid or repeated receipt ID")
    candidates = {}
    for po, states in drafts.items():
        label, case = states[0]["rule"], states[0]["scenario"]
        need(IDENTIFIER.fullmatch(po) and IDENTIFIER.fullmatch(label) and case in EDITS,
             "order, rule or case")
        need(all((r["rule"], r["scenario"]) == (label, case) for r in states + moves[po]),
             "mixed order identity")
        index = candidates.setdefault(label, {})
        need(case not in index, "duplicate case")
        index[case] = po
    if rule is None:
        need(len(candidates) == 1, "select one rule with --rule")
        rule = next(iter(candidates))
    need(rule in candidates and candidates[rule].keys() == EDITS.keys(), "missing rule or case")
    results = {}
    for case in EDITS:
        po = candidates[rule][case]
        try:
            results[case] = evaluate(case, po, drafts[po], moves[po], saved[po], inventory[po])
        except Unverified as exc:
            raise Unverified(case + " - " + str(exc)) from None
    return results


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "UNVERIFIED - invalid arguments. Use --help.\n")


def main():
    parser = Parser(description=__doc__, prog="check.py", allow_abbrev=False)
    parser.add_argument("folder", type=Path, help="local folder with the four test CSVs")
    parser.add_argument("--rule", help="select one candidate in a combined export")
    args = parser.parse_args()
    try:
        results = score(args.folder, args.rule)
    except Unverified as exc:
        print("UNVERIFIED -", exc)
        return 2
    except (OSError, ValueError, csv.Error):
        print("UNVERIFIED - unreadable input. Check CSV format and file access.")
        return 2
    passed = sum(result == "PASS" for result, _, _ in results.values())
    for case, (result, a, end) in results.items():
        print(f"{case:<10} {result:<22} after A {a}   final {end}")
    first = sum(a for _, a, _ in results.values())
    last = sum(end for _, _, end in results.values())
    print("PASS" if passed == 5 else "FAIL", f"{passed}/5 cases. After A {first} cartons. Final {last}.")
    return 0 if passed == 5 else 1


if __name__ == "__main__":
    sys.exit(main())
