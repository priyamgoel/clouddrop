#!/usr/bin/env python3
"""Build a concise CloudDrop deployment and demonstration document."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "report" / "assets"
FONT = "Times New Roman"
MONO = "Consolas"
INK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x44, 0x44, 0x44)

LOGO = ASSETS / "thapar-logo.png"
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


def margins(cell, top=60, bottom=60, left=85, right=85):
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
        if color is None:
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


def numbered(doc, num, lead, text, command=None):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    run = p.add_run(f"{num}.  ")
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True
    run = p.add_run(lead)
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(10.5)
    if command:
        run = p.add_run("  " + command)
        run.font.name = MONO
        run.font.size = Pt(8.8)
        run.font.color.rgb = GRAY
    return p


def step(doc, num, lead, text):
    return numbered(doc, num, lead, text)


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
    run = footer.add_run("CloudDrop  ·  Deployment and Demonstration  ·  ")
    run.font.name = FONT
    run.font.size = Pt(8.5)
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
    run = p.add_run("CLOUD DEPLOYMENT WITH DEMONSTRATION")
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

    # 1. Deployment
    h1(doc, "1. Cloud Deployment")
    body(doc,
         "CloudDrop is deployed as one AWS SAM stack in ap-south-1. The React frontend is stored in a private "
         "S3 bucket and served through CloudFront. The API is an HTTP API protected by a Cognito JWT authorizer, "
         "with three Lambda functions for files, shares, and public downloads. DynamoDB stores file and link "
         "metadata, and a second private S3 bucket stores the documents. No EC2 instance, container, or database "
         "server is running.")

    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table, color="808080")
    widths = (Cm(4.2), Cm(12.4))
    for i, w in enumerate(widths):
        table.columns[i].width = w
    for i, text in enumerate(("Deployment item", "Value")):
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
    items = [
        ("Frontend", "https://d13wnhzzpv7mpv.cloudfront.net"),
        ("API base URL", "https://8051j2i736.execute-api.ap-south-1.amazonaws.com/prod"),
        ("Stack / region", "clouddrop (SAM / CloudFormation)  ·  ap-south-1"),
        ("Compute", "3 Lambda functions  ·  Node.js 22  ·  arm64"),
        ("Storage and data", "S3 (private)  ·  DynamoDB (single table + 4 GSIs)"),
        ("Identity and edge", "Cognito (invite-only)  ·  CloudFront + OAC"),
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

    h1(doc, "2. Deployment Procedure")
    numbered(doc, "1", "Build and test the backend. ",
             "Install dependencies, bundle the three handlers with esbuild, and run the Vitest suite.",
             "cd backend → npm install → npm run build → npm test")
    numbered(doc, "2", "Deploy the stack. ",
             "Validate the SAM template, build it, and deploy the clouddrop stack to ap-south-1.",
             "sam validate --region ap-south-1 → sam build → sam deploy --guided")
    numbered(doc, "3", "Create the demo accounts. ",
             "Passwords are read from environment variables; accounts are created in Cognito with sign-up disabled.",
             "node scripts/seed-users.mjs")
    numbered(doc, "4", "Deploy the frontend. ",
             "The script reads the stack outputs, builds the SPA with the API and Cognito settings, uploads it to "
             "the frontend bucket, and invalidates CloudFront.",
             "node scripts/deploy-frontend.mjs")
    numbered(doc, "5", "Read the stack outputs. ",
             "FrontendUrl, ApiUrl, UserPoolId, and UserPoolClientId are used by the frontend build.",
             "aws cloudformation describe-stacks --stack-name clouddrop")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("Deployment result: ")
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True
    run = p.add_run("the frontend and API are live over HTTPS, all twelve backend tests pass, and no server is "
                    "provisioned.")
    run.font.name = FONT
    run.font.size = Pt(10.5)

    # 2. Demonstration (page 2)
    doc.add_page_break()
    h1(doc, "3. Demonstration Walkthrough")
    body(doc,
         "The demonstration uses the deployed CloudFront frontend and two seeded accounts: owner@clouddrop.demo "
         "and viewer@clouddrop.demo. The owner uploads a document, shares it anonymously, then revokes the link; "
         "the viewer proves that accounts are isolated.")

    step(doc, "1", "Sign in as the owner. ",
         "The landing page is invite-only; there is no public sign-up.")
    step(doc, "2", "Upload a small PDF or text file. ",
         "The browser sends the file directly to S3 and the workspace marks it READY.")
    step(doc, "3", "Create a five-minute share link. ",
         "The share dialog returns a CloudFront URL at /s/{token}.")
    step(doc, "4", "Open the link in an incognito window. ",
         "The share page shows the file name, size, expiry, and a preview without an account.")
    step(doc, "5", "Download the file. ",
         "The public Lambda validates the link and returns a fresh 60-second S3 URL.")
    step(doc, "6", "Revoke the link and refresh. ",
         "The page now returns 410 Gone. Signing in as the viewer shows none of the owner's files.")

    shots = doc.add_table(rows=1, cols=2)
    shots.alignment = WD_TABLE_ALIGNMENT.CENTER
    shots.autofit = False
    table_borders(shots, color=None)
    widths = (Cm(7.4), Cm(7.4))
    for i, w in enumerate(widths):
        shots.columns[i].width = w
    images = [
        (LANDING, "Figure 1. Invite-only sign-in page."),
        (DASHBOARD, "Figure 2. Owner workspace with upload, usage, and files."),
    ]
    for i, (image, cap) in enumerate(images):
        cell = shots.rows[0].cells[i]
        cell.width = widths[i]
        margins(cell, top=0, bottom=0, left=40, right=40)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        p.add_run().add_picture(str(image), width=Cm(7.2))
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(2)
        run = p2.add_run(cap)
        run.font.name = FONT
        run.font.size = Pt(8.5)
        run.font.italic = True
        run.font.color.rgb = GRAY

    # 3. Evidence (page 3)
    doc.add_page_break()
    h1(doc, "4. Share-Page Demonstration")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(str(SHARE), width=Cm(8.4))
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(4)
    run = p2.add_run("Figure 3. Anonymous share page with preview and a server-validated download button.")
    run.font.name = FONT
    run.font.size = Pt(8.5)
    run.font.italic = True
    run.font.color.rgb = GRAY

    body(doc,
         "The recipient page is deliberately separate from the workspace. It shows only the file details, expiry, "
         "preview, and one download button. The final URL is generated only after DynamoDB confirms that the link "
         "is active, unexpired, and below its download cap.")

    h1(doc, "5. Demonstration Checklist")
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table, color="808080")
    widths = (Cm(6.6), Cm(7.4), Cm(2.6))
    for i, w in enumerate(widths):
        table.columns[i].width = w
    for i, text in enumerate(("Test", "Expected", "Result")):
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
        ("Invite-only sign-in", "No public sign-up; owner reaches the workspace", "Pass"),
        ("Direct upload", "File goes to S3 and becomes READY", "Pass"),
        ("Anonymous share page", "File details, preview, no login", "Pass"),
        ("Anonymous download", "60-second URL; file received", "Pass"),
        ("Revocation", "Next request returns 410 Gone", "Pass"),
        ("Expiry", "Link fails after the chosen expiry", "Pass"),
        ("User isolation", "Viewer cannot see owner files", "Pass"),
        ("Private bucket", "Unsigned S3 object URL returns 403", "Pass"),
    ]
    for label, expected, result in checks:
        cells = table.add_row().cells
        for i, text in enumerate((label, expected, result)):
            cells[i].width = widths[i]
            margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(text)
            run.font.name = FONT
            run.font.size = Pt(8.8)

    h1(doc, "6. Conclusion")
    body(doc,
         "The deployment is reproducible from the repository: one SAM stack, one seed script, and one frontend "
         "deployment script. The demonstration confirms the complete flow — authenticated upload, anonymous "
         "access, download, revocation, expiry, and account isolation — on the live CloudFront frontend.")

    doc.core_properties.title = "CloudDrop — Cloud Deployment with Demonstration"
    doc.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    doc.core_properties.subject = "UCS531 Cloud Computing — Deployment and Demonstration"
    doc.core_properties.comments = "Submitted to Ms. Ishani Rana"

    out = HERE / "CloudDrop_Deployment_and_Demonstration.docx"
    doc.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
