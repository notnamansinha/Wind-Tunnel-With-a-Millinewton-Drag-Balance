"""ENR206 final order record (31 Oct 2026).

Data: tools/order/order_31oct.csv - one row per purchased / owned / lab / dropped line (the single source;
tools/make_shopping_list.py reads it too).  Output: Shopping_List/ENR206_Final_Order_31Oct.pdf

Columns of the CSV:
  id, vendor, list_section, item, qty, unit, unit_price_inr, line_total_inr, link, status, price_source,
  provides, provides_unit, covers, stale, note
  - unit_price_inr is blank when the price could not be cited (price_source = "fill from invoice").
  - provides / provides_unit / covers / stale drive the design-need check in make_shopping_list.py:
    covers = case-insensitive regex matched against the design rows (or "wires:<kinds>" for Wiring/wire_list.csv),
    stale = regex for old wording that must no longer appear in the matched design rows.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORDER_CSV = HERE / "order_31oct.csv"
PDF_OUT = ROOT / "Shopping_List" / "ENR206_Final_Order_31Oct.pdf"
ORDER_DATE = "31 Oct 2026"
PRICE_LABEL = "listing price seen 31-Oct-2026, not the invoice"
VENDORS = ["Amazon.in", "Robu.in"]


def _num(s):
    s = (s or "").strip()
    return float(s) if s else None


def load_order(path=ORDER_CSV):
    """Rows of the order CSV with numeric fields parsed; line totals re-checked against qty x unit price."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("qty", "unit_price_inr", "line_total_inr", "provides"):
            r[k] = _num(r[k])
        if r["unit_price_inr"] is not None:
            calc = round(r["qty"] * r["unit_price_inr"], 2)
            if r["line_total_inr"] is None:
                r["line_total_inr"] = calc
            elif abs(calc - r["line_total_inr"]) > 0.005:
                raise ValueError("%s: line total %.2f != qty x unit price %.2f" % (r["id"], r["line_total_inr"], calc))
        elif r["line_total_inr"] is not None:
            raise ValueError("%s: line total given without a unit price" % r["id"])
    return rows


def money(x):
    return "" if x is None else "{:,.2f}".format(x)


def qty_txt(r):
    q = r["qty"]
    q = ("%d" % q) if q is not None and q == int(q) else ("%g" % q if q is not None else "")
    return q if r["unit"] in ("", "pcs") else "%s %s" % (q, r["unit"])


def totals(rows):
    out = {}
    for v in VENDORS:
        lines = [r for r in rows if r["vendor"] == v]
        out[v] = (sum(r["line_total_inr"] for r in lines if r["line_total_inr"] is not None),
                  sum(1 for r in lines if r["unit_price_inr"] is None), len(lines))
    return out


