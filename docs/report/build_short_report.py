#!/usr/bin/env python3
"""Build the compact 5-page CloudDrop report (DOCX)."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
FONT = "Times New Roman"
INK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x44, 0x44, 0x44)

LOGO = ASSETS / "thapar-logo.png"
ARCH = ASSETS / "architecture-report-bw.png"
LANDING = ASSETS / "landing-crop.png"
DASHBOARD = HERE.parent / "screenshots" / "dashboard.png"
SHARE = ASSETS / "share-crop.png"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def margins(cell, top=55, bottom=55, left=80, right=80):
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


def table_borders(table, color="808080", inside=True):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if color is None or (not inside and edge.startswith("inside")):
            el.set(qn("w:val"), "nil")
        else:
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


def body(doc, text, size=10.5, space_after=4):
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
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = INK
    border(p, color="000000", size=4, space=2)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = INK
    return p


def bullet(doc, lead, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.left_indent = Cm(0.7)
    p.paragraph_format.first_line_indent = Cm(-0.38)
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


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(8.5)
    run.font.italic = True
    run.font.color.rgb = GRAY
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
    run = footer.add_run("CloudDrop  ·  Short Project Report  ·  ")
    run.font.name = FONT
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRAY
    add_page_number(footer)

    # ---------------- Title block ----------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(str(LOGO), width=Cm(2.9))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("UCS531 - Cloud Computing")
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("PROJECT REPORT")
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
    run.font.size = Pt(21)
    run.font.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(5)
    run = p.add_run("Serverless Document Sharing Platform")
    run.font.name = FONT
    run.font.size = Pt(11.5)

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

    # ---------------- Abstract ----------------
    h1(doc, "Abstract")
    body(doc,
         "CloudDrop is a serverless document-sharing platform built on AWS. An invite-only owner uploads a "
         "file, creates a time-limited link, and can revoke it at any moment; a recipient opens the link without "
         "an account. The system uses Cognito for authentication, API Gateway and three Lambda functions for "
         "logic, S3 for private storage, DynamoDB for metadata, and CloudFront for the SPA and share page. "
         "Uploads use a pre-signed POST so file bytes go directly to S3. Downloads are mediated by a public "
         "Lambda that re-checks expiry, revocation, and download limits before issuing a 60-second S3 URL. The "
         "deployed system passes all twelve unit tests and was verified end to end in ap-south-1 at a cost below "
         "$0.05.")

    # ---------------- Introduction ----------------
    h1(doc, "1. Introduction")
    body(doc,
         "File sharing is routine, but common shortcuts are weak on control. Email attachments leave copies, "
         "drive links often default to permanent access, and public buckets turn a URL into the only credential. "
         "A pre-signed S3 URL is also irrevocable once issued: S3 honours it until expiry and never consults the "
         "application database. CloudDrop builds a small alternative: an authenticated owner shares a file "
         "through a link that expires and can be revoked, while the recipient needs no account. The system uses "
         "only managed AWS services, so there is no server to patch or keep running. This report describes the "
         "problem, architecture, implementation, verification, and limits of the deployed system.")

    h2(doc, "1.1 Scope")
    body(doc,
         "The implemented scope covers invite-only accounts, private storage, owner-side upload, listing, "
         "download, deletion, and sharing, plus a public recipient page. Files are limited to 2 MB each and "
         "100 MB per account; links expire between five minutes and seven days, with five active links per "
         "account and fifty downloads per link. Folders, versioning, collaborative editing, named-recipient "
         "sharing, mobile sync, malware scanning, OCR, billing, and enterprise single sign-on are outside the "
         "scope of this delivery.")

    h2(doc, "1.2 Report Organization")
    body(doc,
         "Section 2 lists the project objectives. Section 3 describes the AWS services, architecture, and data "
         "flow. Section 4 reports the deployed results and verification evidence. Section 5 concludes the report "
         "and outlines future work.")

    # ---------------- Objectives + methodology (page 2) ----------------
    doc.add_page_break()
    h1(doc, "2. Objectives")
    bullet(doc, "Invite-only authentication. ",
           "Provide administrator-created Cognito accounts with email/password sign-in and no public sign-up.")
    bullet(doc, "Private storage. ",
           "Store files in S3 with Block Public Access, SSE-S3, and direct pre-signed uploads limited to 2 MB per file.")
    bullet(doc, "Owner workspace. ",
           "Allow the owner to upload, list, download, delete, share, and revoke files.")
    bullet(doc, "Controllable sharing. ",
           "Create links with a 5-minute to 7-day expiry, list active links, and revoke immediately.")
    bullet(doc, "Anonymous access. ",
           "Serve a branded share page with file details, preview, and a download button; no recipient account.")
    bullet(doc, "Server-side enforcement. ",
           "Enforce file type, size, storage, active-link, download, and expiry limits in Lambda and DynamoDB.")
    bullet(doc, "Verifiable delivery. ",
           "Deploy on CloudFront and validate with unit, end-to-end, and security tests.")

    h1(doc, "3. Methodology")
    body(doc,
         "CloudDrop uses six managed AWS services and no servers. CloudFront hosts the React SPA and the public "
         "share page. Cognito issues ID tokens; API Gateway validates the JWT and invokes three Lambdas: files, "
         "shares, and public-download. DynamoDB stores file and share metadata in one table with four GSIs; S3 "
         "stores documents privately with SSE-S3 and Block Public Access.")
    body(doc,
         "Upload is a two-step handshake. Lambda validates the request and returns a pre-signed POST; the browser "
         "sends bytes directly to S3; a completion call runs HeadObject and marks the file READY. A share link "
         "resolves to /s/{token}; the public Lambda hashes the token and checks status, expiry, revocation, and "
         "download count in DynamoDB. Only then does it issue a fresh S3 URL valid for 60 seconds. This makes "
         "revocation real, which a raw pre-signed URL cannot offer.")

    h2(doc, "3.1 AWS Services")
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("Table 1. Core AWS services used by CloudDrop.")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.bold = True

    services = doc.add_table(rows=1, cols=2)
    services.alignment = WD_TABLE_ALIGNMENT.CENTER
    services.autofit = False
    table_borders(services, color="808080")
    widths = (Cm(4.2), Cm(12.4))
    for i, w in enumerate(widths):
        services.columns[i].width = w
    for i, text in enumerate(("Service", "Responsibility")):
        cell = services.rows[0].cells[i]
        cell.width = widths[i]
        shade(cell, "E7E7E7")
        margins(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(8.8)
        run.font.bold = True
    rows = [
        ("Cognito", "Invite-only identity, sign-in, and ID tokens."),
        ("API Gateway", "JWT validation and routing to the Lambda functions."),
        ("Lambda", "Files, shares, and public-download business logic."),
        ("DynamoDB", "File and share metadata, link state, and counters."),
        ("S3", "Private document storage and pre-signed access."),
        ("CloudFront", "SPA hosting and the public share page."),
    ]
    for label, value in rows:
        cells = services.add_row().cells
        for i, text in enumerate((label, value)):
            cells[i].width = widths[i]
            margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(8.8)

    # ---------------- Architecture figure (page 3) ----------------
    doc.add_page_break()
    h1(doc, "3.2 System Architecture")
    body(doc,
         "Figure 1 shows the complete request path. The owner uploads directly to S3; the recipient reaches a "
         "CloudFront share page, which calls the public Lambda. DynamoDB is consulted before every download URL "
         "is signed.")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(ARCH), width=Cm(15.0))
    caption(doc, "Figure 1. End-to-end serverless architecture on AWS. Solid arrows are control-plane calls; "
                 "dashed paths carry file bytes between the browser and S3.")
    bullet(doc, "Direct uploads. ",
           "File bytes never pass through Lambda, avoiding payload limits and keeping the API tier small.")
    bullet(doc, "Validated downloads. ",
           "Revocation and expiry are effective because every URL is issued only after a DynamoDB check.")

    # ---------------- Results (page 4) ----------------
    doc.add_page_break()
    h1(doc, "4. Results")
    body(doc,
         "CloudDrop is deployed in ap-south-1 and served from CloudFront. The backend suite has twelve tests in "
         "two files, all passing. End-to-end checks confirm invite-only sign-in, direct upload, owner isolation, "
         "anonymous access, download, revocation, expiry, deletion, and private-bucket 403s. Revoked and expired "
         "links return 410 on the next request. The expected demo cost is below $0.05, with no EC2, containers, "
         "or idle servers.")

    shots = doc.add_table(rows=1, cols=3)
    shots.alignment = WD_TABLE_ALIGNMENT.CENTER
    shots.autofit = False
    table_borders(shots, color=None)
    shot_width = Cm(5.25)
    for i, w in enumerate((shot_width, shot_width, shot_width)):
        shots.columns[i].width = w
    cells = shots.rows[0].cells
    images = [
        (LANDING, "Figure 2. Landing page."),
        (DASHBOARD, "Figure 3. Owner workspace."),
        (SHARE, "Figure 4. Anonymous share page."),
    ]
    for i, (image, cap) in enumerate(images):
        cell = cells[i]
        cell.width = shot_width
        margins(cell, top=0, bottom=0, left=30, right=30)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        p.add_run().add_picture(str(image), width=Cm(5.0))
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(2)
        run = p2.add_run(cap)
        run.font.name = FONT
        run.font.size = Pt(8)
        run.font.italic = True
        run.font.color.rgb = GRAY

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("Table 2. Verification summary.")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.bold = True

    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table, color="808080")
    widths = (Cm(12.2), Cm(4.4))
    for i, w in enumerate(widths):
        table.columns[i].width = w
    for i, text in enumerate(("Check", "Result")):
        cell = table.rows[0].cells[i]
        cell.width = widths[i]
        shade(cell, "E7E7E7")
        margins(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(9)
        run.font.bold = True
    checks = [
        ("Backend unit tests", "12 / 12 pass"),
        ("Revoked link, next request", "410 Gone"),
        ("Expired link, next request", "410 Gone"),
        ("Cross-account file access", "404 Not Found"),
        ("Unsigned S3 object URL", "403 Forbidden"),
        ("Anonymous share-page download", "Pass"),
    ]
    for label, result in checks:
        cells = table.add_row().cells
        for i, text in enumerate((label, result)):
            cells[i].width = widths[i]
            margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(9)

    h2(doc, "4.1 Discussion")
    body(doc,
         "The measured behaviour matches the design intent. A revoked or expired link fails before S3 is asked "
         "for a URL, so the database remains the source of truth. The direct-upload path keeps the API tier small "
         "and lets S3 enforce the size condition. User isolation is checked from the Cognito subject on every "
         "owner route, and non-owned identifiers return 404 rather than revealing whether a file exists.")
    body(doc,
         "The main trade-offs are deliberate: a 2 MB file cap, a single region, provisioned DynamoDB capacity, and "
         "no malware scanning or download audit trail. These keep the demonstration inexpensive and understandable "
         "while leaving the architecture open to the extensions in Section 5.2.")

    # ---------------- Conclusion (page 5) ----------------
    doc.add_page_break()
    h1(doc, "5. Conclusion and Future Scope")
    body(doc,
         "CloudDrop meets its objective: secure, temporary, revocable sharing with no server to operate. The key "
         "lesson is that access must be checked at request time; a pre-signed URL is a capability, not a "
         "permission. The system remains small enough to understand end to end, yet uses the same patterns as a "
         "production service: managed identity, direct-to-storage uploads, server-side authorization, and "
         "short-lived download URLs.")
    body(doc,
         "Limitations are the 2 MB file cap, a single region, no malware scanning, no download audit trail, and "
         "provisioned DynamoDB capacity chosen for predictable cost rather than burst throughput. These are "
         "acceptable for a lab demonstration and define the next steps.")

    h2(doc, "5.1 Lessons Learned")
    body(doc,
         "Three lessons stand out. First, a pre-signed URL is a capability rather than a permission: once S3 signs "
         "it, the only way to make revocation real is to issue it after an application check. Second, keeping file "
         "bytes out of the request path simplifies the API tier and lets storage enforce size limits. Third, "
         "DynamoDB TTL is a cleanup mechanism, not an access control; expiry and revocation must always be checked "
         "explicitly.")

    h2(doc, "5.2 Future Scope")
    bullet(doc, "Password-protected and recipient-bound links. ",
           "Add an optional password hash or an email/domain restriction before issuing a download URL.")
    bullet(doc, "Email delivery and audit trail. ",
           "Send links through Amazon SES and record each download with a timestamp and coarse client information.")
    bullet(doc, "Malware scanning. ",
           "Scan new objects with GuardDuty Malware Protection for S3 and quarantine positives.")
    bullet(doc, "Custom domain, WAF, and CI/CD. ",
           "Add a domain with ACM and Route 53, protect the public routes with AWS WAF, and deploy through GitHub "
           "Actions using OIDC.")
    bullet(doc, "Resumable uploads. ",
           "Move to S3 multipart uploads and raise the per-file limit while keeping the storage and cost caps.")

    h2(doc, "References")
    refs = [
        "Amazon Web Services. \"Sharing objects with pre-signed URLs.\" Amazon S3 User Guide.",
        "Amazon Web Services. \"JWT authorizers for HTTP APIs.\" Amazon API Gateway Developer Guide.",
        "Amazon Web Services. \"Expiring items using DynamoDB TTL.\" Amazon DynamoDB Developer Guide.",
        "Amazon Web Services. \"Restricting access to an S3 origin with CloudFront OAC.\" CloudFront Developer Guide.",
        "CloudDrop project repository. README, SAM template, backend tests, and deployment scripts, 2026.",
    ]
    for i, ref in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.7)
        p.paragraph_format.first_line_indent = Cm(-0.7)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(f"[{i}]  ")
        run.font.name = FONT
        run.font.size = Pt(8.5)
        run.font.bold = True
        run = p.add_run(ref)
        run.font.name = FONT
        run.font.size = Pt(8.5)

    doc.core_properties.title = "CloudDrop — Short Project Report"
    doc.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    doc.core_properties.subject = "UCS531 Cloud Computing — Project Report"
    doc.core_properties.comments = "Submitted to Ms. Ishani Rana"

    out = HERE / "CloudDrop_Short_Report.docx"
    doc.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
