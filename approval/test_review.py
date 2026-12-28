"""Check that a wrong decision cannot pass merely because final counts match."""
import csv
import tempfile
import shutil
import unittest
from pathlib import Path
from verify import HERE, read, verify


class Results(unittest.TestCase):
    def test_original(self):
        self.assertEqual(verify(), {"order": (3, 59, 59), "fields": (1, 56, 59), "revision": (0, 54, 59)})

    def reject(self, file, match, **change):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("attempts", "history", "final", "decisions"):
                data = read(HERE/(name+".csv"))
                if name == file:
                    rows = [r for r in data if all(r[k] == v for k,v in match.items())]
                    self.assertEqual(len(rows), 1)
                    self.assertTrue(any(rows[0][k] != v for k,v in change.items()))
                    rows[0].update(change)
                with open(Path(tmp)/(name+".csv"), "w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=data[0].keys())
                    writer.writeheader()
                    writer.writerows(data)
            with self.assertRaises(ValueError):
                verify(Path(tmp))

    def test_erase_temporary_edit(self):
        self.reject("history", dict(rule="fields", scenario="restored", edit="one"), units="2")

    def test_erase_prior_revision(self):
        self.reject("decisions", dict(po="P00015", approval="A"), checked_version="3")

    def test_claim_early_write_was_held(self):
        self.reject("decisions", dict(po="P00010", approval="A"), outcome="hold")

    def test_reuse_an_old_approval(self):
        self.reject("attempts", dict(order="P00015", approval="B", attempt="1"), approval="A")

    def test_count_second_post_on_retry(self):
        self.reject("attempts", dict(order="P00003", approval="A", attempt="2"), received="12.0")

    def test_close_one_unit_backorder(self):
        self.reject("final", dict(po="P00003", state="assigned"), state="done", picked="t")

    def test_swapped_receipt(self):
        self.reject("final", dict(po="P00010", receipt="WH/IN/00022"), origin="P00010 / GRN-321")

    def test_drop_due_order(self):
        self.reject("history", dict(rule="revision", scenario="note", edit="note"), po="P00001")

    def test_row_order_does_not_change_stock(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("attempts", "history", "final", "decisions"):
                shutil.copy(HERE/(name+".csv"), tmp)
            path = Path(tmp)/"final.csv"
            headers, *lines = path.read_text().splitlines()
            path.write_text("\n".join([headers, *reversed(lines)])+"\n")
            self.assertEqual(verify(Path(tmp)), verify())

    def test_missing_incoming_receipt_in_both_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("attempts", "history", "final", "decisions"):
                source = HERE/(name+".csv")
                (Path(tmp)/source.name).write_text(source.read_text().replace("WH/IN/00032", ""))
            with self.assertRaisesRegex(ValueError, "receipt ID"):
                verify(Path(tmp))

    def test_backorder_needs_its_own_receipt_id(self):
        for bad in ["", " ", "WH/IN/00000", "WH/IN/00005", "missing"]:
            with self.subTest(receipt=bad):
                self.reject("final", dict(po="P00003", state="assigned"), receipt=bad)

    def test_changed_export_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"decisions.csv"
            rows = (HERE/path.name).read_text().splitlines()
            for idx in (0, 1):
                with self.subTest(row=idx):
                    changed = rows.copy()
                    changed[idx] += ",extra"
                    path.write_text("\n".join(changed)+"\n")
                    with self.assertRaises(ValueError):
                        read(path)
