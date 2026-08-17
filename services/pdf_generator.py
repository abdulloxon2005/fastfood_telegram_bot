"""
AKA-UKA MARKET — PDF Report Generator
Generates clean, professional monthly sales and orders report in PDF format.
"""

import io
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm


MONTH_NAMES_UZ = {
    1: "Yanvar", 2: "Fevral", 3: "Mart", 4: "Aprel",
    5: "May", 6: "Iyun", 7: "Iyul", 8: "Avgust",
    9: "Sentyabr", 10: "Oktyabr", 11: "Noyabr", 12: "Dekabr"
}


def generate_monthly_report_pdf(stats: dict) -> bytes:
    """
    Generates a monthly PDF sales report from stats dictionary and returns PDF bytes.
    stats dict should contain:
      - year (int)
      - month (int)
      - total_orders (int)
      - completed_orders (int)
      - cancelled_orders (int)
      - other_orders (int)
      - total_revenue (float)
      - total_discounts (float)
      - products_sold (list of dicts with 'name', 'count', 'price', 'total_sum')
    """
    year = stats.get("year", datetime.datetime.now().year)
    month = stats.get("month", datetime.datetime.now().month)
    month_name = MONTH_NAMES_UZ.get(month, f"{month}-oy")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()

    # Custom typography styles
    style_brand = ParagraphStyle(
        'BrandTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#C62828"),
        alignment=1  # Centered
    )

    style_sub = ParagraphStyle(
        'ReportSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#37474F"),
        alignment=1
    )

    style_period = ParagraphStyle(
        'PeriodBadge',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#E65100"),
        alignment=1
    )

    style_gen_time = ParagraphStyle(
        'GenTime',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#78909C"),
        alignment=1
    )

    style_section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#C62828")
    )

    style_cell_left = ParagraphStyle(
        'CellLeft',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor("#263238")
    )

    style_cell_center = ParagraphStyle(
        'CellCenter',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor("#263238"),
        alignment=1
    )

    style_cell_right = ParagraphStyle(
        'CellRight',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor("#263238"),
        alignment=2
    )

    style_th = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white,
        alignment=1
    )

    style_kpi_label = ParagraphStyle(
        'KPILabel',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#546E7A"),
        alignment=1
    )

    style_kpi_val = ParagraphStyle(
        'KPIValue',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=15,
        textColor=colors.HexColor("#C62828"),
        alignment=1
    )

    elements = []

    # 1. Header Banner
    elements.append(Paragraph("AKA-UKA MARKET", style_brand))
    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph("OYLIK SAVDO VA BUYURTMALAR HISOBOTI", style_sub))
    elements.append(Spacer(1, 2 * mm))
    elements.append(Paragraph(f"Davr: {year}-yil {month_name} oyi", style_period))
    now_str = datetime.datetime.now().strftime("%d.%m.%Y, %H:%M")
    elements.append(Paragraph(f"Hujjat yaratilgan vaqt: {now_str}", style_gen_time))
    elements.append(Spacer(1, 4 * mm))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#C62828"), spaceAfter=12))

    # 2. KPI Summary Cards Table
    total_orders = stats.get("total_orders", 0)
    completed_orders = stats.get("completed_orders", 0)
    cancelled_orders = stats.get("cancelled_orders", 0)
    total_revenue = stats.get("total_revenue", 0.0)
    total_discounts = stats.get("total_discounts", 0.0)

    kpi_data = [
        [
            Paragraph("JAMI BUYURTMALAR", style_kpi_label),
            Paragraph("YETKAZIB BERILGAN", style_kpi_label),
            Paragraph("BEKOR QILINGAN", style_kpi_label),
            Paragraph("JAMI TUSHUM", style_kpi_label),
        ],
        [
            Paragraph(f"{total_orders} ta", style_kpi_val),
            Paragraph(f"{completed_orders} ta", style_kpi_val),
            Paragraph(f"{cancelled_orders} ta", style_kpi_val),
            Paragraph(f"{total_revenue:,.0f} so'm", style_kpi_val),
        ]
    ]

    kpi_table = Table(kpi_data, colWidths=[42 * mm, 42 * mm, 42 * mm, 54 * mm])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FFF8E1")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#FFE082")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#FFE082")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(kpi_table)

    if total_discounts > 0:
        elements.append(Spacer(1, 2 * mm))
        style_discount = ParagraphStyle(
            'DiscountNote',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=8,
            textColor=colors.HexColor("#D84315"),
            alignment=2
        )
        elements.append(Paragraph(f"* Promokodlar orqali berilgan jami chegirma: {total_discounts:,.0f} so'm", style_discount))

    elements.append(Spacer(1, 6 * mm))

    # 3. Products Sales Breakdown Table
    elements.append(Paragraph("SOTILGAN MAHSULOTLAR KESIMIDA TAHLIL", style_section_heading))
    elements.append(Spacer(1, 2 * mm))

    products = stats.get("products_sold", [])

    table_data = [
        [
            Paragraph("№", style_th),
            Paragraph("Mahsulot nomi", style_th),
            Paragraph("Sotilgan soni", style_th),
            Paragraph("Dona narxi", style_th),
            Paragraph("Jami summa", style_th)
        ]
    ]

    total_items_sold = 0

    if products:
        for idx, item in enumerate(products, 1):
            name = item.get("name", "")
            cnt = item.get("count", 0)
            price = item.get("price", 0.0)
            tot = item.get("total_sum", 0.0)
            total_items_sold += cnt

            table_data.append([
                Paragraph(str(idx), style_cell_center),
                Paragraph(name, style_cell_left),
                Paragraph(f"{cnt} dona", style_cell_center),
                Paragraph(f"{price:,.0f} so'm", style_cell_right),
                Paragraph(f"<b>{tot:,.0f} so'm</b>", style_cell_right)
            ])

        # Summary Row
        table_data.append([
            Paragraph("<b>JAMI:</b>", style_cell_center),
            Paragraph(f"<b>{len(products)} xil mahsulot</b>", style_cell_left),
            Paragraph(f"<b>{total_items_sold} dona</b>", style_cell_center),
            Paragraph("-", style_cell_center),
            Paragraph(f"<b>{total_revenue:,.0f} so'm</b>", style_cell_right)
        ])
    else:
        table_data.append([
            Paragraph("1", style_cell_center),
            Paragraph("Ushbu oyda yakunlangan buyurtmalar mavjud emas", style_cell_left),
            Paragraph("0 dona", style_cell_center),
            Paragraph("0 so'm", style_cell_right),
            Paragraph("0 so'm", style_cell_right)
        ])

    col_widths = [12 * mm, 70 * mm, 30 * mm, 32 * mm, 36 * mm]
    prod_table = Table(table_data, colWidths=col_widths, repeatRows=1)

    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#C62828")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E0E0")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#BDBDBD")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]

    # Alternating row colors
    for r in range(1, len(table_data) - (1 if products else 0)):
        if r % 2 == 0:
            t_style.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor("#FAFAFA")))

    if products:
        # Style summary row
        t_style.append(('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#FFF3E0")))
        t_style.append(('LINEABOVE', (0, -1), (-1, -1), 1.5, colors.HexColor("#E65100")))

    prod_table.setStyle(TableStyle(t_style))
    elements.append(prod_table)

    # 4. Footer Note
    elements.append(Spacer(1, 10 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#BDBDBD"), spaceAfter=8))
    style_footer = ParagraphStyle(
        'FooterNote',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#90A4AE"),
        alignment=1
    )
    elements.append(Paragraph("AKA-UKA MARKET avtomatlashtirilgan savdo tizimi orqali shakllantirildi.", style_footer))
    elements.append(Paragraph("Savollar va murojaatlar uchun: +998 90 123 45 67", style_footer))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
