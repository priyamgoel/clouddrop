#!/usr/bin/env python3
"""Build the formal CloudDrop project proposal (DOCX)."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
LOGO = HERE.parent / "report" / "assets" / "thapar-logo.png"
FONT = "Times New Roman"
INK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x44, 0x44, 0x44)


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


def body(doc, text, size=11.5, space_after=5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.color.rgb = INK
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = INK
    border(p, color="000000", size=4, space=2)
    return p


def bullet(doc, lead, text, size=11.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.4)
    run = p.add_run(lead)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = True
    run.font.color.rgb = INK
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.color.rgb = INK
    return p


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(11.5)
    normal.font.color.rgb = INK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)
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
    run = footer.add_run("CloudDrop  ·  Project Proposal  ·  ")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    add_page_number(footer)

    # Title block
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(LOGO), width=Cm(3.2))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run("UCS531 - Cloud Computing")
    run.font.name = FONT
    run.font.size = Pt(12)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run("PROJECT PROPOSAL")
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True
    run.font.color.rgb = GRAY

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run("CloudDrop")
    run.font.name = FONT
    run.font.size = Pt(24)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("Serverless Document Sharing Platform")
    run.font.name = FONT
    run.font.size = Pt(13)

    meta = doc.add_table(rows=3, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta.autofit = False
    table_borders(meta, color="808080")
    widths = (Cm(3.4), Cm(12.8))
    for i, w in enumerate(widths):
        meta.columns[i].width = w
    rows = [
        ("Submitted by", "Priyam Goel (1024030691)  ·  Dev Kapla (1024030888)  ·  Ariha (1024030734)"),
        ("Submitted to", "Ms. Ishani Rana"),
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
        run.font.size = Pt(10)
        run.font.bold = True
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        run = p1.add_run(value)
        run.font.name = FONT
        run.font.size = Pt(10)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    border(p, color="000000", size=4, space=1)

    # 1. Introduction
    h1(doc, "1. Introduction and Motivation")
    body(doc,
         "CloudDrop is a serverless document-sharing platform that provides controlled, time-limited access to "
         "private files. It addresses a simple but common need: an authenticated owner wants to share a document "
         "with someone who does not have an account, without making the file public or leaving a link active "
         "forever. The project is implemented entirely with managed AWS services and is intended to demonstrate a "
         "production-style serverless design rather than a file-hosting prototype.")

    # 2. Problem statement
    h1(doc, "2. Problem Statement")
    body(doc,
         "Conventional sharing tools make access difficult to withdraw. Email attachments leave copies in "
         "inboxes; consumer drive links often default to permanent access; and a public bucket turns the URL "
         "into the only credential. A pre-signed S3 URL is equally unsuitable for revocation: once S3 signs it, "
         "S3 will honour it until expiry without consulting the application database. Running a server for "
         "occasional uploads adds cost, patching, and idle capacity.")
    body(doc,
         "The project addresses the gap between convenience and control: a share must expire, be revocable on "
         "demand, and remain inaccessible to anyone who does not hold a valid link. The owner must remain "
         "accountable, while the recipient should need nothing more than the link. Every access decision must be "
         "enforced on the server rather than merely hidden in the interface.")

    # 3. Objectives
    h1(doc, "3. Objectives")
    bullet(doc, "Invite-only authentication. ",
           "Provide administrator-created Cognito accounts with email/password sign-in and no public sign-up.")
    bullet(doc, "Private storage. ",
           "Store files in an S3 bucket with Block Public Access, SSE-S3 encryption, and direct pre-signed uploads "
           "limited to 2 MB per file.")
    bullet(doc, "Owner workspace. ",
           "Allow the owner to upload, list, download, delete, share, and revoke files from a responsive dashboard.")
    bullet(doc, "Controllable sharing. ",
           "Create links with an expiry from five minutes to seven days, list active and past links, copy an "
           "active link again, and revoke a link immediately.")
    bullet(doc, "Anonymous recipient access. ",
           "Serve a branded share page with the file name, size, expiry, preview, and a download button that "
           "works without an account.")
    bullet(doc, "Server-side enforcement. ",
           "Enforce file-type, size, storage, active-link, download-count, and expiry limits in Lambda and "
           "DynamoDB rather than trusting the browser.")
    bullet(doc, "Verifiable delivery. ",
           "Deploy the frontend on CloudFront and validate the system with unit, end-to-end, and security tests.")

    # 4. Scope
    h1(doc, "4. Proposed Scope")
    body(doc,
         "The implemented scope includes invite-only accounts, a 2 MB per-file limit, a 100 MB per-account "
         "storage cap, six allowed file types (PDF, PNG, JPG/JPEG, WEBP, TXT, and DOCX), a maximum of five active "
         "links per account, fifty downloads per link, and link lifetimes from five minutes to seven days. Files "
         "can be listed, downloaded, deleted, shared, and unshared.")
    body(doc,
         "Folder hierarchies, file versioning, collaborative editing, named-recipient sharing, mobile or desktop "
         "sync clients, antivirus scanning, OCR, billing, and enterprise single sign-on are outside the scope. "
         "These features would add cost and complexity without strengthening the core demonstration of "
         "authenticated upload, anonymous access, expiry, and revocation.")

    # 5. Methodology
    h1(doc, "5. Proposed Methodology")
    body(doc,
         "CloudDrop uses six managed services and no servers: CloudFront, Cognito, API Gateway, Lambda, "
         "DynamoDB, and S3. CloudFront hosts the React single-page application and the public share page. "
         "Cognito issues ID tokens; API Gateway validates the JWT and invokes one of three Lambda functions for "
         "files, shares, and public downloads. DynamoDB stores file and share metadata, and S3 stores documents "
         "privately.")
    body(doc,
         "Uploads use a pre-signed POST so file bytes go directly from the browser to S3, followed by a HeadObject "
         "completion check. Share links resolve to a CloudFront page at /s/{token}; a public Lambda checks the "
         "token hash, expiry, revocation state, and download count in DynamoDB before issuing a fresh 60-second S3 "
         "URL. This makes revocation effective. Tokens are 256-bit random values with only their hashes indexed, "
         "and every function runs with a least-privilege IAM role.")

    # 6. Outcomes
    h1(doc, "6. Expected Outcomes and Deliverables")
    bullet(doc, "Deployment. ", "A working CloudDrop frontend and API in ap-south-1, built from a reproducible SAM template.")
    bullet(doc, "Demonstration. ", "An end-to-end flow covering sign-in, upload, sharing, anonymous download, revocation, and expiry.")
    bullet(doc, "Verification. ", "Unit tests, end-to-end checks, and a manual security matrix against the deployed stack.")
    bullet(doc, "Documentation. ", "A final report, architecture diagram, README, and demonstration script.")

    h1(doc, "7. Work Plan")
    body(doc,
         "The work is organised into four weeks: infrastructure and authentication; upload and file management; "
         "sharing, revocation, and anonymous access; and finally hosting, hardening, testing, documentation, and "
         "demo rehearsal. Each week ends with a lab checkpoint so that scope remains controlled and the core flow "
         "is always demonstrable.")

    doc.core_properties.title = "CloudDrop — Project Proposal"
    doc.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    doc.core_properties.subject = "UCS531 Cloud Computing — Project Proposal"
    doc.core_properties.comments = "Submitted to Ms. Ishani Rana"

    out = HERE / "CloudDrop_Project_Proposal.docx"
    doc.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
