"""Run python3 -B -m unittest test_worksheet from the approval folder."""
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile


class WorksheetTest(unittest.TestCase):
    def setUp(self):
        self.book = ZipFile(Path(__file__).with_name("receipt-approval-check.xlsx"))
        self.addCleanup(self.book.close)

    def test_only_supplier_inputs_allow_edits(self):
        formats = ET.fromstring(self.book.read("xl/styles.xml")).find("{*}cellXfs")
        editable = {i for i, fmt in enumerate(formats)
                    if fmt.get("applyProtection") == "1" and
                    fmt.find('{*}protection[@locked="0"]') is not None}
        expected = {f"{c}{r}" for c in "BCDEF" for r in (9, 10, 11, 12, 16)}
        expected.update(f"{c}{r}" for c in "DEF" for r in (13, 14, 15))
        for sheet in (1, 2):
            page = ET.fromstring(self.book.read(f"xl/worksheets/sheet{sheet}.xml"))
            guard = page.find("{*}sheetProtection").attrib
            self.assertEqual(guard, dict(sheet="1", objects="1", scenarios="1"))
            unlocked = {cell.get("r") for cell in page.iterfind(".//{*}c")
                        if int(cell.get("s", 0)) in editable}
            prompts = {v.get("sqref") for v in page.iterfind(".//{*}dataValidation")}
            self.assertEqual(unlocked, expected if sheet == 1 else set())
            self.assertEqual(unlocked, prompts)
            self.assertEqual(len(page.findall(".//{*}f")), 5)
            self.assertEqual(page.findtext('.//{*}c[@r="D17"]/{*}v'), "11")
            self.assertIn("D13<>D17", page.findtext('.//{*}c[@r="D18"]/{*}f'))

    def test_same_return_path_from_both_sheets(self):
        rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        for sheet in (1, 2):
            page = ET.fromstring(self.book.read(f"xl/worksheets/sheet{sheet}.xml"))
            links = ET.fromstring(self.book.read(f"xl/worksheets/_rels/sheet{sheet}.xml.rels"))
            targets = {t.get("Id"): t.get("Target") for t in links}
            protocol, options = page.findall(".//{*}hyperlink")
            self.assertEqual((protocol.get("ref"), options.get("ref")), ("A27", "A28"))
            self.assertEqual(targets[protocol.get(rel)],
                             "https://github.com/emblelabs/odoo-receipt-replay/tree/main/approval")
            self.assertEqual(targets[options.get(rel)] + "#" + options.get("location"),
                             "https://emblelabs.com/enterprise-ai-agents?utm_source=receipt_worksheet&utm_medium=xlsx#choose")
