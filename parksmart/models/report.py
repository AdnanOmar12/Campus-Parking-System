"""Report: rows of (label, value) that can be exported as CSV or PDF (FR8)."""
from __future__ import annotations
import csv


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class Report:
    def __init__(self, report_id: str, report_type: str, title: str, rows: list):
        self._report_id = report_id
        self._type = report_type
        self._title = title
        self._rows = list(rows)

    report_id = property(lambda self: self._report_id)
    type = property(lambda self: self._type)
    title = property(lambda self: self._title)
    rows = property(lambda self: tuple(self._rows))

    def value(self, label: str):
        return next(v for k, v in self._rows if k == label)

    def export_csv(self, path: str) -> str:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["item", "value"])
            writer.writerows(self._rows)
        return path

    def export_pdf(self, path: str) -> str:
        """Write a small one-page PDF without any third-party library."""
        lines = [self._title, ""] + [f"{k}: {v}" for k, v in self._rows]
        text = "BT /F1 12 Tf 50 780 Td 16 TL\n" + "\n".join(
            f"({_pdf_escape(line)}) Tj T*" for line in lines) + "\nET"
        objects = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            "/Contents 5 0 R /Resources << /Font << /F1 4 0 R >> >> >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
        ]
        out, offsets = "%PDF-1.4\n", []
        for i, body in enumerate(objects, start=1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n{body}\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
        out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
        out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
        with open(path, "w", encoding="latin-1", errors="replace") as f:
            f.write(out)
        return path
