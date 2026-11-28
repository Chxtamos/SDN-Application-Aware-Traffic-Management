#!/usr/bin/env python3
# Render report markdown to PDF with reportlab (no regex/backslashes).
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                               Table, TableStyle, Image, Preformatted)

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "report" / "CPE494_SDN_Final_Report.md"
OUT = ROOT / "report" / "CPE494_SDN_Final_Report.pdf"
BODY = getSampleStyleSheet()["BodyText"].clone("Body2")

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def st():
    title = ParagraphStyle("T", parent=BODY, fontName="Helvetica-Bold", fontSize=20,
                          leading=24, alignment=TA_CENTER, spaceAfter=6,
                          textColor=colors.HexColor("#1a1a5e"))
    h1 = ParagraphStyle("H1", parent=BODY, fontName="Helvetica-Bold", fontSize=16,
                        leading=20, spaceBefore=14, spaceAfter=6,
                        textColor=colors.HexColor("#1a1a5e"))
    h2 = ParagraphStyle("H2", parent=BODY, fontName="Helvetica-Bold", fontSize=13,
                        leading=17, spaceBefore=10, spaceAfter=4,
                        textColor=colors.HexColor("#222222"))
    body = ParagraphStyle("B", parent=BODY, fontName="Helvetica", fontSize=10,
                          leading=14, alignment=TA_JUSTIFY, spaceAfter=4)
    bullet = ParagraphStyle("U", parent=body, leftIndent=16, bulletIndent=4, spaceAfter=2)
    code = ParagraphStyle("C", parent=BODY, fontName="Courier", fontSize=8, leading=10,
                           leftIndent=8, backColor=colors.HexColor("#f4f4f4"),
                           borderPadding=4, spaceBefore=4, spaceAfter=6)
    return title, h1, h2, body, bullet, code

def split_row(line):
    return [p.strip() for p in line.strip().strip("|").split("|")]

def make_table(header, rows, body):
    data = [[Paragraph(esc(c), body) for c in header]]
    for r in rows:
        data.append([Paragraph(esc(c), body) for c in r])
    t = Table(data, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a5e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t

def main():
    title, h1, h2, body, bullet, code = st()
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=1.8*cm, bottomMargin=1.8*cm,
                            title="CPE494 SDN Final Report")
    raw_lines = MD.read_text(encoding="utf-8").splitlines()
    story = []
    th, rows, in_code, codebuf, first = None, [], False, [], False
    for raw in raw_lines:
        line = raw.strip()
        if in_code:
            if line == "```":
                in_code = False
                story.append(Preformatted(chr(10).join(codebuf), code))
                codebuf = []
            else:
                codebuf.append(raw)
            continue
        if line.startswith("```"):
            in_code = True
            continue
        if not first and line.startswith("# "):
            story.append(Paragraph(esc(line[2:]), title)); first = True; continue
        if line.startswith("## "):
            story.append(Spacer(1, 6)); story.append(Paragraph(esc(line[3:]), h1)); continue
        if line.startswith("### "):
            story.append(Paragraph(esc(line[4:]), h2)); continue
        if line.startswith("|") and "|" in line[1:]:
            parts = split_row(line)
            if th is None and (set(parts[0]) <= set("-: ") or "---" in parts[0]):
                continue
            if th is None:
                th = parts; rows = []
            else:
                rows.append(parts)
            continue
        if th is not None:
            story.append(make_table(th, rows, body)); story.append(Spacer(1, 6))
            th, rows = None, []
        if not line:
            continue
        if line.startswith("- "):
            story.append(Paragraph(esc(line[2:]), bullet, bulletText="bullet"))
        elif line.startswith("![") and line.rfind(")") >= 0:
            start = line.find("(") + 1; end = line.rfind(")")
            rel = line[start:end]
            img_path = ROOT / rel
            if img_path.exists():
                img = Image(str(img_path))
                img.drawWidth = 12 * cm; img.drawHeight = 7 * cm
                story.append(Spacer(1, 8)); story.append(img)
        else:
            story.append(Paragraph(esc(line), body))
    if th is not None:
        story.append(make_table(th, rows, body))
    doc.build(story)
    print("wrote", OUT)

if __name__ == "__main__":
    import sys
    sys.exit(main())