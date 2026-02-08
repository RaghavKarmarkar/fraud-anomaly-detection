from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


def _register_font() -> str:
    try:
        pdfmetrics.registerFont(TTFont("DejaVuSansMono", "/Library/Fonts/DejaVuSansMono.ttf"))
        return "DejaVuSansMono"
    except Exception:
        return "Courier"


def md_to_simple_pdf(md_path: Path, pdf_path: Path) -> None:
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines() or [""]

    font_name = _register_font()

    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    width, height = letter

    left_margin = 54
    right_margin = 54
    top_margin = 54
    bottom_margin = 54

    font_size = 10
    line_height = font_size * 1.35

    max_width = width - left_margin - right_margin

    def wrap_line(line: str) -> list[str]:
        if not line:
            return [""]
        words = line.split(" ")
        out: list[str] = []
        current = ""
        for w in words:
            candidate = w if not current else f"{current} {w}"
            if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
                current = candidate
            else:
                if current:
                    out.append(current)
                current = w
        if current or not out:
            out.append(current)
        return out

    y = height - top_margin
    c.setFont(font_name, font_size)

    for line in lines:
        for wl in wrap_line(line):
            if y <= bottom_margin:
                c.showPage()
                c.setFont(font_name, font_size)
                y = height - top_margin
            c.drawString(left_margin, y, wl)
            y -= line_height

    c.save()


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent
    md = project_root / "README.md"
    pdf = project_root / "README.pdf"
    md_to_simple_pdf(md, pdf)
    print(str(pdf))
