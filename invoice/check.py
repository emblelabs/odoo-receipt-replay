"""Reconcile the six fixture bills, actor roles and task versions, offline."""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path
from decimal import Decimal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import check as check_receipts
from verify import records, require, inputs


def read(directory, name):
    with (directory / name).open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f, strict=True))


def verify(directory):
    trace = records(directory / "record.csv")
    stock = read(directory, "final.csv")
    check_receipts(trace, stock)
    events, _ = inputs()
    accepted = {events[i]["receipt"]: events[i] for i in (0, 3, 4)}
    drafts = read(directory, "drafts.csv")
    log = read(directory, "attempts.csv")
    require(len(drafts) == 6 and len(log) == 24, "Expected 6 drafts and 24 attempts")
    expected = {r["order"]: r for r in trace if int(r["step"]) == 5}
    task_ids = set()
    for d in drafts:
        po, ref = d["po"], d["bill"]
        require(po in expected and ref == "LAB-" + po, "Bill/order mismatch")
        order = expected.pop(po)
        require((d["state"], d["sku"], d["same_line_details"]) == ("draft", "BX-24", "True"),
                ref + " wrong line or state")
        received = Decimal(order["received"])
        require(Decimal(d["ordered"]) == Decimal(d["billed"]) == 12 and
                Decimal(d["received"]) == received, ref + " wrong totals")
        moves = {m["receipt"]: m for m in stock if m["po"] == po and m["state"] == "done"}
        parts, seen = [], set()
        reason = "quantity gap" if received != 12 else ""
        for pick in order["transfers"].split("|"):
            move = moves[pick]
            source = move["origin"].split(" / ")[1]
            scan = accepted[source]
            parts.extend([pick, source, str(float(move["quantity"])), scan["sku"], scan["units"]])
            if source in seen:
                reason = "repeated receipt"
            elif scan["sku"] != d["sku"]:
                reason = "wrong item"
            else:
                require(Decimal(move["quantity"]) == Decimal(scan["units"]), ref + " scan count")
            seen.add(source)

        def version(qty):
            data = [po, ref, d["sku"], "12.0", str(float(received)), qty] + parts
            return hashlib.sha256("|".join(data).encode("ascii")).hexdigest()

        current = version("12.0")
        require(d["reason"] == reason, ref + " exception")
        if reason:
            require(re.fullmatch(r"[1-9][0-9]*", d["task"]) and d["task"] not in task_ids and
                    d["owner"] == "purchasing" and d["task_version"] == current, ref + " task")
            task_ids.add(d["task"])
        else:
            require(not (d["task"] or d["owner"] or d["task_version"]), ref + " unexpected task")
        entries = sorted((l for l in log if l["bill"] == ref), key=lambda l: int(l["attempt"]))
        outcomes = ["wrong role", "outdated"] + (
            ["routed", "already routed"] if reason else ["no exception"] * 2)
        require(len(entries) == 4, ref + " routing attempts")
        for step, (entry, result) in enumerate(zip(entries, outcomes), start=1):
            required = dict(attempt=str(step), actor="clerk" if step == 1 else "reviewer",
                            permitted=str(step != 1), group_member=str(step != 1),
                            presented=version("11.0") if step == 2 else current, current_version=current,
                            outcome=result, tasks="1" if (step >= 3 and reason) else "0")
            for key, value in required.items():
                require(entry[key] == value, f"{ref} attempt {step} {key}")
        print(ref, order["source"], order["rule"], reason or "no exception")
    require(len(task_ids) == 5, "Expected five distinct tasks")
    print("6 drafts, 24 routing attempts, 5 tasks. All records agree.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", nargs="?", type=Path, default=HERE)
    verify(cli.parse_args().directory)
