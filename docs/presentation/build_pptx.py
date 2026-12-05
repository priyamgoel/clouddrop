#!/usr/bin/env python3
"""Assemble the captured slide images into a 16:9 PowerPoint deck."""

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
SHOTS = HERE / "screenshots"

NOTES = {
    1: "Introduce CloudDrop and the team. One sentence on the goal: temporary, revocable, anonymous file sharing with no servers.",
    2: "Frame the problem: permanent links, accidental public buckets, and idle servers. Good sharing should expire by design.",
    3: "Walk through the idea: upload once, set an expiry, share a link. Recipients see a file, not a workspace.",
    4: "Explain the six managed services and two deliberate choices: direct-to-S3 uploads and CloudFront/Lambda-mediated downloads.",
    5: "Trace both paths. The key line: bytes never touch Lambda, and every download re-checks DynamoDB.",
    6: "Cover the six controls. Emphasise that the UI is not the security boundary; the Lambda check is.",
    7: "Switch to the live product. Show the landing page, workspace, and anonymous share page. Mention the CloudFront URL.",
    8: "Report the evidence: 12/12 unit tests, 410 on revoke/expiry, 60-second URLs, under $0.05, and a clean security matrix.",
    9: "Close with the three engineering lessons. The pre-signed URL capability point is the one to remember.",
    10: "Acknowledge the instructor and team, then outline future work. Invite questions.",
}


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    images = sorted(SHOTS.glob("slide-*.png"))
    if len(images) != 10:
        raise SystemExit(f"expected 10 slides, found {len(images)}")

    for index, image in enumerate(images, start=1):
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(
            str(image), 0, 0, width=prs.slide_width, height=prs.slide_height
        )
        notes = slide.notes_slide.notes_text_frame
        notes.text = NOTES.get(index, "")
        for paragraph in notes.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(12)

    prs.core_properties.title = "CloudDrop — Serverless Document Sharing Platform"
    prs.core_properties.subject = "UCS531 Cloud Computing — Lab Project Presentation"
    prs.core_properties.author = "Priyam Goel, Dev Kapla, Ariha"
    prs.core_properties.comments = "Submitted to Ms. Ishani Rana"
    prs.core_properties.keywords = "serverless, AWS, CloudFront, Lambda, DynamoDB, S3, Cognito"

    out = HERE / "CloudDrop_Presentation.pptx"
    prs.save(str(out))
    print(out)


if __name__ == "__main__":
    main()
