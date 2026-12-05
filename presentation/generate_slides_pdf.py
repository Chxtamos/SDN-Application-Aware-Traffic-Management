#!/usr/bin/env python3
# Render presentation/slides.md to a landscape slide-deck PDF via reportlab.
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Table, TableStyle,
                                  PageBreak, Image, Spacer)
from reportlab.lib.utils import ImageReader as _IR

BULLET = "\u2022"
TICK = chr(96)

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "presentation" / "slides.md"
OUT = ROOT / "presentation" / "CPE494_SDN_Slides.pdf"
BODY = getSampleStyleSheet()["BodyText"].clone("Body2")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(s):
    import re as _re
    t = esc(s)
    t = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = _re.sub(TICK + r"([^" + TICK + "]+)" + TICK, r"<font face='Courier'>\1</font>", t)
    return t


def styles():
    title = ParagraphStyle("T", parent=BODY, fontName="Helvetica-Bold", fontSize=30,
                           leading=36, alignment=TA_CENTER, textColor=colors.white)
    sub = ParagraphStyle("S", parent=BODY, fontName="Helvetica", fontSize=16,
                         leading=22, alignment=TA_CENTER, textColor=colors.white)
    head = ParagraphStyle("H", parent=BODY, fontName="Helvetica-Bold", fontSize=24,
                          leading=29, spaceAfter=8, textColor=colors.HexColor("#1a1a5e"))
    body = ParagraphStyle("B", parent=BODY, fontName="Helvetica", fontSize=15,
                          leading=21, alignment=TA_LEFT, spaceAfter=4)
    bullet = ParagraphStyle("U", parent=body, leftIndent=18, bulletIndent=6, spaceAfter=3)
    return title, sub, head, body, bullet


def split_row(line):
    return [p.strip() for p in line.strip().strip("|").split("|")]


def add_image(story, rel):
    path = ROOT / rel
    if not path.exists():
        alt = (MD.parent / rel).resolve()
        if alt.exists():
            path = alt
        else:
            return
    img = Image(str(path))
    try:
        iw, ih = _IR(str(path)).getSize()
        if iw and ih:
            sc = min((20.0 * cm) / iw, (10.5 * cm) / ih, 1.0)
            img.drawWidth = iw * sc
            img.drawHeight = ih * sc
    except Exception:
        img.drawWidth = 18 * cm
        img.drawHeight = 9 * cm
    story.append(Spacer(1, 6))
    story.append(img)

def make_table(header, rows, body):
    data = [[Paragraph(inline(c), body) for c in header]]
    for r in rows:
        data.append([Paragraph(inline(c), body) for c in r])
    t = Table(data, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a5e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def main():
    title, sub, head, body, bullet = styles()
    doc = SimpleDocTemplate(str(OUT), pagesize=landscape(A4),
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                            title="CPE494 SDN Slides")
    lines = MD.read_text(encoding="utf-8").splitlines()
    story, first = [], True
    th, rows = None, []
    for raw in lines + ["__END__"]:
        line = raw.strip()
        if first and line.startswith("# "):
            sub_text = "CPE494 SDN - Topic 1 Final Presentation"
            t = [[Paragraph(inline(line[2:]), title)]]
            t.append([Paragraph(esc(sub_text), sub)])
            tb = Table(t)
            tb.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1a1a5e")),
                ("TOPPADDING", (0, 0), (-1, -1), 45),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 45),
            ]))
            story.append(tb)
            story.append(PageBreak())
            first = False
            continue
        if line == "---" or line == "__END__":
            if th is not None:
                story.append(make_table(th, rows, body))
                th, rows = None, []
            if line == "---":
                story.append(PageBreak())
            continue
        if line.startswith("## "):
            if th is not None:
                story.append(make_table(th, rows, body))
                th, rows = None, []
            story.append(Paragraph(inline(line[3:]), head))
            continue
        if line[:1] == "|" and "|" in line[1:]:
            p = split_row(line)
            if (set(p[0]) <= set("-: ")) or ("---" in p[0]):
                continue
            if th is None:
                th = p
                rows = []
            else:
                rows.append(p)
            continue
        if th is not None:
            story.append(make_table(th, rows, body))
            th, rows = None, []
        if not line:
            continue
        if line[:2] == "- ":
            story.append(Paragraph(inline(line[2:]), bullet, bulletText=BULLET))
        elif line[:2] == "![" and line.rfind(")") >= 0:
            a = line.find("(") + 1; b = line.rfind(")")
            add_image(story, line[a:b])
        else:
            story.append(Paragraph(inline(line), body))
    if th is not None:
        story.append(make_table(th, rows, body))
    doc.build(story)
    print("wrote", OUT)


if __name__ == "__main__":
    import sys
    sys.exit(main())
