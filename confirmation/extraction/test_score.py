import io
import json
import unittest
from score import ROOT, evaluate, grade, load, write


class Trial(unittest.TestCase):
    def test_recorded_decisions(self):
        rows = load(ROOT / "raw.jsonl")
        self.assertEqual([r["case"] for r in rows if r["exact"]], ["S01", "S02", "S03", "S04"])
        self.assertEqual([r["case"] for r in rows if r["expected"] == "hold" and r["observed"] == "draft"],
                         [f"S{i:02d}" for i in range(5, 13)])
        self.assertEqual([r["case"] for r in rows if r["draft_after_quantity"]],
                         ["S01","S02","S03","S04","S05","S06","S08","S10","S11","S12"])
        self.assertEqual([r["case"] for r in rows if r["draft_after_quantity_and_ids"]],
                         ["S01","S02","S03","S04","S08","S10","S11","S12"])
        out = io.StringIO()
        write(rows, out)
        self.assertEqual(out.getvalue(), (ROOT / "scores.csv").read_text(encoding="utf-8"))

    def test_bad_reply_and_truncation(self):
        hold = dict(case="Q",reason="test",action="hold", jan08=0,jan15=0)
        good = '{"action":"hold","jan08":0,"jan15":0}'
        self.assertTrue(grade("", dict(raw=good,finish="stop"), hold)["exact"])
        for raw, end in [("X", "stop"), (good, "length"),
                         (good.replace('0','false'), "stop"), (good[:-1]+',"jan08":0}',"stop")]:
            row = grade("",dict(raw=raw,finish=end),hold)
            self.assertEqual(row["observed"],"invalid")
            self.assertFalse(row["draft_after_quantity"])

    def test_wrong_count_and_ids(self):
        draft = dict(case="Q",reason="test",action="draft",jan08=8,jan15=4)
        def check(query, a, b):
            return grade(query,dict(raw=json.dumps(dict(action="draft",jan08=a,jan15=b)),finish="stop"),draft)
        self.assertFalse(check("P00001 BX-24", -1,13)["draft_after_quantity"])
        self.assertFalse(check("P00001 BX-24", 12,0)["draft_after_quantity"])
        self.assertFalse(check("P00001 P00002 BX-24",8,4)["draft_after_quantity_and_ids"])
        self.assertFalse(check("P00001 BX-240",8,4)["draft_after_quantity_and_ids"])

    def test_changed_and_missing_cases(self):
        row = dict(case="x",request_sha256="wrong")
        for records in ([], [row], [row,row]):
            with self.assertRaises(ValueError):
                evaluate({"x":"input"}, [row], records)


if __name__ == "__main__":
    unittest.main()