def build(rows, out=PDF_OUT):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["Normal"], fontName="Helvetica", fontSize=8.2, leading=10.2)
    small = ParagraphStyle("s", parent=body, fontSize=7, leading=8.6)
    cell = ParagraphStyle("c", parent=body, fontSize=7.4, leading=8.9)
    cellr = ParagraphStyle("cr", parent=cell, alignment=TA_RIGHT)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=14, leading=17, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=10, leading=13, spaceBefore=8, spaceAfter=3)
    grey = colors.HexColor("#e9e9e9")
    line = colors.HexColor("#9a9a9a")

    def esc(s):
        return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def link_par(url):
        if not url:
            return Paragraph("<i>no link recorded</i>", cell)
        short = url.split("//", 1)[-1].replace("www.", "")
        if "robu.in/product/" in short:
            slug = short.split("robu.in/product/", 1)[1].strip("/")
            short = "robu.in/.../" + (slug[:26] + "..." if len(slug) > 29 else slug)
        return Paragraph('<link href="%s" color="#1a4f8a">%s</link>' % (esc(url), esc(short)), cell)

    def grid(data, widths, total_rows=()):
        t = Table(data, colWidths=widths, repeatRows=1)
        st = [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.4), ("BACKGROUND", (0, 0), (-1, 0), grey),
              ("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.25, line),
              ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
              ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8)]
        for i in total_rows:
            st += [("BACKGROUND", (0, i), (-1, i), grey), ("SPAN", (0, i), (3, i))]
        t.setStyle(TableStyle(st))
        return t

    W = 182 * mm
    story = [Paragraph("ENR206 wind tunnel - final order list (to order)", h1),
             Paragraph("Two orders, home delivery. Design R3.2 is frozen to exactly these parts (no substitutions). "
                       "Prices: %s. Delivery: Amazon free (order dispatched by Amazon over Rs 499); Robu free above Rs 999, "
                       "otherwise Rs 49 standard (by about Thu 5 Nov) or about Rs 99 BlueDart air. No anemometer is needed: the BMP280 2-pack "
                       "gives the airspeed (R3.2). Source: tools/order/order_31oct.csv." % PRICE_LABEL, body),
             Spacer(1, 4)]
    tot = totals(rows)
    widths = [w * mm for w in (9, 49, 14, 19, 19, 35, 37)]
    for v in VENDORS:
        lines = [r for r in rows if r["vendor"] == v]
        head = ["#", "Item", "Qty", Paragraph("<b>Unit price, Rs</b><br/>(%s)" % PRICE_LABEL, small), "Line total, Rs", "Product page", "Note"]
        data = [head]
        for r in lines:
            price = Paragraph(money(r["unit_price_inr"]), cellr) if r["unit_price_inr"] is not None else Paragraph("<i>fill from invoice</i>", cell)
            data.append([Paragraph(r["id"], cell), Paragraph(esc(r["item"]), cell), Paragraph(esc(qty_txt(r)), cell), price,
                         Paragraph(money(r["line_total_inr"]), cellr), link_par(r["link"]), Paragraph(esc(r["note"]), small)])
        sub, nfill, n = tot[v]
        data.append([Paragraph("<b>Subtotal of known prices (%d of %d lines; %d to fill from invoice)</b>" % (n - nfill, n, nfill), cell), "", "", "",
                     Paragraph("<b>%s</b>" % money(sub), cellr), "", ""])
        story += [Paragraph("%s - TO ORDER (prices seen %s)" % (v, ORDER_DATE), h2), grid(data, widths, total_rows=(len(data) - 1,))]

    grand = sum(t[0] for t in tot.values())
    nfill = sum(t[1] for t in tot.values())
    story += [Paragraph("Total", h2), grid(
        [["", Paragraph("<b>Rs</b>", cellr)]] +
        [[Paragraph("%s subtotal (known prices)" % v, cell), Paragraph(money(tot[v][0]), cellr)] for v in VENDORS] +
        [[Paragraph("<b>Grand total of lines with a known price</b> (%d lines still to fill from invoice; delivery not included)" % nfill, cell),
          Paragraph("<b>%s</b>" % money(grand), cellr)]],
        [150 * mm, 32 * mm])]

    own = [r for r in rows if r["status"] in ("OWNED", "LAB", "OWNED / BORROW")]
    data = [["#", "Item", "Status", "Note"]] + [[Paragraph(r["id"], cell), Paragraph(esc(r["item"]), cell), Paragraph(r["status"], cell),
                                                  Paragraph(esc(r["note"]), small)] for r in own]
    story += [Paragraph("Already owned / from the lab (no purchase, no price)", h2), grid(data, [9 * mm, 85 * mm, 18 * mm, 70 * mm])]

    drop = [r for r in rows if r["status"] == "DROPPED"]
    story += [KeepTogether([Paragraph("Dropped from the order", h2),
                            Paragraph("; ".join(esc(r["item"]) + (" (" + esc(r["note"].rstrip(".")) + ")" if r["note"] else "") for r in drop) + ".",
                                      body)])]

    sources = sorted({r["price_source"] for r in rows if r["price_source"] and r["unit_price_inr"] is not None})
    story += [KeepTogether([Paragraph("How prices were filled", h2), Paragraph(
        "No price was estimated. A unit price is shown only when it can be cited: (1) the price displayed on the product page when it "
        "was opened on 31-Oct-2026 (Amazon buy-box price; Robu price incl. GST at the 1-9 quantity tier) - this is the listing price, "
        "not the invoice; (2) the INA219 price Rs 139 given in the team brief, which the Robu page also showed; (3) the fan price "
        "Rs 779, also recorded in research/Link_Visit_Register.md #54. Lines where the bought listing could not be pinned down "
        "(several equal candidates, out-of-stock listing, or no ASIN recorded) are left blank as 'fill from invoice', with the "
        "candidates in the note. Totals add only known prices and exclude delivery; replace them with the invoice figures when "
        "the invoices arrive. Price sources used: " + esc("; ".join(sources)) + ".", body)])]

    links = [r for r in rows if r["link"]]
    story += [Paragraph("Full product links", h2)] + [Paragraph('%s  <link href="%s" color="#1a4f8a">%s</link>' % (r["id"], esc(r["link"]), esc(r["link"])), small)
                                                       for r in links]

    def footer(canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 7)
        canv.setFillColor(colors.HexColor("#555555"))
        canv.drawString(14 * mm, 9 * mm, "ENR206 wind tunnel - final order list, prices seen %s" % ORDER_DATE)
        canv.drawRightString(196 * mm, 9 * mm, "page %d" % doc.page)
        canv.restoreState()

    out.parent.mkdir(exist_ok=True)
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=13 * mm, bottomMargin=15 * mm,
                            title="ENR206 Final Order 31 Oct 2026", author="ENR206 team", subject="Order list, design R3.2")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return grand, nfill, tot


if __name__ == "__main__":
    rows = load_order()
    grand, nfill, tot = build(rows)
    for v in VENDORS:
        print("%-10s subtotal Rs %s  (%d of %d lines to fill from invoice)" % (v, money(tot[v][0]), tot[v][1], tot[v][2]))
    print("Grand total of known prices: Rs %s; %d lines to fill from invoice" % (money(grand), nfill))
    print("->", PDF_OUT)
    sys.exit(0)
