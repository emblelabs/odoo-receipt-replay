"""Protect the scorecard and label referrals from either copy of the workbook.

From the repository root, using Python 3.10+ and a checkout with the original commit

    git show f64067d7fbc438c73584b49889212d1cdbd95a4e:approval/receipt-approval-check.xlsx > original.xlsx
    python3 -B approval/prepare_worksheet.py original.xlsx updated.xlsx

The original file must match the fingerprint below. No network or office suite needed.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

ORIGINAL = "ac6250e5434d09c0bc6e77d4ac70592f8a8d9015a155582cf6495be0a7f267e3"
GUARD = b'<sheetProtection sheet="1" objects="1" scenarios="1"/>'
SOURCE = b'utm_source=receipt_worksheet&amp;utm_medium=xlsx'


def prepare(raw):
    if sha256(raw).hexdigest() != ORIGINAL:
        raise ValueError("Expected the original supplier workbook from f64067d")
    output = BytesIO()
    with ZipFile(BytesIO(raw)) as src, ZipFile(output, "w") as dst:
        for info in src.infolist():
            data = src.read(info)
            if info.filename == "xl/styles.xml":
                # Only the 34 validated inputs share this format in the pinned workbook.
                header, body = data.split(b"<cellXfs ", 1)
                formats = body.split(b"<xf ")
                blue = formats[13]  # The count precedes formats numbered 0 through 16.
                blue = blue.replace(b"><alignment", b' applyProtection="1"><alignment', 1)
                formats[13] = blue.replace(b"</xf>", b'<protection locked="0"/></xf>', 1)
                data = header + b"<cellXfs " + b"<xf ".join(formats)
            elif info.filename in ("xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml"):
                data = data.replace(b"</sheetData>", b"</sheetData>" + GUARD)
            elif info.filename.startswith("xl/worksheets/_rels/"):
                data = data.replace(b"utm_source=github&amp;utm_medium=referral", SOURCE)
            dst.writestr(info, data)
    return output.getvalue()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Supply the original workbook and a new output filename.")
    updated = prepare(Path(sys.argv[1]).read_bytes())
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write(updated)
