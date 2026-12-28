"""Run the shipped CLI on recorded exports and disposable local variants."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
FILES = ("history", "attempts", "decisions", "final")


def read(name):
    with (HERE.parent / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def candidate():
    result = {key: read(key) for key in FILES}
    orders = {r["po"] for r in result["history"] if r["rule"] == "revision"}
    for key, rows in result.items():
        result[key] = [r for r in rows if r.get("po", r.get("order")) in orders]
        for row in result[key]:
            if "rule" in row:
                row["rule"] = "other_42"
    return result


def run(folder, *args):
    return subprocess.run([sys.executable, "-B", str(HERE / "check.py"), str(folder), *args],
                          text=True, capture_output=True, timeout=10)


class Supplier(unittest.TestCase):
    def test_published_rules(self):
        for rule, code, score, first in (("revision", 0, 5, 54), ("fields", 1, 4, 56),
                                          ("order", 1, 2, 59)):
            with self.subTest(rule=rule):
                proc = run(HERE.parent, "--rule", rule)
                self.assertEqual(proc.returncode, code)
                self.assertIn(f"{score}/5 cases. After A {first} cartons. Final 59.", proc.stdout)
                self.assertEqual(proc.stdout.count("early post"), 5 - score)
        self.assertEqual(run(HERE.parent).returncode, 2)
        self.assertEqual(run(HERE.parent, "--rule", "absent").returncode, 2)

    def verify(self, data, code=2, text="UNVERIFIED"):
        with tempfile.TemporaryDirectory() as folder:
            for key, rows in data.items():
                path = Path(folder) / (key + ".csv")
                with path.open("w", newline="", encoding="utf8") as f:
                    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            proc = run(folder)
            self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
            self.assertEqual(proc.stderr, "")
            self.assertIn(text, proc.stdout)
            if code == 2:
                self.assertNotIn("PASS", proc.stdout)
            self.assertNotIn("other_42", proc.stdout)
            self.assertNotIn("private", proc.stdout)
            self.assertNotIn(folder, proc.stdout)

    def test_supplier_renamed_with_unordered_sql(self):
        data = candidate()
        data["final"].reverse()
        data["decisions"].reverse()
        for rows in data.values():
            for row in rows:
                for key in row:
                    row[key] = row[key].replace("WH/IN/", "receipt-").replace("P000", "po-")
        self.verify(data, 0, "PASS 5/5")

    def test_quantity_formatting_on_retry(self):
        data = candidate()
        retry = data["attempts"][1]
        self.assertEqual(retry["attempt"], "2")
        retry.update(received="12.00", moves="10|2.000")
        self.verify(data, 0, "PASS 5/5")
        retry.update(received="12.01")
        self.verify(data, 2, "UNVERIFIED")

    def test_note_only_hold_is_a_policy_failure(self):
        data = candidate()
        # Give the unchanged two-unit note case a coherent extra hold and approval B.
        note = next(r for r in data["attempts"] if r["scenario"] == "note")
        po, first = note["order"], note["transfers"].split("|")[0]
        posted = [r for r in data["attempts"] if r["order"] == po]
        holds = [dict(r, outcome=("hold" if r["attempt"] == "1" else "recovered-hold"),
                      received="10", cartons="10", outstanding="2", pending="1",
                      pending_origin=po + " / GRN-319", completed="1", transfers=first,
                      sources="GRN-318", moves="10") for r in posted]
        for row in posted:
            row["approval"] = "B"
        data["attempts"] = holds + data["attempts"]
        record = next(r for r in data["decisions"] if r["po"] == po)
        data["decisions"].append(dict(record, approval="B"))
        record["outcome"] = "hold"
        self.verify(data, 1, "FAIL unnecessary hold")

    def test_missing_and_duplicate_evidence(self):
        for name in FILES:
            for edit in ("file", "drop", "duplicate"):
                with self.subTest(file=name, edit=edit):
                    data = candidate()
                    if edit == "file":
                        del data[name]
                    elif edit == "drop":
                        data[name].pop()
                    else:
                        data[name].append(data[name][-1])
                    self.verify(data)

    def test_mixed_identity_or_invalid_records(self):
        for name, index, field, value in [
            ("history", 0, "rule", "order"), ("history", 0, "po", "wrong"),
            ("history", -2, "units", "2"), ("history", -1, "revision", "1"),
            ("history", -1, "sku", "BX-42"), ("history", 3, "note", "0"),
            ("decisions", -2, "checked_version", "3"), ("decisions", -1, "active_ref", "GRN-321"),
            ("decisions", -1, "approval", "A"), ("decisions", -2, "outcome", "post"),
            ("attempts", -2, "approval", "A"), ("attempts", -3, "outcome", "recovered-post"),
            ("attempts", -1, "cartons", "13"), ("attempts", 0, "pending", "1"),
            ("attempts", 0, "scenario", "note"), ("attempts", -1, "sources", "private-value"),
            ("final", 0, "receipt", ""), ("final", 0, "receipt", "WH/IN/00024"),
            ("final", 0, "stock", "nan"), ("final", 0, "demand", "10.01"),
            ("final", -1, "origin", "private-value"), ("final", -1, "picked", "f")
        ]:
            with self.subTest(name=name, field=field, index=index):
                data = candidate()
                self.assertNotEqual(data[name][index][field], value)
                data[name][index][field] = value
                self.verify(data)

    def test_invalid_backorder(self):
        for field, value in [("receipt", ""), ("state", "done"), ("quantity", "2")]:
            data = candidate()
            row = next(r for r in data["final"] if r["state"] == "assigned")
            row[field] = value
            self.verify(data)

    def test_fabricated_retry_consistency(self):
        # Both retry rows agree with each other, but contradict the independent evidence.
        for field, value in [("transfers", "WH/IN/00031"), ("moves", "11.0"),
                             ("received", "12"), ("other", "2"), ("pending_origin", "")]:
            data = candidate()
            for row in data["attempts"]:
                if row["scenario"] == "restored" and row["approval"] == "A":
                    self.assertNotEqual(row[field], value)
                    row[field] = value
            self.verify(data)

    def test_schema_and_diagnostics(self):
        data = candidate()
        data["final"][0]["private-column"] = "private-value"
        self.verify(data)
        proc = run("private-folder", "--private-option")
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("private", proc.stdout + proc.stderr)
        self.assertIn("UNVERIFIED", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
