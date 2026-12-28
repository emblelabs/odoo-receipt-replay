"""Verify the published run and try contradictory exports."""
import contextlib
import csv
import io
from pathlib import Path
import shutil
import tempfile
import unittest

from check import verify, HERE


class InvoiceCheck(unittest.TestCase):
    def test_saved(self):
        with contextlib.redirect_stdout(io.StringIO()):
            verify(HERE)

    def test_altered(self):
        changes = [
            ("drafts", 0, "task", "0"), ("drafts", 0, "task", "02"),
            ("drafts", 1, "task", "1"), ("drafts", 1, "owner", "clerk"),
            ("drafts", 2, "task", "8"), ("drafts", 0, "state", "posted"),
            ("drafts", 1, "reason", ""), ("drafts", 5, "billed", "10"),
            ("drafts", 0, "task_version", "0" * 64),
            ("drafts", 0, "same_line_details", "False"),
            ("attempts", 1, "current_version", "0" * 64),
            ("attempts", 0, "actor", "reviewer"), ("attempts", 2, "group_member", "False"),
            ("attempts", 2, "permitted", "False"), ("attempts", 1, "outcome", "routed"),
            ("attempts", 1, "presented", "1" * 64), ("attempts", 3, "tasks", "2"),
            ("attempts", 3, "attempt", "3"), ("attempts", 0, "bill", "LAB-P00004"),
        ]
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            tmp = Path(folder)
            for name in ("drafts", "attempts", "record", "final"):
                shutil.copy(HERE / (name + ".csv"), tmp)
            for name, index, field, value in changes:
                with self.subTest(name=name, index=index, field=field):
                    src = HERE / (name + ".csv")
                    with src.open(encoding="utf8", newline="") as f:
                        rows = list(csv.DictReader(f))
                    self.assertNotEqual(rows[index][field], value)
                    rows[index][field] = value
                    with (tmp / src.name).open("w", encoding="utf8", newline="") as f:
                        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                        writer.writeheader()
                        writer.writerows(rows)
                    with self.assertRaises(ValueError):
                        verify(tmp)
                    shutil.copy(src, tmp)


if __name__ == "__main__":
    unittest.main()
