#!/usr/bin/env python3
"""Build a printable script for the 7-minute CloudDrop presentation."""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT = "Times New Roman"
INK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x44, 0x44, 0x44)
MARKDOWN = HERE / "CloudDrop_Presentation_Script.md"


def parse_script(path: Path):
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^## (Person \d+ — .*?)\n\*\*Slides (.*?)\*\*\n(.*?)(?=^---|\Z)",
        re.S | re.M,
    )
    parts = []
    for match in pattern.finditer(text):
        title, meta, body = match.group(1).strip(), match.group(2).strip(), match.group(3)
        blocks = []
        cue = None
        spoken = []
        for raw in body.splitlines():
            line = raw.strip()
            if not line:
                continue
            cue_match = re.fullmatch(r"\*\*(.+?)\*\*", line)
            if cue_match:
                if cue is not None:
                    blocks.append((cue, " ".join(spoken).strip()))
                cue = cue_match.group(1).strip().strip("[]")
                spoken = []
            else:
                spoken.append(line)
        if cue is not None:
            blocks.append((cue, " ".join(spoken).strip()))
        parts.append({"title": title, "meta": f"Slides {meta}", "blocks": blocks})
    return parts


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def margins(cell, top=70, bottom=70, left=90, right=90):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tc_pr.append(mar)


def border(paragraph, color="000000", size=4, space=2):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def table_borders(table, color="808080"):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def add_page_number(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(sep)
    run._r.append(text)
    run._r.append(end)


def main():
    parts = parse_script(MARKDOWN)
    if len(parts) != 3:
        raise SystemExit(f"expected 3 speaker parts, found {len(parts)}")

    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal.font.color.rgb = INK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:eastAsia"), FONT)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("CloudDrop  ·  Presentation Script  ·  ")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    add_page_number(footer)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("CloudDrop")
    run.font.name = FONT
    run.font.size = Pt(24)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("7-Minute Presentation Script")
    run.font.name = FONT
    run.font.size = Pt(15)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Three speakers  ·  2:20 each  ·  slides 1–10")
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.italic = True
    run.font.color.rgb = GRAY
    border(p)

    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = (Cm(4.0), Cm(6.0), Cm(6.6))
    for i, w in enumerate(widths):
        table.columns[i].width = w
    table_borders(table)
    for i, text in enumerate(("Part", "Slides", "Time")):
        cell = table.rows[0].cells[i]
        cell.width = widths[i]
        shade(cell, "E7E7E7")
        margins(cell)
        para = cell.paragraphs[0]
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(10.5)
        run.font.bold = True
    rows = [
        ("Person 1", "1 – 3", "0:00 – 2:20"),
        ("Person 2", "4 – 6", "2:20 – 4:40"),
        ("Person 3", "7 – 10", "4:40 – 7:00"),
    ]
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].width = widths[i]
            margins(cells[i])
            para = cells[i].paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            run = para.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(10.5)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("Replace [Person 2] and [Person 3] with the chosen speakers’ names. "
                    "Each person speaks once, in one continuous block.")
    run.font.name = FONT
    run.font.size = Pt(9.5)
    run.font.italic = True

    for index, part in enumerate(parts, start=1):
        doc.add_page_break()

        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(0)
        h.paragraph_format.space_after = Pt(2)
        h.paragraph_format.keep_with_next = True
        run = h.add_run(part["title"])
        run.font.name = FONT
        run.font.size = Pt(16)
        run.font.bold = True

        meta = doc.add_paragraph()
        meta.paragraph_format.space_after = Pt(2)
        run = meta.add_run(part["meta"])
        run.font.name = FONT
        run.font.size = Pt(10)
        run.font.italic = True
        run.font.color.rgb = GRAY
        border(meta)

        who = doc.add_paragraph()
        who.paragraph_format.space_before = Pt(6)
        who.paragraph_format.space_after = Pt(6)
        run = who.add_run("Speaker: ______________________________")
        run.font.name = FONT
        run.font.size = Pt(10)

        for cue, text in part["blocks"]:
            c = doc.add_paragraph()
            c.paragraph_format.space_before = Pt(10)
            c.paragraph_format.space_after = Pt(1)
            c.paragraph_format.keep_with_next = True
            run = c.add_run(f"[{cue}]")
            run.font.name = FONT
            run.font.size = Pt(10)
            run.font.bold = True

            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.2
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(12)

        if index == 3:
            h = doc.add_paragraph()
            h.paragraph_format.space_before = Pt(14)
            h.paragraph_format.space_after = Pt(4)
            run = h.add_run("Timing checkpoints")
            run.font.name = FONT
            run.font.size = Pt(12)
            run.font.bold = True

            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run("Person 1 finishes at 2:20. Person 2 finishes at 4:40. "
                            "Person 3 finishes at 7:00.")
            run.font.name = FONT
            run.font.size = Pt(10.5)

            h = doc.add_paragraph()
            h.paragraph_format.space_before = Pt(10)
            h.paragraph_format.space_after = Pt(4)
            run = h.add_run("Delivery notes")
            run.font.name = FONT
            run.font.size = Pt(12)
            run.font.bold = True

            notes = [
                "Do not read the slides word for word; the script is written to be spoken.",
                "Pause for one second after each slide change.",
                "Keep the handover to one sentence, then stop.",
                "If running long, shorten the examples on Slides 2 and 5; never rush the closing.",
                "Suggested practice casting: Person 1 = Priyam, Person 2 = Dev, Person 3 = Ariha.",
            ]
            for line in notes:
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(2)
                run = p.add_run(line)
                run.font.name = FONT
                run.font.size = Pt(10.5)

    doc.core_properties.title = "CloudDrop — 7-Minute Presentation Script"
    doc.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    doc.core_properties.subject = "UCS531 Cloud Computing — Lab Project Presentation"

    out = HERE / "CloudDrop_Presentation_Script.docx"
    doc.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
