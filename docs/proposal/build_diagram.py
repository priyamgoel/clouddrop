#!/usr/bin/env python3
"""Create a standalone A4 PDF for the CloudDrop architecture diagram."""

from pathlib import Path

import fitz
from PIL import Image

HERE = Path(__file__).resolve().parent
IMAGE = HERE / "CloudDrop_Architecture_Diagram.png"
OUT = HERE / "CloudDrop_Architecture_Diagram.pdf"
JPG = HERE / "_diagram.jpg"

# Compress the large PNG before embedding so the PDF stays portal-friendly.
Image.open(IMAGE).convert("RGB").save(JPG, "JPEG", quality=93, optimize=True)

A4 = fitz.paper_rect("a4")
MARGIN = 56.7  # 2 cm

doc = fitz.open()
page = doc.new_page(width=A4.width, height=A4.height)

# Title
page.insert_text(
    fitz.Point(MARGIN, 68),
    "CloudDrop — System Architecture",
    fontname="tibo",
    fontsize=17,
    color=(0, 0, 0),
)
page.insert_text(
    fitz.Point(MARGIN, 88),
    "UCS531 - Cloud Computing   |   Priyam Goel (1024030691)   ·   Dev Kapla (1024030888)   ·   Ariha (1024030734)",
    fontname="tiro",
    fontsize=9.5,
    color=(0.27, 0.27, 0.27),
)
page.insert_text(
    fitz.Point(MARGIN, 103),
    "Instructor: Ms. Ishani Rana",
    fontname="tiro",
    fontsize=9,
    color=(0.27, 0.27, 0.27),
)

# Diagram
width = A4.width - 2 * MARGIN
height = width * (2900 / 2400)
top = 118
page.insert_image(
    fitz.Rect(MARGIN, top, MARGIN + width, top + height),
    filename=str(JPG),
    keep_proportion=True,
)

# Caption
caption_y = top + height + 18
page.insert_textbox(
    fitz.Rect(MARGIN, caption_y, A4.width - MARGIN, caption_y + 44),
    "Figure 1. End-to-end serverless architecture on AWS (ap-south-1). Solid arrows show "
    "control-plane calls; dashed paths carry file bytes directly between the browser and S3.",
    fontname="tiro",
    fontsize=8.5,
    color=(0.2, 0.2, 0.2),
    align=fitz.TEXT_ALIGN_CENTER,
)

# Footer rule and note
page.draw_line(
    fitz.Point(MARGIN, A4.height - 52),
    fitz.Point(A4.width - MARGIN, A4.height - 52),
    color=(0.6, 0.6, 0.6),
    width=0.5,
)
page.insert_text(
    fitz.Point(MARGIN, A4.height - 36),
    "CloudDrop  ·  Serverless Document Sharing Platform  ·  Thapar Institute of Engineering and Technology, Patiala",
    fontname="tiro",
    fontsize=7.5,
    color=(0.4, 0.4, 0.4),
)

doc.save(str(OUT))
JPG.unlink(missing_ok=True)
print(OUT)
