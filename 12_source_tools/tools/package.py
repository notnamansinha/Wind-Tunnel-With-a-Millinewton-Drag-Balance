"""PDF helpers shared by the R3.1 pipeline: make_evidence_pdf.py imports md_flow (markdown -> reportlab flowables) from here.
Running this file directly no longer builds anything: its old combined-PDF build was the R2 package layout (files that the
R3 / R3.1 pipeline does not produce). The R3.1 PDFs come from make_report.py and make_evidence_pdf.py, the hand-over
folder and its inventory from make_deliverable.py."""
import csv
import hashlib
import re
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Drawings_PDF"
B = ROOT / "build" / "package"
B.mkdir(parents=True, exist_ok=True)

ST = {"h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=16, leading=20, spaceAfter=6),
      "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=8, spaceAfter=4),
      "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=10.5, leading=13, spaceBefore=6, spaceAfter=3),
      "p": ParagraphStyle("p", fontName="Helvetica", fontSize=9.2, leading=12.4, spaceAfter=3),
      "li": ParagraphStyle("li", fontName="Helvetica", fontSize=9.2, leading=12.4, leftIndent=10, bulletIndent=2),
      "code": ParagraphStyle("code", fontName="Courier", fontSize=8, leading=10),
      "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=8, leading=10),
      "small": ParagraphStyle("s", fontName="Helvetica", fontSize=8, leading=10, textColor=colors.HexColor("#555555"))}


