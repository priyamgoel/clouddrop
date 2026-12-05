#!/usr/bin/env python3
"""Build a one-page source-code / repository document."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
LOGO = HERE.parent / "report" / "assets" / "thapar-logo.png"
FONT = "Times New Roman"
MONO = "Consolas"
INK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x44, 0x44, 0x44)
REPO = "https://github.com/priyamgoel/clouddrop"
CLONE = "https://github.com/priyamgoel/clouddrop.git"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def margins(cell, top=65, bottom=65, left=90, right=90):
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


def add_hyperlink(paragraph, url, text, size=12.5):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT)
    rFonts.set(qn("w:hAnsi"), FONT)
    rPr.append(rFonts)
    b = OxmlElement("w:b")
    rPr.append(b)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def body(doc, text, size=10.5, space_after=4, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = align
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.color.rgb = INK
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = INK
    border(p)
    return p


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(4)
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
    run = footer.add_run("CloudDrop  ·  Source Code Repository  ·  ")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    add_page_number(footer)

    # Title block
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(str(LOGO), width=Cm(2.7))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("UCS531 - Cloud Computing")
    run.font.name = FONT
    run.font.size = Pt(10)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("SOURCE CODE (GITHUB REPOSITORY) WITH README")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.bold = True
    run.font.color.rgb = GRAY

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("CloudDrop")
    run.font.name = FONT
    run.font.size = Pt(20)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Serverless Document Sharing Platform")
    run.font.name = FONT
    run.font.size = Pt(11)

    meta = doc.add_table(rows=3, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta.autofit = False
    table_borders(meta, color="808080")
    widths = (Cm(3.0), Cm(13.6))
    for i, w in enumerate(widths):
        meta.columns[i].width = w
    rows = [
        ("Team", "Priyam Goel (1024030691)  ·  Dev Kapla (1024030888)  ·  Ariha (1024030734)"),
        ("Instructor", "Ms. Ishani Rana"),
        ("Course", "UCS531 - Cloud Computing  ·  Friday 1:50 PM"),
    ]
    for i, (label, value) in enumerate(rows):
        c0, c1 = meta.rows[i].cells
        c0.width, c1.width = widths
        shade(c0, "F2F2F2")
        for c in (c0, c1):
            margins(c)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        run = p0.add_run(label)
        run.font.name = FONT
        run.font.size = Pt(9)
        run.font.bold = True
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        run = p1.add_run(value)
        run.font.name = FONT
        run.font.size = Pt(9)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1)
    border(p, color="000000", size=4, space=1)

    # Repository link box
    h1(doc, "Repository")
    box = doc.add_table(rows=1, cols=1)
    box.alignment = WD_TABLE_ALIGNMENT.CENTER
    box.autofit = False
    table_borders(box, color="000000")
    cell = box.rows[0].cells[0]
    cell.width = Cm(16.6)
    shade(cell, "F7F7F7")
    margins(cell, top=110, bottom=110, left=150, right=150)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("GitHub repository")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.bold = True
    run.font.color.rgb = GRAY

    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    add_hyperlink(p, REPO, REPO, size=13)

    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("git clone " + CLONE)
    run.font.name = MONO
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY

    # README summary
    h1(doc, "README")
    body(doc,
         "The repository includes a README.md at the root. It is the single entry point for understanding, "
         "building, deploying, and demonstrating the project; the full README is intentionally not reproduced "
         "here.")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Direct README:  ")
    run.font.name = FONT
    run.font.size = Pt(10)
    run.font.bold = True
    add_hyperlink(
        p,
        "https://github.com/priyamgoel/clouddrop/blob/main/README.md",
        "https://github.com/priyamgoel/clouddrop/blob/main/README.md",
        size=10,
    )

    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table, color="808080")
    widths = (Cm(4.4), Cm(12.2))
    for i, w in enumerate(widths):
        table.columns[i].width = w
    for i, text in enumerate(("README section", "What it covers")):
        c = table.rows[0].cells[i]
        c.width = widths[i]
        shade(c, "E7E7E7")
        margins(c)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(9)
        run.font.bold = True
    items = [
        ("Overview", "Project purpose, feature summary, and current deployment."),
        ("Architecture", "AWS services, request flow, and security decisions."),
        ("Setup", "Prerequisites, local frontend configuration, and demo users."),
        ("Deployment", "SAM backend deployment and the frontend release script."),
        ("Demo flow", "Sign-in, upload, share, anonymous access, revoke, and expiry."),
        ("API and limits", "Endpoints, error codes, storage, link, and download caps."),
    ]
    for label, value in items:
        cells = table.add_row().cells
        for i, text in enumerate((label, value)):
            cells[i].width = widths[i]
            margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(9)

    h1(doc, "Repository Contents")
    for lead, text in [
        ("template.yaml", " complete AWS SAM stack: Cognito, S3, CloudFront, DynamoDB, Lambda, and API Gateway."),
        ("backend/", " TypeScript handlers, shared libraries, and Vitest unit tests."),
        ("frontend/", " React, Vite, and TypeScript single-page application."),
        ("scripts/", " demo-user seeding and repeatable frontend deployment."),
        ("docs/", " reports, proposal, architecture diagram, and demonstration documents."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.left_indent = Cm(0.7)
        p.paragraph_format.first_line_indent = Cm(-0.38)
        run = p.add_run(lead)
        run.font.name = MONO
        run.font.size = Pt(9.5)
        run.font.bold = True
        run = p.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(10)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Open README.md first; it contains the complete setup, deployment, and demo instructions.")
    run.font.name = FONT
    run.font.size = Pt(9.5)
    run.font.italic = True
    run.font.color.rgb = GRAY

    doc.core_properties.title = "CloudDrop — Source Code Repository"
    doc.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    doc.core_properties.subject = "UCS531 Cloud Computing — Source Code and README"

    out = HERE / "CloudDrop_Source_Code_Repository.docx"
    doc.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
