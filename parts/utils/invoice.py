# invoices.py

from io import BytesIO
import os

from django.conf import settings

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image
)


def format_currency(value):
    """
    Format currency as:
    KES 12,500.00
    """
    try:
        return f"KES {float(value):,.2f}"
    except Exception:
        return f"KES {value}"


def generate_invoice_pdf(order):
    """
    Generate branded PDF invoice
    for Dumara Auto Spares.
    """

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )

    styles = getSampleStyleSheet()

    # ==========================================
    # BRAND COLORS
    # ==========================================

    BRAND_RED = colors.HexColor("#C62828")
    BRAND_GOLD = colors.HexColor("#D4AF37")
    BRAND_GREEN = colors.HexColor("#0F6B3A")
    BRAND_BLACK = colors.HexColor("#111111")
    LIGHT_GREY = colors.HexColor("#F5F5F5")

    # ==========================================
    # CUSTOM STYLES
    # ==========================================

    company_style = ParagraphStyle(
        "CompanyStyle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=BRAND_RED,
        fontSize=24,
        leading=28,
    )

    invoice_style = ParagraphStyle(
        "InvoiceStyle",
        parent=styles["Heading2"],
        alignment=TA_CENTER,
        textColor=BRAND_GOLD,
    )

    section_style = ParagraphStyle(
        "SectionStyle",
        parent=styles["Heading3"],
        textColor=BRAND_GREEN,
    )

    elements = []

    # ==========================================
    # LOGO
    # ==========================================

    logo_path = os.path.join(
        settings.MEDIA_ROOT,
        "parts",
        "logo.png"
    )

    if os.path.exists(logo_path):

        logo = Image(
            logo_path,
            width=180,
            height=90
        )

        logo.hAlign = "CENTER"

        elements.append(logo)

    elements.append(Spacer(1, 10))

    # ==========================================
    # COMPANY DETAILS
    # ==========================================

    elements.append(
        Paragraph(
            settings.COMPANY_NAME.upper(),
            company_style
        )
    )

    elements.append(
        Paragraph(
            settings.COMPANY_TAGLINE,
            styles["Italic"]
        )
    )

    elements.append(
        Paragraph(
            """
            Nairobi, Kenya<br/>
            Phone: +254 XXX XXX XXX<br/>
            Email: sales@dumaraautospares.com
            """,
            styles["BodyText"]
        )
    )

    elements.append(Spacer(1, 15))

    # ==========================================
    # INVOICE HEADER
    # ==========================================

    elements.append(
        Paragraph(
            f"Invoice #{order.invoice_number}",
            invoice_style
        )
    )

    elements.append(Spacer(1, 20))

    # ==========================================
    # CUSTOMER DETAILS
    # ==========================================

    customer_name = ""

    if hasattr(order, "first_name"):
        customer_name = (
            f"{order.first_name or ''} "
            f"{order.last_name or ''}"
        ).strip()

    if not customer_name:
        customer_name = getattr(
            order,
            "customer_name",
            "Customer"
        )

    order_details = f"""
    <b>Invoice Number:</b> {order.invoice_number}<br/>
    <b>Order Date:</b> {order.created_at.strftime('%d %b %Y')}<br/>
    <b>Customer:</b> {customer_name}<br/>
    <b>Email:</b> {order.email or '-'}<br/>
    <b>Phone:</b> {order.phone}<br/>
    """

    elements.append(
        Paragraph(
            order_details,
            styles["BodyText"]
        )
    )

    elements.append(Spacer(1, 15))

    # ==========================================
    # DELIVERY DETAILS
    # ==========================================

    address = getattr(order, "address", "")
    town = getattr(order, "town", "")
    county = getattr(order, "county", "")

    if address or town or county:

        elements.append(
            Paragraph(
                "Delivery Information",
                section_style
            )
        )

        delivery_text = f"""
        <b>Address:</b> {address}<br/>
        <b>Town:</b> {town}<br/>
        <b>County:</b> {county}<br/>
        """

        elements.append(
            Paragraph(
                delivery_text,
                styles["BodyText"]
            )
        )

        elements.append(Spacer(1, 15))

    # ==========================================
    # ITEMS TABLE
    # ==========================================

    data = [[
        "Part",
        "Part Number",
        "Qty",
        "Unit Price",
        "Subtotal"
    ]]

    for item in order.items.all():

        subtotal = (
            item.subtotal
            if hasattr(item, "subtotal")
            else item.price * item.quantity
        )

        data.append([
            str(item.part_name),
            str(item.part_number),
            str(item.quantity),
            format_currency(item.price),
            format_currency(subtotal),
        ])

    data.append([
        "",
        "",
        "",
        "TOTAL",
        format_currency(order.total)
    ])

    table = Table(
        data,
        colWidths=[
            170,
            100,
            50,
            90,
            100
        ]
    )

    table.setStyle(
        TableStyle([

            # Header
            (
                'BACKGROUND',
                (0, 0),
                (-1, 0),
                BRAND_GREEN
            ),

            (
                'TEXTCOLOR',
                (0, 0),
                (-1, 0),
                colors.white
            ),

            (
                'FONTNAME',
                (0, 0),
                (-1, 0),
                'Helvetica-Bold'
            ),

            (
                'FONTSIZE',
                (0, 0),
                (-1, 0),
                10
            ),

            # Body
            (
                'GRID',
                (0, 0),
                (-1, -1),
                1,
                colors.grey
            ),

            (
                'BACKGROUND',
                (0, 1),
                (-1, -2),
                colors.white
            ),

            # Total Row
            (
                'BACKGROUND',
                (0, -1),
                (-1, -1),
                BRAND_GOLD
            ),

            (
                'FONTNAME',
                (0, -1),
                (-1, -1),
                'Helvetica-Bold'
            ),

            (
                'TEXTCOLOR',
                (0, -1),
                (-1, -1),
                BRAND_BLACK
            ),

            (
                'ALIGN',
                (2, 0),
                (-1, -1),
                'CENTER'
            ),

            (
                'VALIGN',
                (0, 0),
                (-1, -1),
                'MIDDLE'
            ),
        ])
    )

    elements.append(table)

    elements.append(Spacer(1, 20))

    # ==========================================
    # PAYMENT INFORMATION
    # ==========================================

    elements.append(
        Paragraph(
            "Payment Information",
            section_style
        )
    )

    payment_method = getattr(
        order,
        "payment_method",
        "N/A"
    )

    payment_status = getattr(
        order,
        "payment_status",
        "Pending"
    )

    payment_text = f"""
    <b>Payment Method:</b> {str(payment_method).upper()}<br/>
    <b>Payment Status:</b> {payment_status}<br/>
    """

    elements.append(
        Paragraph(
            payment_text,
            styles["BodyText"]
        )
    )

    elements.append(Spacer(1, 20))

    # ==========================================
    # THANK YOU MESSAGE
    # ==========================================

    elements.append(
        Paragraph(
            """
            Thank you for choosing
            Dumara Auto Spares.

            We appreciate your business
            and look forward to serving you again.
            """,
            styles["Italic"]
        )
    )

    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            "<font color='#C62828'><b>DUMARA AUTO SPARES</b></font>",
            styles["BodyText"]
        )
    )

    # ==========================================
    # BUILD PDF
    # ==========================================

    doc.build(elements)

    pdf = buffer.getvalue()

    buffer.close()

    return pdf
