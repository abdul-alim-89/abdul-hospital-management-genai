from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent.parent
FONT_PATH = BASE_DIR / "assets" / "fonts" / "NotoSans-Regular.ttf"

pdfmetrics.registerFont(TTFont("NotoSans", str(FONT_PATH)))  # module load par ek baar


def build_receipt_pdf(receipt) -> bytes:
    print(receipt)
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A5, title=f"Receipt {receipt['receipt_number']}")

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    title_style.fontName = "NotoSans"

    rows = [
        ["Receipt No", str(receipt["receipt_number"])],
        ["Appointment No", str(receipt["appointment_number"])],
        ["Patient", receipt["patient"]],
        ["Doctor", receipt["doctor"]],
        ["Date and Time", receipt["appointment"]],
        ["Fees", f"₹ {receipt['amount']:,.2f}"],
    ]
    table = Table(rows, colWidths=[90, 200])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "NotoSans"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
    ]))

    doc.build([Paragraph("Appointment Receipt", title_style), Spacer(1, 12), table])
    return buf.getvalue()