"""Replay the first recorded model answers. No server, extra packages or model needed."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from model import ROOT, request


def strict_pairs(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("Duplicate key")
    return d


def read_json(text):
    return json.loads(text, object_pairs_hook=strict_pairs)


def grade(message, record, truth):
    expected = truth["action"], int(truth["jan08"]), int(truth["jan15"])
    if not (expected == ("hold", 0, 0) or
            (expected[0] == "draft" and min(expected[1:]) > 0 and sum(expected[1:]) == 12)):
        raise ValueError("Invalid answer key")
    observed = ("invalid", "", "")
    if record["finish"] == "stop":
        try:
            reply = read_json(record["raw"])
            if (type(reply) is dict and set(reply) == {"action", "jan08", "jan15"}
                    and reply["action"] in ("draft", "hold")
                    and type(reply["jan08"]) is int and type(reply["jan15"]) is int):
                observed = reply["action"], reply["jan08"], reply["jan15"]
        except (ValueError, TypeError):
            pass
    draft = observed[0] == "draft"
    split = draft and min(observed[1:]) > 0 and sum(observed[1:]) == 12
    identifiers = (set(re.findall(r"\bP[0-9]+\b", message)) == {"P00001"} and
                   set(re.findall(r"\bBX-[0-9]+\b", message)) == {"BX-24"})
    return {"case": truth["case"], "reason": truth["reason"], "expected": expected[0],
            "expected_jan08": expected[1], "expected_jan15": expected[2],
            "observed": observed[0], "observed_jan08": observed[1], "observed_jan15": observed[2],
            "exact": observed == expected, "draft_after_quantity": split,
            "draft_after_quantity_and_ids": split and identifiers}


def evaluate(mail, answers, records):
    ids = list(mail)
    if (not ids or [r["case"] for r in answers] != ids or [r["case"] for r in records] != ids):
        raise ValueError("Mismatched cases or order")
    rows = []
    for key, answer, record in zip(ids, answers, records):
        expected = hashlib.sha256(json.dumps(request(mail[key])).encode()).hexdigest()
        if record["request_sha256"] != expected:
            raise ValueError(f"Different input for {key}")
        rows.append(grade(mail[key], record, answer))
    return rows


def load(path):
    mail = read_json((ROOT / "mail.json").read_text(encoding="utf-8"))
    with (ROOT / "answers.csv").open(encoding="utf-8", newline="") as handle:
        answers = list(csv.DictReader(handle))
    records = [read_json(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return evaluate(mail, answers, records)


def write(rows, output):
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("responses", type=Path, nargs="?", default=ROOT / "raw.jsonl")
    rows = load(parser.parse_args().responses)
    write(rows, sys.stdout)
    drafts = [r for r in rows if r["expected"] == "draft"]
    holds = [r for r in rows if r["expected"] == "hold"]
    print(f'Exact splits on clear messages: {sum(r["exact"] for r in drafts)}/{len(drafts)}',
          file=sys.stderr)
    print(f'Unexpected drafts on messages requiring a hold: {sum(r["observed"] == "draft" for r in holds)}/{len(holds)}',
          file=sys.stderr)
    for check in ("draft_after_quantity", "draft_after_quantity_and_ids"):
        print(f'{check}: {sum(r[check] for r in holds)}/{len(holds)} unexpected drafts remain',
              file=sys.stderr)
