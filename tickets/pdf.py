"""PDF builders for the ticket and the passenger list (manifest).

Amharic text uses the Noto Sans Ethiopic font from tickets/fonts/.
Latin letters and numbers use Helvetica, so mixed text prints correctly.
"""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A6
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .ethiopian import format_ethiopian

SEATS_PER_BUS = 51
FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONT_REGULAR = "NotoSansEthiopic-Regular.ttf"
FONT_BOLD = "NotoSansEthiopic-Bold.ttf"

_ETHIOPIC = re.compile(r"[ሀ-᎟ⶀ-⷟꬀-꬯]")
_fonts_ready = False


def _register_fonts():
    global _fonts_ready
    if not _fonts_ready:
        pdfmetrics.registerFont(TTFont("Eth", str(FONT_DIR / FONT_REGULAR)))
        pdfmetrics.registerFont(TTFont("Eth-Bold", str(FONT_DIR / FONT_BOLD)))
        _fonts_ready = True


def rich(text, bold=False):
    """Wraps Amharic letters in the Ethiopic font, everything else stays Helvetica."""
    eth_font = "Eth-Bold" if bold else "Eth"
    out, run, run_is_eth = [], "", None
    for ch in str(text):
        is_eth = bool(_ETHIOPIC.match(ch)) if not ch.isspace() else run_is_eth
        if run and is_eth != run_is_eth:
            out.append(f'<font name="{eth_font}">{escape(run)}</font>' if run_is_eth else escape(run))
            run = ""
        run += ch
        run_is_eth = is_eth
    if run:
        out.append(f'<font name="{eth_font}">{escape(run)}</font>' if run_is_eth else escape(run))
    return "".join(out)


def birr(value):
    return f"{int(value):,} ብር"


def staff_name(user):
    try:
        return user.profile.display_name_am or user.username
    except Exception:  # user without a profile (developer account)
        return user.username


def _styles(base=9):
    return {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=base + 7, leading=base + 10),
        "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=base + 2, leading=base + 5),
        "n": ParagraphStyle("n", fontName="Helvetica", fontSize=base, leading=base + 2),
        "b": ParagraphStyle("b", fontName="Helvetica-Bold", fontSize=base, leading=base + 2),
        "s": ParagraphStyle("s", fontName="Helvetica", fontSize=base - 2, leading=base + 1, textColor=colors.grey),
    }


def _p(text, style, bold=False):
    return Paragraph(rich(text, bold=bold), style)


def _status(t):
    if t.state == "cancelled":
        return "ተሰርዟል"
    return "ተከፍሏል" if t.payment_status == "paid" else "ክፍያ ያልተረጋገጠ"


def _method(t):
    return "ጥሬ ገንዘብ" if t.payment_method == "cash" else f"ዝውውር {t.transfer_reference}"


def build_manifest(route, travel_date, departure, tickets, updated):
    """A4 list of all 51 seats for one bus. tickets = active tickets of that bus."""
    _register_fonts()
    st = _styles(7.5)
    by_seat = {t.seat: t for t in tickets}
    paid = [t for t in tickets if t.payment_status == "paid"]
    pending = [t for t in tickets if t.payment_status != "paid"]

    story = [
        _p("በኩር ባስ — የተሳፋሪዎች ዝርዝር", st["title"], bold=True),
        Spacer(1, 3 * mm),
        _p(f"{route.origin_am} → {route.destination_am}", st["h"], bold=True),
        _p(
            f"ቀን፦ {format_ethiopian(travel_date)} ({travel_date:%d %b %Y})   ·   "
            f"የመነሻ ሰዓት፦ {departure.label_am} ({departure.time:%H:%M})   ·   ወንበር፦ {SEATS_PER_BUS}",
            st["n"],
        ),
        Spacer(1, 3 * mm),
    ]

    header = ["ወንበር", "ተሳፋሪ", "ስልክ", "ደረሰኝ ቁ.", "ክፍያ", "ሁኔታ", "ቅርንጫፍ / የሸጠው"]
    rows = [[_p(h, st["b"], bold=True) for h in header]]
    pending_rows = []
    for seat in range(1, SEATS_PER_BUS + 1):
        t = by_seat.get(seat)
        if t:
            rows.append([
                _p(str(seat), st["b"]), _p(t.passenger_name, st["n"]), _p(t.phone, st["n"]),
                _p(t.receipt_label, st["n"]), _p(_method(t), st["n"]), _p(_status(t), st["n"]),
                _p(f"{t.branch.name_am} / {staff_name(t.sold_by)}", st["n"]),
            ])
            if t.payment_status != "paid":
                pending_rows.append(len(rows) - 1)
        else:
            rows.append([_p(str(seat), st["b"]), _p("—", st["s"]), "", "", "", "", ""])

    table = Table(rows, colWidths=[12 * mm, 37 * mm, 24 * mm, 18 * mm, 33 * mm, 24 * mm, 34 * mm], repeatRows=1)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f2ede6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 0.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.9),
    ]
    for r in pending_rows:
        style.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#fff4d6")))
    table.setStyle(TableStyle(style))
    story += [table, Spacer(1, 3 * mm)]

    story.append(_p(
        f"የተሸጡ፦ {len(tickets)}/{SEATS_PER_BUS}   ·   ባዶ ወንበሮች፦ {SEATS_PER_BUS - len(tickets)}   ·   "
        f"የተከፈለ፦ {birr(sum(t.price for t in paid))}   ·   "
        f"ያልተረጋገጠ ክፍያ፦ {len(pending)} ({birr(sum(t.price for t in pending))})",
        st["b"], bold=True,
    ))
    story.append(_p(f"መጨረሻ የተሻሻለው፦ {updated}", st["s"]))

    buf = io.BytesIO()
    SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=10 * mm, rightMargin=10 * mm, topMargin=10 * mm, bottomMargin=10 * mm,
        title="Passenger list",
    ).build(story)
    return buf.getvalue()


def build_ticket(t):
    """A6 printable ticket."""
    _register_fonts()
    st = _styles(10)
    lines = [
        ("ቀን", f"{format_ethiopian(t.travel_date)} ({t.travel_date:%d %b %Y})"),
        ("የመነሻ ሰዓት", t.departure.label_am),
        ("ወንበር", str(t.seat)),
        ("ዋጋ", birr(t.price)),
        ("የክፍያ ዘዴ", _method(t)),
        ("ሁኔታ", _status(t)),
        ("ቅርንጫፍ", t.branch.name_am),
        ("የሸጠው", staff_name(t.sold_by)),
    ]
    rows = [[_p(k, st["s"]), _p(v, st["b"], bold=True)] for k, v in lines]
    table = Table(rows, colWidths=[24 * mm, 59 * mm])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))

    story = [
        _p(f"በኩር ባስ   ·   {t.receipt_label}", st["h"], bold=True),
        Spacer(1, 2 * mm),
        _p(f"{t.route.origin_am} → {t.route.destination_am}", st["title"], bold=True),
        _p(f"{t.passenger_name} · {t.phone}", st["n"]),
        Spacer(1, 3 * mm),
        table,
        Spacer(1, 3 * mm),
        _p(f"የተቆረጠበት፦ {t.sold_at:%Y-%m-%d %H:%M}", st["s"]),
    ]
    buf = io.BytesIO()
    SimpleDocTemplate(
        buf, pagesize=A6, leftMargin=8 * mm, rightMargin=8 * mm, topMargin=8 * mm, bottomMargin=8 * mm,
        title=f"Ticket {t.id}",
    ).build(story)
    return buf.getvalue()
