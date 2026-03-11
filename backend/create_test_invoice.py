"""Generate a test PDF invoice matching PO-2026-0001 data."""

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def create_invoice():
    doc = SimpleDocTemplate(
        "../frontend/test_invoice_pfizer.pdf",
        pagesize=letter,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title2", parent=styles["Title"], fontSize=20, spaceAfter=6)
    heading = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=13, spaceAfter=4)
    normal = styles["Normal"]

    elements = []

    # Header
    elements.append(Paragraph("INVOICE", title_style))
    elements.append(Spacer(1, 8))

    # Vendor info
    elements.append(Paragraph("<b>From:</b> Pfizer Chemicals Ltd", normal))
    elements.append(Paragraph("235 East 42nd Street, New York, NY 10017", normal))
    elements.append(Paragraph("Tax ID: US-TAX-90210", normal))
    elements.append(Spacer(1, 12))

    # Invoice metadata
    meta = [
        ["Invoice Number:", "INV-PFZ-2026-0042"],
        ["Invoice Date:", "2026-03-01"],
        ["Currency:", "USD"],
        ["Payment Terms:", "Net30"],
        ["PO Reference:", "PO-2026-0001"],
        ["Vendor ID:", "VEND-001"],
    ]
    meta_table = Table(meta, colWidths=[1.8 * inch, 3 * inch])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 16))

    # Bill To
    elements.append(Paragraph("<b>Bill To:</b> Eli Lilly & Company", normal))
    elements.append(Paragraph("Lilly Corporate Center, Indianapolis, IN 46285", normal))
    elements.append(Spacer(1, 16))

    # Line items
    elements.append(Paragraph("Line Items", heading))
    line_data = [
        ["Line", "Description", "Qty", "UoM", "Unit Price", "Total"],
        ["10", "Acetaminophen API Grade A", "500", "KG", "$50.00", "$25,000.00"],
        ["20", "Ibuprofen Powder USP", "200", "KG", "$75.00", "$15,000.00"],
        ["30", "Chemical Analysis Certificate", "10", "EA", "$500.00", "$5,000.00"],
    ]
    line_table = Table(line_data, colWidths=[0.5 * inch, 2.5 * inch, 0.6 * inch, 0.5 * inch, 1 * inch, 1.1 * inch])
    line_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#354A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
    ]))
    elements.append(line_table)
    elements.append(Spacer(1, 16))

    # Totals
    totals = [
        ["", "", "Subtotal:", "$45,000.00"],
        ["", "", "Tax (0%):", "$0.00"],
        ["", "", "Total Due:", "$45,000.00"],
    ]
    totals_table = Table(totals, colWidths=[2.5 * inch, 1 * inch, 1.2 * inch, 1.1 * inch])
    totals_table.setStyle(TableStyle([
        ("FONTNAME", (2, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("LINEABOVE", (2, -1), (-1, -1), 1, colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 24))

    # Footer
    elements.append(Paragraph("Payment due within 30 days of invoice date.", normal))
    elements.append(Paragraph("Bank: JPMorgan Chase | Account: 8827-4491-0023", normal))

    doc.build(elements)
    print("Created: frontend/test_invoice_pfizer.pdf")


if __name__ == "__main__":
    create_invoice()
