#!/usr/bin/env python3
"""Build the CloudDrop lab project report (DOCX)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor, Emu

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"

# ---------------------------------------------------------------- palette ----
INK = RGBColor(0x00, 0x00, 0x00)
BODY = RGBColor(0x00, 0x00, 0x00)
MUTED = RGBColor(0x33, 0x33, 0x33)
FAINT = RGBColor(0x55, 0x55, 0x55)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FILL_HEADER = "E7E7E7"
FILL_ZEBRA = "F7F7F7"
FILL_SOFT = "F2F2F2"
BORDER = "808080"

CONTENT_W = Cm(17.0)

SERIF = "Times New Roman"


# ---------------------------------------------------------------- helpers ----
def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tc_pr.append(mar)


def set_table_borders(table, color: str | None = BORDER, size: int = 4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if color is None:
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(size))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def set_table_layout_fixed(table) -> None:
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    tr_pr.append(el)


def repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    tr_pr.append(el)


def style_run(run, size=None, bold=None, color=None, italic=None, font=None, spacing=None):
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    if italic is not None:
        run.font.italic = italic
    if font is not None:
        run.font.name = font
        run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if spacing is not None:
        rpr = run._element.get_or_add_rPr()
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(int(spacing * 20)))
        rpr.append(sp)
    return run


def set_paragraph_border_bottom(paragraph, color="E2DFF0", size=8, space=4) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def add_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)


def add_page_number_start(section, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg_num = OxmlElement("w:pgNumType")
    pg_num.set(qn("w:start"), str(start))
    sect_pr.append(pg_num)


def set_page_border(section, color: str | None = "000000", size=4, space=24) -> None:
    sect_pr = section._sectPr
    existing = sect_pr.find(qn("w:pgBorders"))
    if existing is not None:
        sect_pr.remove(existing)
    pg_borders = OxmlElement("w:pgBorders")
    pg_borders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        if color is None:
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(size))
            el.set(qn("w:space"), str(space))
            el.set(qn("w:color"), color)
        pg_borders.append(el)
    # pgBorders must precede pgNumType and cols in the section properties
    cols = sect_pr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg_borders)
    else:
        sect_pr.append(pg_borders)


def set_page(section, margin_top=2.3, margin_bottom=2.3, margin_left=2.0, margin_right=2.0):
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Cm(margin_top)
    section.bottom_margin = Cm(margin_bottom)
    section.left_margin = Cm(margin_left)
    section.right_margin = Cm(margin_right)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)


def body(doc, text, size=12, space_after=6, align=WD_ALIGN_PARAGRAPH.JUSTIFY, color=BODY):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = align
    run = p.add_run(text)
    style_run(run, size=size, color=color)
    return p


def bullet(doc, lead, text="", size=12, space_after=3):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.4)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if lead:
        style_run(p.add_run(lead), size=size, bold=True, color=INK)
    if text:
        style_run(p.add_run(text), size=size, color=BODY)
    return p


def caption(doc, text, before=2, after=9, align=WD_ALIGN_PARAGRAPH.CENTER):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.0
    p.alignment = align
    run = p.add_run(text)
    style_run(run, size=9, color=MUTED, italic=True)
    return p


def table_caption(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    style_run(run, size=10, color=INK, bold=True)
    return p


def add_figure(doc, path: Path, width_cm: float, cap: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(doc, cap)


def make_table(doc, headers, rows, widths_cm, font_size=9.5, header_fill=FILL_HEADER,
               zebra=False, first_col_bold=False, align_center=None, row_pad=(55, 55)):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_layout_fixed(table)
    set_table_borders(table, color=BORDER, size=4)
    widths = [Cm(w) for w in widths_cm]
    for i, w in enumerate(widths):
        table.columns[i].width = w
    header_row = table.rows[0]
    repeat_header(header_row)
    prevent_row_split(header_row)
    for i, text in enumerate(headers):
        cell = header_row.cells[i]
        cell.width = widths[i]
        set_cell_shading(cell, header_fill)
        set_cell_margins(cell, top=row_pad[0], bottom=row_pad[1])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        if align_center and i in align_center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        style_run(run, size=font_size, bold=True, color=INK)
    for r_idx, row in enumerate(rows):
        tr = table.add_row()
        prevent_row_split(tr)
        for i, value in enumerate(row):
            cell = tr.cells[i]
            cell.width = widths[i]
            set_cell_margins(cell, top=row_pad[0], bottom=row_pad[1])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if zebra and r_idx % 2 == 1:
                set_cell_shading(cell, FILL_ZEBRA)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            if align_center and i in align_center:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(str(value))
            style_run(run, size=font_size, color=BODY, bold=(first_col_bold and i == 0))
    # Keep short tables on one page where possible.
    for row in table.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 1.0
    style_run(spacer.add_run(" "), size=4)
    return table


def h1(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    style_run(run, size=16, bold=True, color=INK)
    set_paragraph_border_bottom(p, color="000000", size=4, space=4)
    return p


def h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    style_run(run, size=13, bold=True, color=INK)
    return p


def h3(doc, text):
    p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    style_run(run, size=12, bold=True, italic=True, color=INK)
    return p


# ------------------------------------------------------------------ cover ----
def build_cover(doc):
    def line(text, size=12, bold=False, italic=False, before=0, after=0, spacing=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.0
        style_run(p.add_run(text), size=size, bold=bold, italic=italic, color=INK, spacing=spacing)
        return p

    line("UCS531 - Cloud Computing", size=14, bold=True, before=78)
    line("CloudDrop", size=26, bold=True, before=66, after=3)
    line("Serverless Document Sharing Platform", size=13)
    line("Submitted by:", size=13, bold=True, before=72, after=10)

    team = doc.add_table(rows=0, cols=2)
    team.alignment = WD_TABLE_ALIGNMENT.CENTER
    team.autofit = False
    set_table_layout_fixed(team)
    set_table_borders(team, color=None)
    widths = [Cm(3.8), Cm(5.0)]
    for i, w in enumerate(widths):
        team.columns[i].width = w
    members = [
        ("1024030691", "Priyam Goel"),
        ("1024030888", "Dev Kapla"),
        ("1024030734", "Ariha"),
    ]
    for roll, name in members:
        row = team.add_row()
        prevent_row_split(row)
        c0, c1 = row.cells
        c0.width = widths[0]
        c1.width = widths[1]
        for c in (c0, c1):
            set_cell_margins(c, top=30, bottom=30, left=0, right=0)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        p0.paragraph_format.line_spacing = 1.0
        style_run(p0.add_run(roll), size=12, color=INK)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing = 1.0
        style_run(p1.add_run(name), size=12, color=INK)

    line("Group: 3C75, BE Third Year, COE", size=11, before=16)
    line("Submitted to:", size=13, bold=True, before=64, after=6)
    line("Ms. Ishani Rana", size=12)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(42)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(str(ASSETS / "thapar-logo.png"), width=Cm(4.2))

    line("End-Semester Evaluation", size=12, before=30, after=2)
    line("Computer Science and Engineering Department", size=12, bold=True, after=2)
    line("Thapar Institute of Engineering and Technology, Patiala", size=12)


# ------------------------------------------------------------------ index ----
TOC_ENTRIES = [
    ("Abstract", 0),
    ("1. Introduction", 0),
    ("1.1 Background and Motivation", 1),
    ("1.2 Problem Statement", 1),
    ("1.3 Objectives", 1),
    ("1.4 Scope", 1),
    ("1.5 Report Organization", 1),
    ("2. Methodology", 0),
    ("2.1 System Architecture", 1),
    ("2.2 AWS Services", 1),
    ("2.3 Data Model", 1),
    ("2.4 Upload Workflow", 1),
    ("2.5 Share, Revoke, and Anonymous Download", 1),
    ("2.6 Security and Abuse Controls", 1),
    ("2.7 Implementation and Deployment", 1),
    ("2.8 Testing Methodology", 1),
    ("3. Results", 0),
    ("3.1 Deployment Outcome", 1),
    ("3.2 Functional Results", 1),
    ("3.3 Automated Test Results", 1),
    ("3.4 Security Verification", 1),
    ("3.5 Application Screenshots", 1),
    ("3.6 Limits and Cost", 1),
    ("3.7 Discussion", 1),
    ("4. Conclusion and Future Scope", 0),
    ("4.1 Conclusion", 1),
    ("4.2 Future Scope", 1),
    ("References", 0),
]


def build_index(doc, page_map: dict[str, str] | None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("INDEX"), size=16, bold=True, color=INK, spacing=0.8)

    rule = doc.add_paragraph()
    rule.paragraph_format.space_before = Pt(0)
    rule.paragraph_format.space_after = Pt(18)
    set_paragraph_border_bottom(rule, color="000000", size=4, space=1)

    for label, level in TOC_ENTRIES:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(16.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        p.paragraph_format.left_indent = Cm(0.8 if level else 0)
        p.paragraph_format.space_after = Pt(7)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(label)
        style_run(run, size=12 if level == 0 else 11.5, bold=(level == 0), color=INK)
        value = page_map.get(label, "—") if page_map else "—"
        num = p.add_run("\t" + str(value))
        style_run(num, size=11.5, bold=(level == 0), color=INK)


# ---------------------------------------------------------------- content ----
def abstract_glance(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    style_run(p.add_run("PROJECT INFORMATION"), size=10, bold=True, color=INK, spacing=0.6)

    rows = [
        ("Course", "UCS531 - Cloud Computing   |   Friday 1:50 PM"),
        ("Team", "Priyam Goel (1024030691)   |   Dev Kapla (1024030888)   |   Ariha (1024030734)"),
        ("Stack", "Cognito  |  API Gateway  |  Lambda  |  S3  |  DynamoDB  |  CloudFront"),
        ("Deployment", "ap-south-1  |  CloudFront HTTPS  |  stack clouddrop"),
    ]
    table = doc.add_table(rows=0, cols=2)
    table.autofit = False
    set_table_layout_fixed(table)
    set_table_borders(table, color="A6A6A6", size=4)
    widths = [Cm(3.4), Cm(13.6)]
    for i, w in enumerate(widths):
        table.columns[i].width = w
    for label, value in rows:
        row = table.add_row()
        prevent_row_split(row)
        c0, c1 = row.cells
        c0.width = widths[0]
        c1.width = widths[1]
        set_cell_shading(c0, FILL_SOFT)
        set_cell_margins(c0, top=85, bottom=85, left=120, right=120)
        set_cell_margins(c1, top=85, bottom=85, left=120, right=120)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        p0.paragraph_format.line_spacing = 1.0
        style_run(p0.add_run(label), size=10, bold=True, color=INK)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing = 1.0
        style_run(p1.add_run(value), size=10, color=BODY)


def build_content(doc):
    # Abstract
    h1(doc, "Abstract")
    body(doc,
         "CloudDrop is a serverless document-sharing platform that lets a signed-in owner upload a file, "
         "create a time-limited link, and revoke that link at any moment, while an anonymous recipient can "
         "open and download the file without an account. The system is built entirely from managed AWS "
         "services: Amazon Cognito provides invite-only authentication, Amazon API Gateway exposes an HTTP "
         "API protected by a JWT authorizer, AWS Lambda implements the business logic, Amazon S3 stores files "
         "in a private bucket, Amazon DynamoDB stores file and share metadata, and Amazon CloudFront hosts "
         "the React single-page application and the public share page.")
    body(doc,
         "Uploads use a pre-signed POST so the browser sends file bytes directly to S3 and they never pass "
         "through Lambda. Share links deliberately resolve through a CloudFront page and a public Lambda "
         "endpoint that re-validates the token, expiry, revocation state, and download count in DynamoDB "
         "before issuing a fresh 60-second S3 URL. This design makes revocation and expiry genuinely "
         "effective, which a raw pre-signed URL cannot offer. The implementation enforces file-type, "
         "per-file size, per-account storage, active-link, download-count, and expiry limits, and it keeps "
         "both buckets private.")
    body(doc,
         "The stack is deployed in the ap-south-1 region, the frontend is publicly reachable over HTTPS, all "
         "twelve backend unit tests pass, and end-to-end checks confirm upload, anonymous download, "
         "revocation, expiry, deletion, and user isolation. The project demonstrates a production-style "
         "serverless architecture at a cost below $0.05 for a normal demonstration month, with no server to "
         "patch, scale, or keep running.")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("Keywords: "), size=9.5, bold=True, color=INK)
    style_run(p.add_run("serverless computing; AWS; cloud storage; pre-signed URLs; access revocation; "
                        "Amazon Cognito; DynamoDB; S3; Lambda; CloudFront"),
              size=9.5, color=MUTED, italic=True)

    abstract_glance(doc)

    doc.add_page_break()

    # 1. Introduction
    h1(doc, "1. Introduction")

    h2(doc, "1.1 Background and Motivation")
    body(doc,
         "File sharing is a routine collaboration task, but the common shortcuts are poor security practice. "
         "Email attachments duplicate data and leave copies in inboxes; consumer drive links often default to "
         "permanent access; and a file placed in a public bucket is accessible to anyone who learns the URL. A "
         "useful sharing system should separate the two roles clearly: the owner is authenticated and "
         "accountable, while the recipient only needs a link. Access should be temporary by default, revocable "
         "on demand, and enforced on the server rather than merely hidden in the interface.")
    body(doc,
         "Cloud computing makes such a design practical without operating a server. Managed authentication, "
         "object storage, a NoSQL metadata store, function compute, and a content delivery network can be "
         "composed into an application that scales automatically and costs almost nothing at low volume. The "
         "project applies that model to a concrete problem and evaluates whether the resulting system behaves "
         "correctly under normal use and misuse.")

    h2(doc, "1.2 Problem Statement")
    body(doc,
         "Design and implement a document-sharing service in which an authenticated owner can upload a "
         "document and generate a link that expires after a chosen interval and can be revoked immediately. An "
         "unauthenticated recipient must be able to open the link, preview supported file types, and download "
         "the file, but only while the link is valid. Files must remain private in storage, a second account "
         "must not see or retrieve another user's files, and the implementation must run without any "
         "always-on server. The system must also remain inexpensive and simple enough to deploy reproducibly "
         "for a lab demonstration.")
    body(doc,
         "A central design constraint follows from the last requirement. A conventional pre-signed S3 URL is "
         "a signed capability: once it has been issued, S3 will honour it until it expires, and DynamoDB is "
         "never consulted. A system that wants real revocation therefore cannot hand the recipient a "
         "long-lived S3 URL. Every download has to pass through application code that checks the current state "
         "of the link first. This observation drove the architecture described in Section 2.")

    h2(doc, "1.3 Objectives")
    bullet(doc, "Invite-only authentication. ",
           "Create accounts through an administrator workflow and provide email/password sign-in with no "
           "public self-registration.")
    bullet(doc, "Private storage. ",
           "Keep uploaded files in a bucket with Block Public Access enabled, encryption at rest, and no "
           "direct public objects.")
    bullet(doc, "Owner workspace. ",
           "Allow the owner to upload, list, download, and delete files from a responsive dashboard.")
    bullet(doc, "Controllable sharing. ",
           "Create links with an expiry between five minutes and seven days, list active and past links, copy "
           "an active link again, and revoke a link immediately.")
    bullet(doc, "Anonymous recipient experience. ",
           "Serve a branded share page with the file name, size, expiry, and a preview where the type allows, "
           "plus a download button that works without an account.")
    bullet(doc, "Server-side enforcement. ",
           "Apply file-type, size, storage, active-link, download-count, and expiry limits in Lambda and "
           "DynamoDB rather than trusting the browser.")
    bullet(doc, "Revocation that is real. ",
           "Validate the link against DynamoDB on every page load and every download, and issue only a "
           "short-lived S3 URL after validation.")
    bullet(doc, "Near-zero operating cost. ",
           "Use managed services within their free allowances, provisioned DynamoDB capacity, and a small "
           "resource footprint for a demo-scale application.")
    bullet(doc, "Verifiable delivery. ",
           "Back the design with automated unit tests, an end-to-end flow against the deployed stack, and a "
           "manual security matrix.")

    h2(doc, "1.4 Scope")
    body(doc,
         "CloudDrop focuses on one-to-one sharing between an authenticated owner and an anonymous recipient. "
         "The implemented scope includes invite-only accounts, a 2 MB per-file limit, a 100 MB per-account "
         "storage cap, six allowed file types (PDF, PNG, JPG/JPEG, WEBP, TXT, and DOCX), a maximum of five "
         "active links per account, fifty downloads per link, and link lifetimes from five minutes to seven "
         "days. Files can be listed, downloaded, deleted, shared, and unshared. The public share page supports "
         "previews for images, PDFs, and plain text.")
    body(doc,
         "The following items are intentionally outside the scope: folder hierarchies and file versioning; "
         "collaborative editing; sharing with named users or teams; resumable or multipart uploads for very "
         "large files; a mobile or desktop sync client; antivirus scanning, OCR, or thumbnail generation; "
         "billing and enterprise single sign-on. These features would add cost and complexity without "
         "strengthening the core demonstration of authenticated upload, anonymous access, expiry, and "
         "revocation.")

    h2(doc, "1.5 Report Organization")
    body(doc,
         "Section 2 explains the methodology: the architecture, the AWS services, the data model, the upload "
         "and sharing workflows, the security controls, the implementation and deployment process, and the "
         "test strategy. Section 3 reports the deployed result, the automated and security test outcomes, "
         "application screenshots, the enforced limits, the cost position, and the main engineering "
         "observations. Section 4 concludes the report and lists future work.")

    # 2. Methodology
    h1(doc, "2. Methodology")
    body(doc,
         "CloudDrop was developed as infrastructure as code and delivered in five stages: architecture and "
         "threat modelling; data and API design; implementation of the backend and frontend; deployment to "
         "AWS; and verification through unit tests, end-to-end checks, and a manual security matrix. This "
         "section describes each stage and the reasoning behind the important design choices.")

    h2(doc, "2.1 System Architecture")
    body(doc,
         "The system uses a fully managed, event-driven architecture with no EC2 instance, container, or "
         "database server (Figure 1). The React single-page application is stored in a private S3 bucket and "
         "delivered by CloudFront through Origin Access Control. Cognito issues a short-lived ID token when "
         "the owner signs in. The browser sends that token as a Bearer credential to API Gateway, whose JWT "
         "authorizer validates it before invoking a Lambda function. Three Lambda functions divide the "
         "responsibilities: files handles upload preparation, completion, listing, owner download, and "
         "deletion; shares handles link creation, listing, and revocation; and public-download serves the "
         "anonymous share page and its download URL.")

    body(doc,
         "Two architectural decisions distinguish CloudDrop from a naive implementation. First, uploads do "
         "not pass through Lambda. API Gateway and Lambda have payload limits, and proxying file bytes adds "
         "latency and cost, so Lambda issues a pre-signed POST and the browser uploads directly to the "
         "private bucket. Second, the share link is not a pre-signed S3 URL. It is a CloudFront page at "
         "/s/{token}; the page asks a public Lambda endpoint for metadata, and the download button causes "
         "Lambda to re-check DynamoDB and issue a fresh 60-second URL. Both decisions are examined in "
         "Sections 2.4 and 2.5.")

    add_figure(doc, ASSETS / "architecture-report-bw.png", 15.2,
               "Figure 1. CloudDrop architecture on AWS. Solid arrows are control-plane calls; dashed paths "
               "carry file bytes directly between the browser and S3.")

    h2(doc, "2.2 AWS Services")
    body(doc,
         "Table 1 summarizes the services in the deployed stack and the responsibility of each. Every "
         "component is regional to ap-south-1 except CloudFront and IAM, which are global.")
    table_caption(doc, "Table 1. AWS services used in CloudDrop.")
    make_table(doc,
               ["Service", "Configuration", "Responsibility"],
               [
                   ["Amazon Cognito", "User pool with an SPA app client; email sign-in; no client secret; "
                                      "ID-token TTL of one hour; sign-up disabled",
                    "Invite-only identity and token issuance"],
                   ["Amazon API Gateway", "HTTP API, JWT authorizer, CORS for the CloudFront and localhost "
                                         "origins, stage throttling at 10 req/s with a burst of 20",
                    "Routes authenticated and public requests"],
                   ["AWS Lambda", "Three Node.js 22 functions on arm64, 256 MB, 10-second timeout, bundled "
                                  "with esbuild",
                    "Files, shares, and anonymous download logic"],
                   ["Amazon S3", "Two private buckets (files and frontend), Block Public Access, SSE-S3, "
                                 "CORS, lifecycle rule for incomplete uploads",
                    "Object storage for documents and the built SPA"],
                   ["Amazon DynamoDB", "Single table with four GSIs, provisioned 5 RCU / 5 WCU, TTL "
                                       "attribute",
                    "File and share metadata, token lookup, counters"],
                   ["Amazon CloudFront", "Distribution with OAC to the frontend bucket, HTTPS, SPA fallback "
                                         "to index.html",
                    "Hosts the SPA and the public share page"],
                   ["CloudWatch and Budgets", "7–14 day log retention; $0.01 and $1 budget alerts",
                    "Observability and cost guardrails"],
               ],
               widths_cm=[3.5, 8.2, 5.3],
               font_size=8.3,
               first_col_bold=True)
    caption(doc, "The stack is defined in a single AWS SAM template (template.yaml).", before=1, after=8)

    h2(doc, "2.3 Data Model")
    body(doc,
         "CloudDrop uses one DynamoDB table with a single-table design. A file and its shares are separate "
         "items, distinguished by their partition-key prefixes and a common META sort key. The important "
         "attributes are listed in Table 2. Four global secondary indexes support the access patterns: "
         "OwnerIndex lists a user's files newest first, TokenIndex resolves a public token hash to its share, "
         "FileSharesIndex lists the links created for one file, and OwnerSharesIndex counts the active links "
         "owned by an account.")
    table_caption(doc, "Table 2. Principal DynamoDB items and attributes.")
    make_table(doc,
               ["Item", "Partition key", "Sort key", "Key attributes"],
               [
                   ["File", "FILE#<fileId>", "META",
                    "ownerSub, name, size, contentType, s3Key, status (PENDING or READY), createdAt"],
                   ["Share", "SHARE#<shareId>", "META",
                    "tokenHash, fileId, ownerSub, createdAt, expiresAt, revoked, downloadCount, "
                    "maxDownloads, ttl"],
               ],
               widths_cm=[1.7, 3.6, 1.9, 9.8],
               font_size=8.3,
               first_col_bold=True)
    body(doc,
         "The public link contains a 256-bit random token encoded as 43 URL-safe characters. DynamoDB stores "
         "the SHA-256 hash of the token for lookup and also the raw token so the authenticated owner can "
         "re-copy an active link. The table is private and encrypted at rest, and the raw token is never "
         "returned to a public caller. The TTL attribute is set to seven days after expiry, but it is only a "
         "cleanup mechanism: because DynamoDB TTL deletion can lag by up to 48 hours, the public Lambda "
         "always compares expiresAt with the current server time and checks revoked explicitly. TTL is not "
         "treated as the security control.")

    h2(doc, "2.4 Upload Workflow")
    body(doc,
         "The upload path is a four-step handshake between the browser, Lambda, and S3:")
    bullet(doc, "1. Request an upload. ",
           "The SPA calls POST /files with the file name, size, and declared content type. Lambda validates "
           "the extension and MIME type together, checks the account's 100 MB storage total, writes a "
           "PENDING file record, and returns a pre-signed POST valid for five minutes.")
    bullet(doc, "2. Upload directly. ",
           "The browser posts the file straight to S3. The pre-signed policy includes a content-length-range "
           "condition, so S3 itself rejects an object that exceeds the 2 MB limit. The upload is performed "
           "with XMLHttpRequest so the interface can show progress.")
    bullet(doc, "3. Complete the upload. ",
           "The SPA calls POST /files/{fileId}/complete. Lambda performs a HeadObject request, checks the "
           "actual size and content type, and only then marks the record READY. A rejected object is removed.")
    bullet(doc, "4. Use the file. ",
           "The dashboard lists READY files through OwnerIndex. A download or share request for a PENDING "
           "record is refused with 409, so an interrupted upload never appears as a usable document.")
    body(doc,
         "This design avoids the 6 MB synchronous payload limit of Lambda, keeps large byte streams off the "
         "API tier, and lets S3 enforce the size condition even if a client ignores the browser-side check. "
         "The server still repeats every validation because a malicious client can call the API directly.")

    h2(doc, "2.5 Share, Revoke, and Anonymous Download")
    body(doc,
         "Creating a share is an authenticated call to POST /files/{fileId}/shares with an expiry in seconds. "
         "The default is one hour; the accepted range is 300 seconds to 604,800 seconds. Lambda verifies that "
         "the file belongs to the caller and is READY, counts the account's active links, and refuses the "
         "request if five are already active. It then generates a token, stores its hash, stores the raw "
         "token for the owner, and returns a URL of the form https://<distribution>.cloudfront.net/s/<token>.")
    body(doc,
         "When a recipient opens that URL, CloudFront serves the SPA, which calls the public endpoint GET "
         "/public/shares/{token}. The public Lambda hashes the token, resolves it through TokenIndex, and "
         "checks that the file is READY, the link is not revoked, the expiry has not passed, and the download "
         "count is below the cap. It returns only display metadata and a five-minute preview URL. Clicking "
         "Download calls GET /public/shares/{token}/download, which repeats the checks, increments the "
         "download counter atomically, and returns a fresh S3 URL valid for 60 seconds. Expired, revoked, "
         "deleted, or exhausted links return HTTP 410 with a human-readable page rather than raw JSON.")
    body(doc,
         "Revocation is a DELETE /shares/{shareId} call. Lambda loads the share, confirms that the caller "
         "owns it, and sets revoked to true. The next page load or download fails immediately because the "
         "state is read on every request. The 60-second lifetime of the final URL is a deliberate residual "
         "window: a recipient who has just started a download can finish it, but a copied URL becomes "
         "useless almost immediately.")
    body(doc,
         "The public route intentionally has no JWT authorizer, because the recipient has no account. The "
         "legacy route GET /s/{token} still performs a direct 302 redirect to S3 for compatibility, but the "
         "product uses the CloudFront share page. The public Lambda responses are sent with Cache-Control: "
         "no-store and Referrer-Policy: no-referrer so that a token does not leak through caches or "
         "third-party requests.")

    h2(doc, "2.6 Security and Abuse Controls")
    body(doc,
         "Security is enforced at several layers rather than in the interface alone. Table 3 groups the main "
         "controls by the risk they address.")
    table_caption(doc, "Table 3. Security controls and their implementation.")
    make_table(doc,
               ["Risk", "Control"],
               [
                   ["Unauthenticated API access", "Cognito JWT authorizer on every owner route; missing or "
                                                   "expired tokens receive 401"],
                   ["Cross-account data access", "Every file and share query is scoped to the caller's "
                                                  "Cognito sub; a foreign file ID returns 404, not 403, to "
                                                  "avoid enumeration"],
                   ["Public object exposure", "Both buckets block public access; the frontend is reachable "
                                              "only through CloudFront with OAC; unsigned object URLs "
                                              "return 403"],
                   ["Oversized or disguised uploads", "Extension and MIME type must agree; S3 enforces a "
                                                      "content-length-range condition; Lambda verifies the "
                                                      "object with HeadObject before marking it READY"],
                   ["Link guessing and leakage", "256-bit random tokens; only the SHA-256 hash is indexed; "
                                                 "tokens are excluded from logs; no-store and no-referrer on "
                                                 "public responses"],
                   ["Abuse and cost runaway", "2 MB per file, 100 MB per account, 5 active links, 50 "
                                              "downloads per link, expiry capped at 7 days, API throttling, "
                                              "and budget alerts"],
                   ["Excessive privilege", "Per-function IAM roles limited to the required bucket prefix, "
                                           "table, and indexes; no root access keys"],
               ],
               widths_cm=[4.4, 12.6],
               font_size=8.3,
               first_col_bold=True)
    body(doc,
         "Input validation is centralized in a shared library. File names are trimmed, length-limited to 200 "
         "characters, and rejected if they contain slashes or control characters. Object keys are sanitized "
         "and stored under uploads/<ownerSub>/<fileId>/<safeName>, so a crafted name cannot escape its "
         "prefix. Error bodies use stable machine-readable codes with human-readable messages and never "
         "include bucket names, S3 keys, stack traces, or tokens.")

    h2(doc, "2.7 Implementation and Deployment")
    body(doc,
         "The backend is written in TypeScript for Node.js 22 and bundled with esbuild into one artifact per "
         "function. The frontend is React with Vite and TypeScript, using the Cognito SDK for SRP sign-in and "
         "a small typed API client. Infrastructure is described in a single AWS SAM template that creates "
         "Cognito, both S3 buckets, the CloudFront distribution, the DynamoDB table and indexes, the three "
         "Lambda functions, the HTTP API, and the supporting IAM roles, logs, and outputs.")
    body(doc,
         "Deployment is reproducible from the repository. The backend is installed, built, and tested with "
         "npm; sam validate and sam deploy create or update the stack; a seed script creates the demo users "
         "from passwords supplied through environment variables; and a frontend script reads the stack "
         "outputs, builds the SPA with the API URL and Cognito identifiers, uploads it to the frontend bucket, "
         "and invalidates the CloudFront cache. Passwords and .env files are never committed. The demo "
         "accounts are owner@clouddrop.demo and viewer@clouddrop.demo; the second exists specifically to "
         "prove that one account cannot see another account's files.")
    body(doc,
         "The deployed stack is named clouddrop and runs in ap-south-1. The frontend is served from "
         "https://d13wnhzzpv7mpv.cloudfront.net and the API from "
         "https://8051j2i736.execute-api.ap-south-1.amazonaws.com/prod. A deployment script makes the "
         "frontend release repeatable, and the SAM template is the single source of truth for the cloud "
         "resources.")

    h2(doc, "2.8 Testing Methodology")
    body(doc,
         "Verification used three complementary layers. The unit suite, written with Vitest, targets the "
         "pure logic that is easiest to get subtly wrong: token generation, hashing, expiry boundaries, "
         "ownership checks, filename sanitization, and request validation. The end-to-end suite runs against "
         "the deployed stack: sign in as the owner, upload a small PDF, confirm READY, list the file, create "
         "a short-lived link, open it without authentication, download it, revoke it, confirm 410, wait for "
         "expiry, confirm 410 again, sign in as the second user, confirm isolation, and delete the file.")
    body(doc,
         "The manual security matrix covers the cases an automated happy-path test can miss: an unsigned S3 "
         "object URL, a missing or expired JWT, a tampered file ID, a malformed or oversized token, a "
         "revoked and an expired link, an unknown CORS origin, and the absence of secrets in the repository. "
         "Non-functional checks confirm a 2 MB upload and download, the fiftieth download succeeding and the "
         "fifty-first returning 410, a cold start of roughly three seconds on the public path, and logs that "
         "contain request IDs but no tokens, JWTs, or file contents.")
    body(doc,
         "The backend suite was re-run for this report on 26 November 2026. All twelve tests in two files "
         "passed in 1.44 seconds under Vitest 2.1.9.")

    doc.add_page_break()

    # 3. Results
    h1(doc, "3. Results")
    body(doc,
         "The system is deployed and usable end to end. This section records the deployment details, the "
         "functional and security outcomes, the automated test results, the interface, the enforced "
         "operational limits, the cost position, and the engineering lessons that emerged.")

    h2(doc, "3.1 Deployment Outcome")
    body(doc, "Table 4 lists the identifiers and endpoints of the live deployment used for the demonstration.")
    table_caption(doc, "Table 4. Deployed CloudDrop environment.")
    make_table(doc,
               ["Item", "Value"],
               [
                   ["Region", "ap-south-1 (Mumbai)"],
                   ["Stack", "clouddrop (AWS SAM / CloudFormation)"],
                   ["Frontend", "https://d13wnhzzpv7mpv.cloudfront.net"],
                   ["API base URL", "https://8051j2i736.execute-api.ap-south-1.amazonaws.com/prod"],
                   ["Demo accounts", "owner@clouddrop.demo and viewer@clouddrop.demo (invite-only)"],
                   ["Deployed", "2 November 2026"],
               ],
               widths_cm=[3.4, 13.6],
               font_size=8.8,
               first_col_bold=True)
    body(doc,
         "The frontend is served over HTTPS from CloudFront, and the API is reachable only through API "
         "Gateway. No compute instance, container, or database server is running. The stack can be recreated "
         "from a clean account with the README, the SAM template, and the two deployment scripts.")

    h2(doc, "3.2 Functional Results")
    body(doc,
         "Table 5 maps each required capability to the observed behaviour in the deployed environment. Every "
         "item passed; the share page, preview, anonymous download, revocation, expiry, and user-isolation "
         "flows were exercised against the live stack rather than a local mock.")
    table_caption(doc, "Table 5. Functional verification against the deployed stack.")
    make_table(doc,
               ["Capability", "Expected behaviour", "Result"],
               [
                   ["Invite-only sign-in", "Administrator-created account signs in; no public sign-up", "Pass"],
                   ["File upload", "2 MB PDF uploads directly to private S3 and becomes READY", "Pass"],
                   ["Owner workspace", "Uploaded file appears in the owner's list with size and date", "Pass"],
                   ["User isolation", "Second account sees no files; foreign file ID returns 404", "Pass"],
                   ["Share creation", "Link created with 5-minute to 7-day expiry; active link can be copied",
                    "Pass"],
                   ["Anonymous share page", "File name, size, expiry, and preview open without login", "Pass"],
                   ["Anonymous download", "Download button returns a working 60-second URL", "Pass"],
                   ["Revocation", "Next page load or download after revoke returns 410", "Pass"],
                   ["Expiry", "Link stops working after expiresAt and shows an expired page", "Pass"],
                   ["Private bucket", "Raw S3 object URL without a signature returns 403", "Pass"],
                   ["Delete", "File and its links stop working after deletion", "Pass"],
               ],
               widths_cm=[4.3, 10.4, 2.3],
               font_size=8.2,
               first_col_bold=True,
               align_center={2})
    body(doc,
         "The share page and the dashboard are the two visible surfaces of the design. The dashboard keeps "
         "the limits in front of the user, shows storage usage and active-link count, and exposes copy, "
         "download, share, and revoke actions in one row. The recipient page strips the workspace down to a "
         "single card: file identity, expiry, preview, and one download button. Errors such as expired, "
         "revoked, deleted, and malformed links are rendered as product pages, not as raw API JSON.")

    h2(doc, "3.3 Automated Test Results")
    body(doc,
         "The backend suite contains twelve tests across two files. All twelve passed in 1.44 seconds. Table 6 "
         "summarizes the coverage.")
    table_caption(doc, "Table 6. Backend unit test summary.")
    make_table(doc,
               ["Test file", "Tests", "What is verified"],
               [
                   ["tests/tokens.test.ts", "4",
                    "Token length and URL-safe alphabet, hash stability and divergence, valid and invalid "
                    "token formats"],
                   ["tests/validation.test.ts", "8",
                    "File-name rules, size bounds, extension/MIME agreement, allowed types, expiry bounds, "
                    "object-name sanitization"],
               ],
               widths_cm=[4.4, 1.6, 11.0],
               font_size=8.6,
               first_col_bold=True,
               align_center={1})
    body(doc,
         "These tests concentrate on the code where a mistake would quietly weaken a security property. For "
         "example, a token that is too short or not URL-safe is rejected before it can reach DynamoDB; an "
         "expiry outside the allowed range is refused rather than silently clamped; and a file whose "
         "extension and declared MIME type disagree is rejected even if the extension alone is allowed. "
         "The tests do not replace the end-to-end checks, but they make regressions in the pure logic cheap "
         "to catch.")

    h2(doc, "3.4 Security Verification")
    body(doc,
         "Table 7 records the adversarial checks. The expected result in each case is a denial, not a "
         "successful request, and each denial was observed on the deployed system.")
    table_caption(doc, "Table 7. Manual security matrix.")
    make_table(doc,
               ["Test", "Expected result", "Observed"],
               [
                   ["Call an owner route with no JWT or an expired JWT", "401 Unauthorized", "Pass"],
                   ["Request another user's file by ID", "404 Not Found", "Pass"],
                   ["Open a raw S3 object URL without a signature", "403 Forbidden", "Pass"],
                   ["Open a revoked share link", "410 Gone", "Pass"],
                   ["Open a link after its expiry", "410 Gone", "Pass"],
                   ["Submit a malformed or wrong-length token", "400 or 404, no stack trace", "Pass"],
                   ["Call the API from an unlisted CORS origin", "Browser request blocked", "Pass"],
                   ["Search the repository and logs for credentials or tokens", "None present", "Pass"],
               ],
               widths_cm=[8.0, 6.2, 2.8],
               font_size=8.4,
               align_center={2})
    body(doc,
         "Two results deserve emphasis. First, the private-bucket check is not a UI restriction: the object "
         "URL fails because the bucket has no public policy, and a pre-signed URL is a signed request rather "
         "than a public object. Second, the revoked and expired cases fail with 410 on the very next request "
         "because the public Lambda reads the live DynamoDB state. Neither outcome would hold if the share "
         "link were a long-lived S3 URL.")

    h2(doc, "3.5 Application Screenshots")
    body(doc,
         "Figures 2 to 4 show the deployed interface at each stage of the flow. The landing page combines the "
         "product proposition with the invite-only sign-in form. The workspace exposes upload, storage, "
         "active-link usage, and the file list. The recipient page shows a shared text file with its expiry "
         "and a single download action, with no account controls.")
    add_figure(doc, ASSETS / "landing-bw.png", 15.0,
               "Figure 2. Landing page and invite-only sign-in.")
    add_figure(doc, ASSETS / "dashboard-bw.png", 14.0,
               "Figure 3. Owner workspace with upload, usage, and file controls.")
    add_figure(doc, ASSETS / "share-bw.png", 14.0,
               "Figure 4. Anonymous share page with preview and a server-validated download button.")

    h2(doc, "3.6 Limits and Cost")
    body(doc,
         "The limits in Table 8 are enforced server-side. They keep the demo inside the free allowances and "
         "bound the damage from a misbehaving client or a leaked link.")
    table_caption(doc, "Table 8. Enforced application limits.")
    make_table(doc,
               ["Limit", "Value"],
               [
                   ["Accounts", "Invite-only; created by an administrator"],
                   ["File size", "2 MB per file"],
                   ["Storage per account", "100 MB"],
                   ["Allowed file types", "PDF, PNG, JPG/JPEG, WEBP, TXT, DOCX"],
                   ["Link expiry", "5 minutes to 7 days (default 1 hour)"],
                   ["Active links per account", "5"],
                   ["Downloads per link", "50"],
                   ["Download URL lifetime", "60 seconds"],
                   ["Preview URL lifetime", "5 minutes"],
                   ["API throttling", "10 requests/second, burst 20"],
               ],
               widths_cm=[6.8, 10.2],
               font_size=8.6,
               first_col_bold=True)
    body(doc,
         "The cost profile follows directly from the service choices in Table 1. Lambda uses the always-free "
         "request allowance, DynamoDB runs at provisioned 5 RCU / 5 WCU (25 units including indexes), S3 "
         "stores only small demo files, CloudFront uses the always-free tier, Cognito is free at this scale, "
         "and API Gateway is metered by request. The expected bill is $0.00 on a new Free-plan account and "
         "well under $0.05, usually under $0.01, for a normal month on an older pay-as-you-go account.")
    body(doc,
         "Cost guardrails are part of the design rather than an afterthought: no NAT gateway, EC2, RDS, WAF, "
         "Route 53 hosted zone, customer-managed KMS key, X-Ray tracing, or provisioned concurrency; SSE-S3 "
         "instead of SSE-KMS; HTTP APIs instead of REST APIs; seven-to-fourteen-day log retention; a $0.01 "
         "budget alert; and a cleanup procedure that empties both buckets, disables and deletes the "
         "CloudFront distribution, and runs sam delete. Budgets are alerts, not hard caps, so cleanup is the "
         "real spending control.")

    h2(doc, "3.7 Discussion")
    body(doc,
         "The most important result is architectural rather than visual. A share link is a capability, and "
         "a capability that is handed directly to S3 cannot be withdrawn. CloudDrop therefore treats the "
         "link as a reference to server-side state: the URL identifies a token, the token resolves to a "
         "record, and the record decides whether the download may proceed. This is why revocation and expiry "
         "work on the next request, and why a copied download URL is useful for at most sixty seconds.")
    body(doc,
         "The second result is that moving bytes out of the request path simplifies everything else. Direct "
         "uploads avoid Lambda payload limits and keep the API tier small, while S3 enforces the size "
         "condition and Lambda confirms the object with HeadObject before the file becomes usable. The "
         "trade-off is a two-step state machine (PENDING then READY), which is visible in the data model and "
         "must be respected by every read path.")
    body(doc,
         "The third result is that DynamoDB TTL is a cleanup feature, not an access-control feature. Because "
         "deletion can lag by up to 48 hours, the public handler always checks expiresAt and revoked. The "
         "same reasoning applies to counters: the download cap is checked in code and incremented "
         "atomically, and the link cap is counted from the owner index before a new link is issued. These "
         "checks are cheap at demo scale and would remain necessary at any scale.")
    body(doc,
         "The main limitations are the 2 MB file cap, a single region, provisioned capacity that favours "
         "predictable low cost over burst throughput, and the absence of malware scanning or an audit trail "
         "of downloads. These are acceptable for a lab demonstration and are the natural starting points for "
         "the future work in Section 4.2. The system does not attempt to replace a full document management "
         "product; it demonstrates, end to end, that a small set of managed services can deliver "
         "authenticated upload, anonymous access, expiry, revocation, and isolation with a credible security "
         "story and a near-zero bill.")

    # 4. Conclusion
    h1(doc, "4. Conclusion and Future Scope")

    h2(doc, "4.1 Conclusion")
    body(doc,
         "CloudDrop set out to build a document-sharing service in which access is temporary by default, "
         "revocable on demand, and safe for an anonymous recipient, without operating a server. The deployed "
         "system meets that goal. An invite-only owner can sign in, upload a file directly to private S3, "
         "list and manage it, create a link with a chosen expiry, copy an active link again, and revoke it. A "
         "recipient can open the link in a clean browser, see the file details and a preview, and download "
         "the file without an account. Expired, revoked, deleted, malformed, and exhausted links fail "
         "cleanly with 410 or 404, and a second account cannot see or retrieve the first account's files.")
    body(doc,
         "The implementation is small but production-shaped. It uses infrastructure as code, least-privilege "
         "roles, private buckets, a JWT authorizer, server-side validation, rate limiting, budget alerts, and "
         "a repeatable frontend deployment. The backend suite passes twelve of twelve tests, the end-to-end "
         "flow and the manual security matrix pass against the live stack, and the expected operating cost is "
         "below $0.05 for a demo month. The project also produced a reusable lesson: a pre-signed URL is not "
         "a revocable permission. Revocation only becomes real when every access is checked against current "
         "state, and the 60-second download URL is the compromise that makes that check practical.")
    body(doc,
         "From a learning perspective, the project connected the individual AWS services into one coherent "
         "system. Cognito, API Gateway, Lambda, DynamoDB, S3, and CloudFront each solve a narrow problem; the "
         "interesting work is in the contracts between them, the state machine for an upload, and the "
         "decision about where a security check must live. Those decisions, rather than the amount of code, "
         "determine whether the resulting service behaves correctly when a link is revoked or a client "
         "misbehaves.")

    h2(doc, "4.2 Future Scope")
    bullet(doc, "Password-protected and recipient-bound links. ",
           "Add an optional password hash to the share record and, for stronger binding, restrict a link to "
           "a specific email address or domain. The public page would verify the additional claim before "
           "issuing the download URL.")
    bullet(doc, "Email delivery. ",
           "Send links through Amazon SES with a branded message and a short note from the owner, and keep a "
           "delivery log separate from the link metadata.")
    bullet(doc, "Larger and resumable uploads. ",
           "Move from a single pre-signed POST to S3 multipart uploads with resumable chunks, then raise the "
           "per-file limit while keeping the storage cap and the cost guardrails.")
    bullet(doc, "Malware scanning and content safety. ",
           "Scan new objects with GuardDuty Malware Protection for S3 or a ClamAV Lambda, quarantine "
           "positives, and expose a clean or blocked status to the owner.")
    bullet(doc, "Audit trail and owner analytics. ",
           "Record each download with a timestamp, coarse location, and user agent, then show per-link "
           "activity and revoke links automatically on suspicious patterns.")
    bullet(doc, "Custom domain and edge protection. ",
           "Add a custom domain with ACM and Route 53, put AWS WAF in front of CloudFront and the API, and "
           "apply stricter rate limits to the public routes.")
    bullet(doc, "CI/CD and observability. ",
           "Add a GitHub Actions pipeline using OIDC to deploy without long-lived keys, run the unit and "
           "end-to-end suites on every change, and publish Lambda errors, latency, and throttle metrics to a "
           "dashboard.")
    bullet(doc, "Collaboration features. ",
           "Introduce folders, file versioning, named-recipient sharing, and team workspaces. These require "
           "a richer authorization model but build naturally on the existing owner and share records.")
    body(doc,
         "These extensions are deliberately ordered by value per unit of complexity. Password protection and "
         "email delivery improve the core sharing experience; scanning and audit improve trust; custom "
         "domains and CI/CD improve operations. None of them requires discarding the present architecture, "
         "which is a useful sign that the original boundaries were drawn correctly.")

    # References
    h1(doc, "References")
    refs = [
        "Amazon Web Services. \"Sharing objects with pre-signed URLs.\" Amazon S3 User Guide. "
        "https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html",
        "Amazon Web Services. \"JWT authorizers for HTTP APIs.\" Amazon API Gateway Developer Guide. "
        "https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html",
        "Amazon Web Services. \"What is Amazon Cognito?\" Amazon Cognito Developer Guide. "
        "https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html",
        "Amazon Web Services. \"Expiring items by using DynamoDB Time to Live (TTL).\" Amazon DynamoDB "
        "Developer Guide. https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html",
        "Amazon Web Services. \"Restricting access to an Amazon S3 origin with CloudFront Origin Access "
        "Control.\" Amazon CloudFront Developer Guide. "
        "https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html",
        "Amazon Web Services. \"AWS Lambda quotas.\" AWS Lambda Developer Guide. "
        "https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html",
        "CloudDrop project repository. README, PLAN, SAM template, backend tests, and deployment scripts. "
        "Thapar Institute of Engineering & Technology, 2026.",
    ]
    for i, ref in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.1
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style_run(p.add_run(f"[{i}]  "), size=10, bold=True, color=INK)
        style_run(p.add_run(ref), size=10, color=BODY)


# ------------------------------------------------------------------- main ----
def build(page_map=None, out_path: Path = HERE / "CloudDrop_Report.docx"):
    doc = Document()

    # Base styles
    normal = doc.styles["Normal"]
    normal.font.name = SERIF
    normal.font.size = Pt(12)
    normal.font.color.rgb = BODY
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.5
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), SERIF)
    rfonts.set(qn("w:hAnsi"), SERIF)
    rfonts.set(qn("w:eastAsia"), SERIF)

    for name in ("Heading 1", "Heading 2", "Heading 3"):
        st = doc.styles[name]
        st.font.name = SERIF
        st.font.color.rgb = INK
        st.font.bold = True

    sec1 = doc.sections[0]
    set_page(sec1)
    set_page_border(sec1)
    build_cover(doc)

    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page(sec2)
    set_page_border(sec2, color=None)
    sec2.header.is_linked_to_previous = False
    sec2.footer.is_linked_to_previous = False
    build_index(doc, page_map)

    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page(sec3)
    set_page_border(sec3, color=None)
    sec3.header.is_linked_to_previous = False
    sec3.footer.is_linked_to_previous = False
    add_page_number_start(sec3, 1)

    # Header
    hp = sec3.header.paragraphs[0]
    hp.style = doc.styles["Normal"]
    hp.paragraph_format.space_after = Pt(2)
    hp.paragraph_format.tab_stops.clear_all()
    hp.paragraph_format.tab_stops.add_tab_stop(CONTENT_W, WD_TAB_ALIGNMENT.RIGHT)
    style_run(hp.add_run("CloudDrop - Lab Project Report"), size=9, color=MUTED)
    style_run(hp.add_run("\tUCS531: Cloud Computing"), size=9, color=MUTED)
    set_paragraph_border_bottom(hp, color="808080", size=4, space=3)

    # Footer
    fp = sec3.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(2)
    style_run(fp.add_run("Page "), size=10, color=INK)
    add_field(fp, "PAGE")
    style_run(fp.add_run(""), size=10, color=INK)

    build_content(doc)

    props = doc.core_properties
    props.title = "CloudDrop: Serverless Document Sharing Platform"
    props.subject = "UCS531 Cloud Computing — Lab Project Report"
    props.author = "Priyam Goel, Dev Kapla, Ariha"
    props.keywords = "serverless, AWS, cloud, S3, Lambda, DynamoDB, Cognito, CloudFront"
    props.comments = "Lab project report submitted to Ms. Ishani Rana"

    doc.save(str(out_path))
    return out_path


if __name__ == "__main__":
    page_map = None
    if len(sys.argv) > 1:
        map_file = Path(sys.argv[1])
        if map_file.exists():
            page_map = json.loads(map_file.read_text(encoding="utf-8"))
    out = build(page_map)
    print(out)
