import os
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# ReportLab imports
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

from config.settings import logger, REPORT_CONFIG

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to calculate total page count dynamically
    and draw consistent headers and footers on all pages.
    """
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_header_footer(num_pages)
            super().showPage()
        super().save()

    def draw_header_footer(self, page_count: int) -> None:
        """Draw header and footer on each page"""
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor(REPORT_CONFIG['brand_color']))
        
        # Header
        self.drawString(54, 750, "AUTOMATED BUSINESS PERFORMANCE REPORT")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor(REPORT_CONFIG['accent_color']))
        self.drawRightString(558, 750, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        self.setStrokeColor(colors.HexColor(REPORT_CONFIG['border_color']))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer
        self.line(54, 55, 558, 55)
        self.drawString(54, 42, "CONFIDENTIAL — FOR INTERNAL USE ONLY")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 42, page_text)
        
        self.restoreState()


class ReportGenerator:
    """
    Generates premium business reports in PDF and Excel formats
    """
    
    def __init__(self, analytics: Dict[str, Any], cleaned_df: Optional[pd.DataFrame] = None) -> None:
        """
        Initialize report generator
        
        Args:
            analytics: Dictionary containing analytics metrics
            cleaned_df: Optional cleaned DataFrame for data sheet
        """
        self.analytics = analytics
        self.df = cleaned_df
        os.makedirs('reports', exist_ok=True)
        
    def generate_excel_report(self, output_path: str = 'reports/report.xlsx') -> None:
        """
        Generates a premium Excel report with multiple sheets:
        - Dashboard: KPI cards, top products, monthly revenue
        - Cleaned Data: Full transactional data export
        
        Args:
            output_path: Output file path for Excel report
        """
        logger.info(f"Generating Excel report at: {output_path}...")
        
        wb = Workbook()
        
        # ----------------- SHEET 1: DASHBOARD -----------------
        ws_dash = wb.active
        ws_dash.title = "Executive Dashboard"
        ws_dash.views.sheetView[0].showGridLines = True
        
        # Typography and Colors
        font_family = "Segoe UI"
        navy_fill = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
        light_blue_fill = PatternFill(start_color="F0F4F8", end_color="F0F4F8", fill_type="solid")
        accent_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        
        font_title = Font(name=font_family, size=18, bold=True, color="FFFFFF")
        font_section = Font(name=font_family, size=13, bold=True, color="1B365D")
        font_header = Font(name=font_family, size=11, bold=True, color="FFFFFF")
        font_kpi_label = Font(name=font_family, size=9, bold=True, color="475569")
        font_kpi_val = Font(name=font_family, size=14, bold=True, color="1B365D")
        font_data = Font(name=font_family, size=10)
        font_data_bold = Font(name=font_family, size=10, bold=True)
        
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )
        
        # Title Block
        ws_dash.merge_cells("B2:H3")
        title_cell = ws_dash["B2"]
        title_cell.value = "Sales & Operations Business Dashboard"
        title_cell.font = font_title
        title_cell.fill = navy_fill
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Extract KPI values
        rev = self.analytics.get('total_revenue', 0)
        orders = self.analytics.get('total_orders', 0)
        aov = self.analytics.get('avg_order_value', 0)
        
        # Find Top Product and Best Month
        top_prod_df = self.analytics.get('top_products')
        best_month_df = self.analytics.get('monthly_revenue')
        
        top_product_name = "N/A"
        if top_prod_df is not None and not top_prod_df.empty:
            top_product_name = str(top_prod_df.iloc[0]['product_name'])
            # truncate name if too long for KPI card
            if len(top_product_name) > 18:
                top_product_name = top_product_name[:15] + "..."
                
        best_month = "N/A"
        if best_month_df is not None and not best_month_df.empty:
            best_month_row = best_month_df.loc[best_month_df['monthly_revenue'].idxmax()]
            best_month = best_month_row['month']
            
        # KPI Cards placement
        kpis = [
            ("TOTAL REVENUE", rev, "$#,##0.00", "B", "C"),
            ("TOTAL ORDERS", orders, "#,##0", "D", "D"),
            ("AVG ORDER VALUE", aov, "$#,##0.00", "E", "E"),
            ("BEST MONTH", best_month, "@", "F", "F"),
            ("TOP PRODUCT", top_product_name, "@", "G", "H")
        ]
        
        for label, val, num_fmt, start_col, end_col in kpis:
            # Merge cell range for KPI
            cell_lbl_range = f"{start_col}5:{end_col}5"
            cell_val_range = f"{start_col}6:{end_col}6"
            
            ws_dash.merge_cells(cell_lbl_range)
            ws_dash.merge_cells(cell_val_range)
            
            lbl_cell = ws_dash[f"{start_col}5"]
            lbl_cell.value = label
            lbl_cell.font = font_kpi_label
            lbl_cell.fill = light_blue_fill
            lbl_cell.alignment = Alignment(horizontal="center", vertical="center")
            lbl_cell.border = thin_border
            
            val_cell = ws_dash[f"{start_col}6"]
            val_cell.value = val
            val_cell.font = font_kpi_val
            val_cell.fill = light_blue_fill
            val_cell.alignment = Alignment(horizontal="center", vertical="center")
            val_cell.number_format = num_fmt
            val_cell.border = thin_border
            
            # Apply border to all cells in the merged ranges
            for r in range(5, 7):
                cols = [start_col] if start_col == end_col else [start_col, end_col]
                if len(cols) > 1 and start_col == 'G': # For H as well
                    cols = ['G', 'H']
                for c in cols:
                    ws_dash[f"{c}{r}"].border = thin_border
                    
        # ---------------- Table 1: Top 5 Products ----------------
        ws_dash["B9"] = "🏆 Top 5 Products by Quantity Sold"
        ws_dash["B9"].font = font_section
        
        headers_p = ["Product Name", "Qty Sold", "Orders Count"]
        cols_p = ["B", "C", "D"]
        for idx, h in enumerate(headers_p):
            cell = ws_dash[f"{cols_p[idx]}11"]
            cell.value = h
            cell.font = font_header
            cell.fill = navy_fill
            cell.alignment = Alignment(horizontal="left" if idx==0 else "right", vertical="center")
            cell.border = thin_border
            
        curr_row = 12
        if top_prod_df is not None:
            for _, row in top_prod_df.iterrows():
                ws_dash[f"B{curr_row}"] = row['product_name']
                ws_dash[f"C{curr_row}"] = row['total_qty']
                ws_dash[f"D{curr_row}"] = row['num_orders']
                
                # Casing & borders
                for col_idx, c in enumerate(cols_p):
                    cell = ws_dash[f"{c}{curr_row}"]
                    cell.font = font_data
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal="left" if col_idx==0 else "right", vertical="center")
                    if col_idx == 1:
                        cell.number_format = "#,##0"
                    elif col_idx == 2:
                        cell.number_format = "#,##0"
                curr_row += 1
                
        # ---------------- Table 2: Monthly Revenue ----------------
        ws_dash["F9"] = "📅 Monthly Sales Breakdown"
        ws_dash["F9"].font = font_section
        
        headers_m = ["Month", "Revenue", "Orders"]
        cols_m = ["F", "G", "H"]
        for idx, h in enumerate(headers_m):
            cell = ws_dash[f"{cols_m[idx]}11"]
            cell.value = h
            cell.font = font_header
            cell.fill = navy_fill
            cell.alignment = Alignment(horizontal="left" if idx==0 else "right", vertical="center")
            cell.border = thin_border
            
        curr_row = 12
        if best_month_df is not None:
            for _, row in best_month_df.iterrows():
                ws_dash[f"F{curr_row}"] = row['month']
                ws_dash[f"G{curr_row}"] = row['monthly_revenue']
                ws_dash[f"H{curr_row}"] = row['orders']
                
                # Casing & borders
                for col_idx, c in enumerate(cols_m):
                    cell = ws_dash[f"{c}{curr_row}"]
                    cell.font = font_data
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal="left" if col_idx==0 else "right", vertical="center")
                    if col_idx == 1:
                        cell.number_format = "$#,##0.00"
                    elif col_idx == 2:
                        cell.number_format = "#,##0"
                curr_row += 1
                
        # Format columns width for Dashboard
        for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
            if col == 'A':
                ws_dash.column_dimensions[col].width = 3
            elif col == 'B':
                ws_dash.column_dimensions[col].width = 35
            elif col in ['C', 'D', 'E', 'F', 'G', 'H']:
                ws_dash.column_dimensions[col].width = 16

        # ----------------- SHEET 2: CLEANED DATA -----------------
        if self.df is not None:
            ws_data = wb.create_sheet(title="Cleaned Transaction Data")
            ws_data.views.sheetView[0].showGridLines = True
            
            # Write Headers
            headers = list(self.df.columns)
            ws_data.append(headers)
            
            # Style Headers
            for col_idx in range(1, len(headers) + 1):
                cell = ws_data.cell(row=1, column=col_idx)
                cell.font = font_header
                cell.fill = navy_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = thin_border
                
            # Write Data
            # Note: chunk writing or simple loop. Since Superstore is 9994 rows, a loop is fast
            logger.debug("Writing raw data rows to Excel...")
            
            # Convert timestamp columns to strings or formatted formats for writing
            data_to_write = self.df.copy()
            for col in data_to_write.select_dtypes(include=['datetime', 'datetimetz']).columns:
                data_to_write[col] = data_to_write[col].dt.strftime('%Y-%m-%d')
                
            for row in data_to_write.values.tolist():
                ws_data.append(row)
                
            # Format numbers and adjust widths on Data Sheet
            logger.debug("Formatting cells and adjusting columns...")
            for col_idx, col_name in enumerate(headers, 1):
                col_letter = get_column_letter(col_idx)
                
                # Check column type
                is_numeric = pd.api.types.is_numeric_dtype(self.df[col_name])
                is_date = 'date' in col_name.lower() or pd.api.types.is_datetime64_any_dtype(self.df[col_name])
                
                # Iterate rows to set styles (skip header)
                max_len = len(str(col_name))
                for row_idx in range(2, len(data_to_write) + 2):
                    cell = ws_data.cell(row=row_idx, column=col_idx)
                    cell.font = font_data
                    cell.border = thin_border
                    
                    val = cell.value
                    if val is not None:
                        max_len = max(max_len, len(str(val)))
                        
                    if is_numeric:
                        cell.alignment = Alignment(horizontal="right")
                        if 'price' in col_name.lower() or 'sales' in col_name.lower() or 'profit' in col_name.lower() or 'discount' in col_name.lower():
                            cell.number_format = "$#,##0.00"
                        else:
                            cell.number_format = "#,##0"
                    elif is_date:
                        cell.alignment = Alignment(horizontal="center")
                    else:
                        cell.alignment = Alignment(horizontal="left")
                        
                ws_data.column_dimensions[col_letter].width = min(max_len + 4, 40)
                
        wb.save(output_path)
        logger.info(f"Excel report saved successfully at: {output_path}")

    def generate_pdf_report(self, output_path: str = 'reports/report.pdf') -> None:
        """
        Generates a premium PDF report using ReportLab with:
        - Sleek title page
        - KPI cards
        - Ordered tables
        - Structured layout
        
        Args:
            output_path: Output file path for PDF report
        """
        logger.info(f"Generating PDF report at: {output_path}...")
        
        # Setup document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=72,
            bottomMargin=72
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=28,
            textColor=colors.HexColor('#1B365D'),
            spaceAfter=6
        )
        
        subtitle_style = ParagraphStyle(
            'DocSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#5C768D'),
            spaceAfter=25
        )
        
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#1B365D'),
            spaceBefore=15,
            spaceAfter=8,
            keepWithNext=True
        )
        
        cell_header_style_l = ParagraphStyle(
            'CellHeaderL',
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=11,
            textColor=colors.white,
            alignment=0 # Left
        )
        
        cell_header_style_r = ParagraphStyle(
            'CellHeaderR',
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=11,
            textColor=colors.white,
            alignment=2 # Right
        )
        
        cell_style_l = ParagraphStyle(
            'CellL',
            fontName='Helvetica',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#2D3748'),
            alignment=0 # Left
        )
        
        cell_style_r = ParagraphStyle(
            'CellR',
            fontName='Helvetica',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#2D3748'),
            alignment=2 # Right
        )
        
        kpi_title_style = ParagraphStyle(
            'KPITitle',
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#475569'),
            alignment=1 # Center
        )
        
        kpi_value_style = ParagraphStyle(
            'KPIValue',
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=14,
            textColor=colors.HexColor('#1B365D'),
            alignment=1 # Center
        )

        story = []
        
        # Title and metadata
        story.append(Paragraph("Business Performance Report", title_style))
        story.append(Paragraph(f"Sales and Operations Performance Analysis • Period: Lifetime", subtitle_style))
        story.append(Spacer(1, 10))
        
        # ----------------- KPI Cards Section -----------------
        story.append(Paragraph("Executive Summary", section_style))
        
        rev = self.analytics.get('total_revenue', 0)
        orders = self.analytics.get('total_orders', 0)
        aov = self.analytics.get('avg_order_value', 0)
        
        # Find Top Product and Best Month
        top_prod_df = self.analytics.get('top_products')
        best_month_df = self.analytics.get('monthly_revenue')
        
        top_product_name = "N/A"
        if top_prod_df is not None and not top_prod_df.empty:
            top_product_name = str(top_prod_df.iloc[0]['product_name'])
            if len(top_product_name) > 25:
                top_product_name = top_product_name[:22] + "..."
                
        best_month = "N/A"
        if best_month_df is not None and not best_month_df.empty:
            best_month_row = best_month_df.loc[best_month_df['monthly_revenue'].idxmax()]
            best_month = best_month_row['month']
            
        # Formulate KPI Table
        # 5 columns of equal widths: 504 / 5 = 100.8 points each
        kpi_data = [
            [
                Paragraph("TOTAL REVENUE", kpi_title_style),
                Paragraph("TOTAL ORDERS", kpi_title_style),
                Paragraph("AVG ORDER VALUE", kpi_title_style),
                Paragraph("BEST MONTH", kpi_title_style),
                Paragraph("TOP SELLING PRODUCT", kpi_title_style)
            ],
            [
                Paragraph(f"${rev:,.2f}", kpi_value_style),
                Paragraph(f"{orders:,}", kpi_value_style),
                Paragraph(f"${aov:,.2f}", kpi_value_style),
                Paragraph(best_month, kpi_value_style),
                Paragraph(top_product_name, kpi_value_style)
            ]
        ]
        
        kpi_table = Table(kpi_data, colWidths=[100.8]*5)
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 2),
            ('TOPPADDING', (0, 1), (-1, 1), 2),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 25))
        
        # ----------------- Tables Section -----------------
        # Column container layout for tables side-by-side or stacked
        # Let's stack them for neatness and clear width space, but style beautifully.
        
        # Top 5 Products Table
        story.append(Paragraph("Top 5 Selling Products", section_style))
        prod_table_data = [[
            Paragraph("Product Name", cell_header_style_l),
            Paragraph("Quantity Sold", cell_header_style_r),
            Paragraph("Order Count", cell_header_style_r)
        ]]
        
        if top_prod_df is not None:
            for _, row in top_prod_df.iterrows():
                prod_table_data.append([
                    Paragraph(row['product_name'], cell_style_l),
                    Paragraph(f"{int(row['total_qty']):,}", cell_style_r),
                    Paragraph(f"{int(row['num_orders']):,}", cell_style_r)
                ])
                
        # Total printable width is 504. Column widths: 344, 80, 80
        prod_table = Table(prod_table_data, colWidths=[344, 80, 80])
        prod_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B365D')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
        ]))
        story.append(prod_table)
        story.append(Spacer(1, 25))
        
        # Monthly Revenue Table
        story.append(Paragraph("Monthly Sales Performance", section_style))
        month_table_data = [[
            Paragraph("Month", cell_header_style_l),
            Paragraph("Revenue", cell_header_style_r),
            Paragraph("Orders Count", cell_header_style_r)
        ]]
        
        if best_month_df is not None:
            for _, row in best_month_df.iterrows():
                month_table_data.append([
                    Paragraph(row['month'], cell_style_l),
                    Paragraph(f"${row['monthly_revenue']:,.2f}", cell_style_r),
                    Paragraph(f"{int(row['orders']):,}", cell_style_r)
                ])
                
        # Widths: 204, 150, 150
        month_table = Table(month_table_data, colWidths=[204, 150, 150])
        month_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B365D')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
        ]))
        story.append(month_table)
        
        # Build document
        doc.build(story, canvasmaker=NumberedCanvas)
        logger.info(f"PDF report saved successfully at: {output_path}")


if __name__ == "__main__":
    # Test script with dummy analytics data if executed directly
    logger.info("Testing report generator with dummy data...")
    dummy_top_products = pd.DataFrame([
        {'product_name': 'Hon Deluxe Fabric Upholstered Stacking Chair', 'total_qty': 120, 'num_orders': 45},
        {'product_name': 'Bush Somerset Collection Bookcase', 'total_qty': 95, 'num_orders': 30},
        {'product_name': 'Self-Adhesive Address Labels', 'total_qty': 80, 'num_orders': 25},
        {'product_name': 'Mitel 5320 IP Phone VoIP', 'total_qty': 75, 'num_orders': 20},
        {'product_name': 'Newell 322', 'total_qty': 60, 'num_orders': 15}
    ])
    
    dummy_monthly_revenue = pd.DataFrame([
        {'month': '2026-01', 'monthly_revenue': 125000.0, 'orders': 80},
        {'month': '2026-02', 'monthly_revenue': 142000.0, 'orders': 95},
        {'month': '2026-03', 'monthly_revenue': 168000.0, 'orders': 110},
        {'month': '2026-04', 'monthly_revenue': 155000.0, 'orders': 105},
        {'month': '2026-05', 'monthly_revenue': 190000.0, 'orders': 130}
    ])
    
    dummy_analytics = {
        'total_revenue': 780000.0,
        'total_orders': 520,
        'avg_order_value': 1500.0,
        'top_products': dummy_top_products,
        'monthly_revenue': dummy_monthly_revenue
    }
    
    dummy_df = pd.DataFrame([
        {'Order ID': 'CA-2026-101', 'Product Name': 'Laptop', 'Quantity': 2, 'Sales': 1200.00, 'Order Date': pd.Timestamp('2026-06-01')},
        {'Order ID': 'CA-2026-102', 'Product Name': 'Mouse', 'Quantity': 5, 'Sales': 150.00, 'Order Date': pd.Timestamp('2026-06-02')}
    ])
    
    gen = ReportGenerator(dummy_analytics, dummy_df)
    gen.generate_excel_report('reports/test_report.xlsx')
    gen.generate_pdf_report('reports/test_report.pdf')
    logger.info("Done testing!")