def esc(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", t)
    return t


def md_flow(text, width_mm=170, base=None):
    """Very small markdown renderer: headings, paragraphs, bullets, tables, images ![](path), code fences."""
    story, table, code = [], [], None
    lines = text.splitlines()

    def flush_table():
        nonlocal table
        if table:
            rows = [r for r in table if not re.match(r"^\s*\|?\s*:?-{2,}", r)]
            data = [[Paragraph(esc(c.strip()), ST["cell"]) for c in r.strip().strip("|").split("|")] for r in rows]
            n = max(len(r) for r in data)
            data = [r + [Paragraph("", ST["cell"])] * (n - len(r)) for r in data]
            t = Table(data, colWidths=[width_mm * mm / n] * n, repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ececec")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black), ("LINEBELOW", (0, -1), (-1, -1), 0.4, colors.grey)]))
            story.append(t)
            story.append(Spacer(1, 4))
        table = []

    for ln in lines:
        if ln.strip().startswith("```"):
            if code is None:
                code = []
            else:
                story.append(Paragraph("<br/>".join(esc(c) for c in code), ST["code"]))
                code = None
            continue
        if code is not None:
            code.append(ln)
            continue
        if ln.strip().startswith("|"):
            table.append(ln)
            continue
        flush_table()
        m = re.match(r"!\[[^\]]*\]\(([^)]+)\)", ln.strip())
        if m and base:
            pth = (base / m.group(1)).resolve()
            if pth.exists():
                im = Image.open(pth)
                w = min(width_mm, 165) * mm
                h = w * im.height / im.width
                if h > 200 * mm:               # keep tall figures on one page
                    w, h = w * 200 * mm / h, 200 * mm
                story.append(RLImage(str(pth), width=w, height=h))
            continue
        if ln.startswith("# "):
            story.append(Paragraph(esc(ln[2:]), ST["h1"]))
        elif ln.startswith("## "):
            story.append(Paragraph(esc(ln[3:]), ST["h2"]))
        elif ln.startswith("### "):
            story.append(Paragraph(esc(ln[4:]), ST["h3"]))
        elif re.match(r"^\s*[-*] ", ln):
            story.append(Paragraph(esc(re.sub(r"^\s*[-*] ", "", ln)), ST["li"], bulletText="-"))
        elif ln.strip():
            story.append(Paragraph(esc(ln), ST["p"]))
    flush_table()
    return story


def screenshots_pdf(path):
    shots = sorted((ROOT / "Screenshots").glob("*.png"))
    captions = {"01": "Fusion: complete assembly with the browser tree (one sub-assembly per tunnel group).",
                "02": "Fusion: Parameters dialog with the 17 user parameters (t_acrylic drives every panel thickness).",
                "03": "Fusion: transparent close-up of the test section - probes, collars, sting, model, load cell, HX711, wiring.",
                "04": "Fusion: exploded state of the live assembly (restored afterwards; 0 transform mismatches).",
                "05": "Fusion: printed part P02 isolated in the real design.",
                "06": "Fusion: final assembly state."}
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A3), leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    story = [Paragraph("Genuine Autodesk Fusion screenshots", ST["h1"]),
             Paragraph("Full-window captures of Autodesk Fusion 2705.1.25 (Education licence) taken on this computer while the model was open. "
                       "Nothing is retouched; the dark theme and window chrome are as on screen.", ST["p"])]
    for i, s in enumerate(shots):
        im = Image.open(s)
        w = 370 * mm
        h = w * im.height / im.width
        if h > 220 * mm:
            h = 220 * mm
            w = h * im.width / im.height
        story += [RLImage(str(s), width=w, height=h), Paragraph("%s - %s" % (s.name, captions.get(s.name[:2], "")), ST["small"])]
        story.append(PageBreak())
    doc.build(story)


def simulation_pdf(path):
    story = [Paragraph("Simulation evidence", ST["h1"])]
    sp = ROOT / "Simulation" / "SPICE" / "SPICE_results.md"
    if sp.exists():
        story += md_flow(sp.read_text(encoding="utf-8"), base=sp.parent)
        for pl in sorted((sp.parent / "plots").glob("*.png")):
            if f"plots/{pl.name}" in sp.read_text(encoding="utf-8"):
                continue
            im = Image.open(pl)
            w = 165 * mm
            story += [RLImage(str(pl), width=w, height=min(w * im.height / im.width, 230 * mm)), Paragraph(pl.name, ST["small"])]
    wk = ROOT / "Simulation" / "Wokwi"
    if (wk / "README.md").exists():
        story.append(PageBreak())
        story += md_flow((wk / "README.md").read_text(encoding="utf-8"), base=wk)
    for s in sorted((wk / "screenshots").glob("*.png")) if (wk / "screenshots").exists() else []:
        im = Image.open(s)
        w = 165 * mm
        story += [RLImage(str(s), width=w, height=min(w * im.height / im.width, 230 * mm)), Paragraph(s.name, ST["small"])]
    if (wk / "serial_output.txt").exists():
        txt = (wk / "serial_output.txt").read_text(encoding="utf-8", errors="replace").splitlines()[:60]
        story += [Paragraph("Wokwi serial monitor (first lines)", ST["h3"]), Paragraph("<br/>".join(esc(t) for t in txt), ST["code"])]
    fw = ROOT / "Firmware" / "compile_log.txt"
    if fw.exists():
        tail = fw.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
        story += [Paragraph("Firmware compile (arduino-cli, last lines of the log)", ST["h3"]), Paragraph("<br/>".join(esc(t) for t in tail), ST["code"])]
    lt = ROOT / "Logger" / "test_output.txt"
    if lt.exists():
        story += [Paragraph("Logger unit tests", ST["h3"]), Paragraph("<br/>".join(esc(t) for t in lt.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]), ST["code"])]
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm).build(story)


def md_pdf(paths, out, title):
    story = [Paragraph(title, ST["h1"])]
    for p in paths:
        if p.exists():
            story += md_flow(p.read_text(encoding="utf-8"), base=p.parent)
            story.append(PageBreak())
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm).build(story)


def merge(parts, out):
    doc = pymupdf.open()
    toc = []
    for title, p in parts:
        if not p.exists():
            print("missing:", p)
            continue
        src = pymupdf.open(p)
        toc.append([1, title, doc.page_count + 1])
        doc.insert_pdf(src)
    doc.set_toc(toc)
    doc.set_metadata({"title": "ENR206 Desktop Suction Wind Tunnel - combined PDF", "author": "ENR206 team (prepared with Claude)"})
    doc.save(out, garbage=3, deflate=True)
    return doc.page_count


def inventory():
    rows = []
    skip = ("build", "__pycache__")
    for f in sorted(ROOT.rglob("*")):
        if f.is_file() and not any(part in skip for part in f.relative_to(ROOT).parts):
            rows.append([str(f.relative_to(ROOT)), f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()[:16]])
    with open(ROOT / "FILE_INVENTORY.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "bytes", "sha256_16"])
        w.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    raise SystemExit("tools/package.py is a helper module (md_flow, merge). Build R3.1 with make_report.py, make_evidence_pdf.py and make_deliverable.py.")
