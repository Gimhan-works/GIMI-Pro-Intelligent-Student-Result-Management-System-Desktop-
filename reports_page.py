import os
import sqlite3
import calendar
import pandas as pd
from datetime import datetime

# FIX: Added QApplication to imports
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
    QLabel, QComboBox, QPushButton, QProgressBar, 
    QFrame, QFileDialog, QScrollArea, QLineEdit, 
    QGraphicsDropShadowEffect, QSizePolicy, QMessageBox,
    QStackedWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QDialog, QApplication
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon

# Import for PDF export
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.pdfgen import canvas
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("PDF export not available. Install reportlab: pip install reportlab")

# --- Constants & Styles ---
COLOR_PRIMARY = "#003366"
COLOR_BG = "#f5f7fa"
COLOR_WHITE = "#ffffff"
COLOR_DANGER = "#dc2626"
COLOR_SUCCESS = "#16a34a"
COLOR_TEXT_MAIN = "#0f172a"
COLOR_TEXT_MUTED = "#64748b"
COLOR_ACCENT_BLUE = "#3b82f6"
COLOR_ACCENT_GREEN = "#10b981"
COLOR_ACCENT_RED = "#ef4444"
COLOR_DIALOG_BG = "#f1f5f9"
COLOR_HEADER_START = "#1e1b4b"
COLOR_HEADER_MID = "#312e81"

# Colors from Students Page for consistency
TABLE_HEADER_BG = "#1E3A5F"
TABLE_HEADER_TEXT = "#FFFFFF"
TABLE_ROW_EVEN = "#FFFFFF"
TABLE_ROW_ODD = "#F2F2F2"
TABLE_GRID_COLOR = "#CCCCCC"
TABLE_TEXT_COLOR = "#333333"
TABLE_SELECTION_BG = "#1E3A5F"
TABLE_SELECTION_TEXT = "#FFFFFF"

# PDF Colors
PDF_HEADER_BG = "#1E3A5F"
PDF_HEADER_TEXT = "#FFFFFF"
PDF_ROW_EVEN = "#FFFFFF"
PDF_ROW_ODD = "#F2F2F2"
PDF_GRID_COLOR = "#CCCCCC"
PDF_TEXT_COLOR = "#333333"
PDF_TITLE_COLOR = "#1E3A5F"
PDF_FOOTER_COLOR = "#666666"

FONT_FAMILY = "Segoe UI"

# Styles
STYLES = f"""
    QWidget {{ 
        font-family: '{FONT_FAMILY}', sans-serif; 
        font-size: 14px; 
        color: {COLOR_TEXT_MAIN}; 
    }}
    QComboBox, QLineEdit {{ 
        background-color: #FFFFFF; 
        border: 1px solid #D1D5DB; 
        border-radius: 6px; 
        padding: 6px 12px; 
        min-height: 24px; 
        font-size: 10pt;
    }}
    QLineEdit:focus, QComboBox:focus {{ 
        border: 1px solid {COLOR_ACCENT_BLUE}; 
    }}
    QPushButton {{ 
        border-radius: 6px; 
        padding: 8px 16px; 
        font-weight: 600; 
        color: white; 
        min-height: 24px; 
        border: none; 
        font-size: 10pt;
    }}
    /* Table Styles */
    QTableWidget {{ 
        background-color: {TABLE_ROW_EVEN}; 
        border: 1px solid {TABLE_GRID_COLOR}; 
        border-radius: 8px; 
        outline: none;
        gridline-color: {TABLE_GRID_COLOR};
        alternate-background-color: {TABLE_ROW_ODD};
        font-family: 'Noto Sans', 'Segoe UI', sans-serif;
        font-size: 11pt;
        color: {TABLE_TEXT_COLOR};
    }}
    QHeaderView::section {{ 
        background-color: {TABLE_HEADER_BG}; 
        color: {TABLE_HEADER_TEXT}; 
        font-weight: bold; 
        padding: 4px 8px;           
        border: none;
        border-right: 1px solid {TABLE_HEADER_BG};
        text-align: center;
        font-size: 10pt;            
        qproperty-wordWrap: true;   
    }}
    QHeaderView::section:last {{ border-right: none; }}
    QTableWidget::item {{ 
        border-right: 1px solid {TABLE_GRID_COLOR};
        border-bottom: 1px solid {TABLE_GRID_COLOR};
        padding: 6px 10px;
        font-size: 11pt;
        color: {TABLE_TEXT_COLOR};
    }}
    QTableWidget::item:selected {{ 
        background-color: {TABLE_SELECTION_BG}; 
        color: {TABLE_SELECTION_TEXT}; 
        border-right: 1px solid {TABLE_GRID_COLOR};
        border-bottom: 1px solid {TABLE_GRID_COLOR};
        font-weight: 500;
    }}
    QTableWidget::item:focus {{
        border: none;
        outline: none;
    }}
    QScrollBar:vertical {{
        background-color: #f5f5f5;
        width: 12px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background-color: #c1c1c1;
        min-height: 20px;
        border-radius: 6px;
    }}
"""

# --- Custom Modern Dialog Classes ---
class BaseModernDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(450)

    def setup_base_ui(self, title_text, subtitle_text=""):
        def add_shadow(widget, blur=30, opacity=40, y_offset=8):
            shadow = QGraphicsDropShadowEffect(widget)
            shadow.setBlurRadius(blur)
            shadow.setColor(QColor(0, 0, 0, opacity))
            shadow.setOffset(0, y_offset)
            widget.setGraphicsEffect(shadow)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        self.container = QFrame()
        self.container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_DIALOG_BG}; 
                border: 0.3px solid #cbd5e1;
                border-radius: 16px;
            }}
        """)
        add_shadow(self.container)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLOR_HEADER_START}, stop:1 {COLOR_HEADER_MID});
            border-top-left-radius: 15px;
            border-top-right-radius: 15px;
            border-bottom: none;
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(25, 20, 25, 20)
        
        t_lbl = QLabel(title_text)
        t_lbl.setStyleSheet(f"font-size: 14pt; font-weight: 700; color: white; font-family: '{FONT_FAMILY}'; border: none;")
        header_layout.addWidget(t_lbl)

        if subtitle_text:
            s_lbl = QLabel(subtitle_text)
            s_lbl.setStyleSheet(f"font-size: 10pt; color: #e2e8f0; font-family: '{FONT_FAMILY}'; border: none;")
            header_layout.addWidget(s_lbl)
        
        container_layout.addWidget(header)

        self.body_frame = QFrame()
        self.body_frame.setStyleSheet("border: none; background: transparent;")
        self.body_layout = QVBoxLayout(self.body_frame)
        self.body_layout.setContentsMargins(30, 25, 30, 25)
        self.body_layout.setSpacing(15)
        container_layout.addWidget(self.body_frame)

        self.footer_frame = QFrame()
        self.footer_frame.setStyleSheet(f"""
            background-color: #f8fafc; 
            border-bottom-left-radius: 15px; 
            border-bottom-right-radius: 15px; 
            border-top: 1px solid #e2e8f0;
        """)
        self.footer_layout = QHBoxLayout(self.footer_frame)
        self.footer_layout.setContentsMargins(20, 20, 20, 20)
        self.footer_layout.addStretch()
        container_layout.addWidget(self.footer_frame)

        layout.addWidget(self.container)

    def add_button(self, text, color, slot, is_primary=False):
        btn = QPushButton(text)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setAutoDefault(True)
        if is_primary:
            btn.setDefault(True)
            
        if not is_primary:
            style = f"""
                QPushButton {{
                    background-color: white; color: {COLOR_TEXT_MAIN};
                    border: 1px solid #cbd5e1; padding: 10px 24px;
                    border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                    min-width: 90px;
                }}
                QPushButton:hover {{ background-color: #f8fafc; }}
            """
        else:
            style = f"""
                QPushButton {{
                    background-color: {color}; color: white;
                    border: none; padding: 10px 32px;
                    border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                    min-width: 110px;
                }}
                QPushButton:hover {{ background-color: {QColor(color).lighter(110).name()}; }}
                QPushButton:pressed {{ background-color: {QColor(color).darker(110).name()}; }}
            """
        btn.setStyleSheet(style)
        btn.clicked.connect(slot)
        self.footer_layout.addWidget(btn)
        return btn

class ModernMessageDialog(BaseModernDialog):
    def __init__(self, title, message, mode="info", parent=None):
        super().__init__(parent)
        subtitle_map = {"info": "Information", "success": "Success!", "error": "Action Failed", "question": "Confirmation Required"}
        self.setup_base_ui(title, subtitle_map.get(mode, ""))
        
        content_box = QHBoxLayout()
        content_box.setSpacing(20)
        
        icon_lbl = QLabel()
        icon_char = "ℹ️"; color = COLOR_ACCENT_BLUE
        if mode == "error": icon_char, color = "⚠️", COLOR_ACCENT_RED
        elif mode == "success": icon_char, color = "✅", COLOR_ACCENT_GREEN
        elif mode == "question": icon_char, color = "🗑️", COLOR_ACCENT_RED
        
        icon_lbl.setText(icon_char)
        icon_lbl.setStyleSheet(f"font-size: 32pt; background: transparent; border: none;")
        content_box.addWidget(icon_lbl, alignment=Qt.AlignTop)
        
        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 11pt; line-height: 1.4; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        content_box.addWidget(msg_lbl, 1)
        
        self.body_layout.addLayout(content_box)
        
        if mode == "question":
            self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
            btn_del = self.add_button("Confirm", COLOR_ACCENT_RED, self.accept, is_primary=True)
            btn_del.setFocus()
        elif mode == "error":
             self.add_button("Close", COLOR_ACCENT_RED, self.reject, is_primary=True)
        else:
            self.add_button("OK", color, self.accept, is_primary=True)

class ExportDialog(BaseModernDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_format = None
        self.setup_base_ui("Export Data", "Choose an export format.")
        self.setFixedWidth(380)
        
        self.body_layout.setSpacing(15)
        
        btn_excel = QPushButton("📊 Excel Workbook (.xlsx)")
        btn_excel.setMinimumHeight(48)
        btn_excel.setCursor(Qt.PointingHandCursor)
        btn_excel.setStyleSheet(f"""
            QPushButton {{
                background-color: #2E7D32; color: white; 
                border-radius: 6px; font-weight: bold; font-size: 12pt;
                border: none; text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: #1B5E20; }}
        """)
        btn_excel.clicked.connect(lambda: self.select_format("excel"))
        self.body_layout.addWidget(btn_excel)
        
        if PDF_AVAILABLE:
            btn_pdf = QPushButton("📄 PDF Document (.pdf)")
            btn_pdf.setMinimumHeight(48)
            btn_pdf.setCursor(Qt.PointingHandCursor)
            btn_pdf.setStyleSheet(f"""
                QPushButton {{
                    background-color: #D32F2F; color: white; 
                    border-radius: 6px; font-weight: bold; font-size: 12pt;
                    border: none; text-align: left; padding-left: 20px;
                }}
                QPushButton:hover {{ background-color: #B71C1C; }}
            """)
            btn_pdf.clicked.connect(lambda: self.select_format("pdf"))
            self.body_layout.addWidget(btn_pdf)
        else:
            pdf_label = QLabel("📄 PDF export requires reportlab library")
            pdf_label.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 10pt; font-style: italic;")
            pdf_label.setAlignment(Qt.AlignCenter)
            self.body_layout.addWidget(pdf_label)
            
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)

    def select_format(self, format_type):
        self.selected_format = format_type
        self.accept()

# --- Base Result View ---
class BaseResultView(QWidget):
    """Base class for result views with separated Title, Top Bar, and Table."""
    def __init__(self, title, parent_page):
        super().__init__()
        self.parent_page = parent_page
        self.data_path = parent_page.data_path
        self.init_base_ui(title)

    def init_base_ui(self, title):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Apply Global Styles
        self.setStyleSheet(STYLES)

        # 1. Main Title
        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"font-size: 18pt; font-weight: 800; color: {COLOR_PRIMARY}; margin-bottom: 5px; border: none;")
        layout.addWidget(self.lbl_title)

        # 2. Top Bar
        top_bar = QFrame()
        top_bar.setObjectName("ControlBar")
        top_bar.setStyleSheet("""
            QFrame#ControlBar {
                background-color: white;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
            }
        """)
        top_shadow = QGraphicsDropShadowEffect()
        top_shadow.setBlurRadius(15); top_shadow.setColor(QColor(0,0,0,10)); top_shadow.setOffset(0,2)
        top_bar.setGraphicsEffect(top_shadow)
        
        self.top_layout = QHBoxLayout(top_bar)
        self.top_layout.setContentsMargins(15, 12, 15, 12)
        self.top_layout.setSpacing(12)
        
        # Middle Section (Filters)
        self.filter_layout = QHBoxLayout()
        self.filter_layout.setSpacing(12)
        self.top_layout.addLayout(self.filter_layout)
        
        self.top_layout.addStretch() # Spacer
        
        # Right Section
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search...")
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(self.filter_table)
        self.top_layout.addWidget(self.search_input)

        btn_export = QPushButton("Export Data")
        btn_export.setCursor(Qt.PointingHandCursor)
        btn_export.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_SUCCESS}; color: white; border-radius: 6px; 
                font-weight: 600; padding: 8px 16px;
            }}
            QPushButton:hover {{ background-color: #15803d; }}
        """)
        btn_export.clicked.connect(self.open_export_dialog)
        self.top_layout.addWidget(btn_export)

        btn_back = QPushButton("Back")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_DANGER}; color: white; border-radius: 6px; 
                font-weight: 600; padding: 8px 16px;
            }}
            QPushButton:hover {{ background-color: #b91c1c; }}
        """)
        btn_back.clicked.connect(self.go_back)
        self.top_layout.addWidget(btn_back)

        layout.addWidget(top_bar)

        # 3. Table Setup
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(True)
        self.table.setGridStyle(Qt.SolidLine)
        
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        
        # Header Configuration for Word Wrap
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignCenter | Qt.TextWordWrap) 
        header.setFixedHeight(50) 
        
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        layout.addWidget(self.table)

    # --- Methods to override in subclasses ---
    def get_export_filename(self):
        return "Export_Data"

    def get_pdf_metadata(self):
        return "REPORT", "Generated Report"

    def show_message(self, title, msg, mode="info"):
        ModernMessageDialog(title, msg, mode, self).exec()

    def go_back(self):
        self.parent_page.stack.setCurrentIndex(0)

    def filter_table(self, text):
        text = text.lower()
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row, not match)

    def open_export_dialog(self):
        if self.table.rowCount() == 0:
            self.show_message("Info", "No data to export.", "error")
            return
        
        dlg = ExportDialog(self)
        if dlg.exec() == QDialog.Accepted:
            if dlg.selected_format == "excel":
                self.export_to_excel()
            elif dlg.selected_format == "pdf":
                self.export_to_pdf()

    def export_to_excel(self):
        default_name = self.get_export_filename()
        path, _ = QFileDialog.getSaveFileName(self, "Save Excel", default_name, "Excel Files (*.xlsx)")
        if not path: return
        try:
            headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
            data = []
            for row in range(self.table.rowCount()):
                if not self.table.isRowHidden(row):
                    row_data = []
                    for col in range(self.table.columnCount()):
                        item = self.table.item(row, col)
                        row_data.append(item.text() if item else "")
                    data.append(row_data)
            
            df = pd.DataFrame(data, columns=headers)
            df.to_excel(path, index=False)
            self.show_message("Success", "Data exported successfully.", "success")
        except Exception as e:
            self.show_message("Error", f"Export failed: {e}", "error")

    def export_to_pdf(self):
        if not PDF_AVAILABLE:
            self.show_message("Error", "PDF library not found.", "error")
            return
            
        default_name = self.get_export_filename()
        pdf_title, pdf_subtitle = self.get_pdf_metadata()
        
        # Append Student Count to description
        total_students = self.table.rowCount()
        pdf_subtitle += f" | Total Students: {total_students}"
        
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", default_name, "PDF Files (*.pdf)")
        if not path: return
        
        try:
            page_width, page_height = A4
            margin = 0.5 * inch
            
            doc = SimpleDocTemplate(
                path, 
                pagesize=A4, 
                rightMargin=margin, 
                leftMargin=margin, 
                topMargin=0.8 * inch, 
                bottomMargin=0.6 * inch, 
                title=default_name
            )
            
            elements = []
            
            def wrap_text(text, max_width_points):
                if not text: return ""
                avg_char_width = 4.2
                max_chars_per_line = int(max_width_points / avg_char_width) - 4
                if max_chars_per_line < 1: max_chars_per_line = 1
                words = text.split()
                lines = []
                current_line = []
                current_length = 0
                for word in words:
                    word_length = len(word)
                    if current_length + word_length + (1 if current_line else 0) > max_chars_per_line:
                        if current_line:
                            lines.append(' '.join(current_line))
                            current_line = [word]
                            current_length = word_length
                        else:
                            if word_length > max_chars_per_line:
                                for i in range(0, word_length, max_chars_per_line):
                                    lines.append(word[i:i + max_chars_per_line])
                                current_line = []
                                current_length = 0
                            else:
                                lines.append(word)
                                current_line = []
                                current_length = 0
                    else:
                        current_line.append(word)
                        current_length += word_length + (1 if current_line else 0)
                if current_line: lines.append(' '.join(current_line))
                return '\n'.join(lines)

            raw_headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
            avail_width = A4[0] - (2 * margin)
            col_width = avail_width / len(raw_headers)
            col_widths = [col_width] * len(raw_headers)
            
            processed_headers = [wrap_text(h, col_width) for h in raw_headers]
            data = [processed_headers]
            
            for row in range(self.table.rowCount()):
                if not self.table.isRowHidden(row):
                    row_data = []
                    for col in range(self.table.columnCount()):
                        item = self.table.item(row, col)
                        text = item.text() if item else ""
                        row_data.append(wrap_text(text, col_width))
                    data.append(row_data)
            
            row_heights = []
            for row_items in data:
                max_lines = 1
                for cell in row_items:
                    if cell:
                        max_lines = max(max_lines, str(cell).count('\n') + 1)
                
                if row_items == processed_headers:
                    h = 24 + (max_lines - 1) * 10
                else:
                    h = 18 + (max_lines - 1) * 10
                
                if max_lines > 1: h += 6
                row_heights.append(h)

            if len(data) > 1:
                t = Table(data, colWidths=col_widths, rowHeights=row_heights, repeatRows=1)
                
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(PDF_HEADER_BG)),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor(PDF_HEADER_TEXT)),
                    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                    ('TOPPADDING', (0, 0), (-1, 0), 8),
                    
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor(PDF_TEXT_COLOR)),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor(PDF_GRID_COLOR)),
                    ('LINEBELOW', (0, 0), (-1, 0), 1.5, colors.HexColor(PDF_HEADER_BG)),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor(PDF_ROW_EVEN), colors.HexColor(PDF_ROW_ODD)]),
                ]))
                elements.append(t)
            
            styles = getSampleStyleSheet()
            
            title_style = ParagraphStyle(
                'ReportTitle', 
                parent=styles['Heading1'], 
                fontSize=16, 
                textColor=colors.HexColor(PDF_TITLE_COLOR), 
                spaceAfter=6, 
                alignment=0, 
                fontName='Helvetica-Bold'
            )
            
            subtitle_style = ParagraphStyle(
                'ReportSubtitle', 
                parent=styles['Normal'], 
                fontSize=9, 
                textColor=colors.HexColor(PDF_TEXT_COLOR), 
                spaceAfter=16, 
                alignment=0
            )
            
            elements.insert(0, Spacer(1, 0.2*inch))
            elements.insert(0, Paragraph(pdf_subtitle, subtitle_style))
            elements.insert(0, Paragraph(pdf_title.upper(), title_style))
            
            def add_footer(canvas, doc):
                canvas.saveState()
                canvas.setFont('Helvetica', 8)
                canvas.setFillColor(colors.HexColor(PDF_FOOTER_COLOR))
                
                from datetime import datetime
                gen_date = datetime.now().strftime('%Y-%m-%d %H:%M')
                
                page_num = canvas.getPageNumber()
                
                canvas.drawString(margin, 0.4*inch, f"{gen_date}")
                canvas.drawCentredString(page_width / 2, 0.4*inch, "Generated by GIMI Pro System")
                canvas.drawRightString(page_width - margin, 0.4*inch, f"Page {page_num}")
                
                canvas.setStrokeColor(colors.HexColor(PDF_GRID_COLOR))
                canvas.setLineWidth(0.5)
                canvas.line(margin, 0.5*inch, page_width - margin, 0.5*inch)
                
                canvas.restoreState()
            
            doc.build(elements, onFirstPage=add_footer, onLaterPages=add_footer)
            self.show_message("Success", "Professional PDF exported successfully.", "success")
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.show_message("Error", f"PDF Export failed: {e}", "error")

# --- 1. Monthly Result View ---
class MonthlyResultView(BaseResultView):
    def __init__(self, parent_page):
        super().__init__("Monthly Result Sheet", parent_page)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Total Result", "Mcq Result", "Essay Result"])
        self.type_combo.setFixedWidth(160)
        self.type_combo.currentIndexChanged.connect(self.refresh_data)
        
        lbl = QLabel("Result Type:")
        lbl.setStyleSheet(f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}';")
        self.filter_layout.addWidget(lbl)
        self.filter_layout.addWidget(self.type_combo)
        
        self.folder_name = None
        self.db_year = None
        self.db_month = None
        self.full_month_str = ""

    def load_data(self, folder_name, full_month_str):
        self.folder_name = folder_name
        self.full_month_str = full_month_str
        year, month = self.parse_year_month(full_month_str)
        self.db_year = year
        self.db_month = month
        self.refresh_data()

    def get_export_filename(self):
        res_type = self.type_combo.currentText()
        return f"{self.folder_name} AL - {res_type}_{self.full_month_str}"

    def get_pdf_metadata(self):
        return "MONTHLY RESULT SHEET", f"Class Year: {self.folder_name} AL | Month: {self.full_month_str} | Result Type: {self.type_combo.currentText()}"

    def parse_year_month(self, month_str):
        try:
            parts = month_str.split()
            if len(parts) == 2:
                year = int(parts[0])
                month = list(calendar.month_name).index(parts[1])
                return year, month
        except: pass
        return None, None

    def refresh_data(self):
        if not self.folder_name or not self.db_year or not self.db_month: return
        
        res_type = self.type_combo.currentText()
        table_name = "total_month_result"
        if res_type == "Mcq Result": table_name = "mcq_month_result"
        elif res_type == "Essay Result": table_name = "essay_month_result"
        
        cols = ["Student ID", "Correct Questions", "Wrong Questions", "Not Answered Questions", "Total Questions", "Average", "Rank"]
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 80)
        
        db_path = os.path.join(self.data_path, self.folder_name, "data.db")
        if not os.path.exists(db_path): return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            query = f"""
                SELECT student_id, correct, wrong, not_answered, common_total, common_average, rank 
                FROM {table_name} 
                WHERE year = ? AND month = ?
                ORDER BY rank ASC
            """
            cursor.execute(query, (self.db_year, self.db_month))
            rows = cursor.fetchall()
            conn.close()
            
            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for j, val in enumerate(row):
                    item = QTableWidgetItem(str(val))
                    item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    self.table.setItem(i, j, item)
                    
        except Exception as e:
            print(f"Error loading monthly data: {e}")

# --- 2. Daily Result View ---
class DailyResultView(BaseResultView):
    def __init__(self, parent_page):
        super().__init__("Daily Result View", parent_page)
        
        lbl_paper = QLabel("Paper Name:")
        lbl_paper.setStyleSheet(f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}';")
        self.filter_layout.addWidget(lbl_paper)

        self.paper_combo = QComboBox()
        self.paper_combo.setFixedWidth(240)
        self.paper_combo.currentIndexChanged.connect(self.load_paper_data)
        self.filter_layout.addWidget(self.paper_combo)
        
        self.lbl_paper_type = QLabel("Type: -")
        self.lbl_paper_type.setStyleSheet(f"font-weight: 600; color: {COLOR_PRIMARY}; margin-left: 10px; font-family: '{FONT_FAMILY}';")
        self.filter_layout.addWidget(self.lbl_paper_type)

        self.folder_name = None
        self.paper_map = {} 

    def load_papers(self, folder_name, full_month_str):
        self.folder_name = folder_name
        self.paper_combo.blockSignals(True)
        self.paper_combo.clear()
        self.paper_map.clear()
        self.lbl_paper_type.setText("Type: -")
        
        year, month = self.parse_year_month(full_month_str)
        if not year or not month: 
            self.paper_combo.blockSignals(False)
            return

        db_path = os.path.join(self.data_path, folder_name, "data.db")
        if not os.path.exists(db_path): 
            self.paper_combo.blockSignals(False)
            return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            query = """
                SELECT paper_id, paper_name, type_id, total_questions 
                FROM paper_meta 
                WHERE CAST(strftime('%Y', upload_date) AS INTEGER) = ? 
                  AND CAST(strftime('%m', upload_date) AS INTEGER) = ?
                ORDER BY upload_date ASC
            """
            cursor.execute(query, (year, month))
            papers = cursor.fetchall()
            conn.close()
            
            for pid, name, tid, total in papers:
                self.paper_combo.addItem(name, pid)
                self.paper_map[pid] = (tid, total)
            
            self.paper_combo.blockSignals(False)
            if self.paper_combo.count() > 0:
                self.paper_combo.setCurrentIndex(0)
                self.load_paper_data()
                
        except Exception as e:
            print(f"Error loading papers: {e}")
            self.paper_combo.blockSignals(False)

    def parse_year_month(self, month_str):
        try:
            parts = month_str.split()
            if len(parts) == 2:
                year = int(parts[0])
                month = list(calendar.month_name).index(parts[1])
                return year, month
        except: pass
        return None, None
        
    def get_type_name(self, type_id):
        if type_id == 1: return "MCQ"
        elif type_id == 2: return "Essay"
        elif type_id == 3: return "Speed Test"
        return "Unknown"

    def get_export_filename(self):
        paper_name = self.paper_combo.currentText()
        return f"{self.folder_name} AL - {paper_name}"

    def get_pdf_metadata(self):
        return "DAILY RESULT SHEET", f"Class Year: {self.folder_name} AL | Paper: {self.paper_combo.currentText()} | Type: {self.lbl_paper_type.text().replace('Type: ', '')}"

    def load_paper_data(self):
        if self.paper_combo.currentIndex() == -1: 
            self.table.setRowCount(0)
            self.lbl_paper_type.setText("Type: -")
            return
            
        paper_id = self.paper_combo.currentData()
        type_id, total_q = self.paper_map.get(paper_id, (1, 0))
        
        self.lbl_paper_type.setText(f"Type: {self.get_type_name(type_id)}")
        
        if type_id == 1: # MCQ
            cols = ["Student ID", "Correct Questions", "Wrong Questions", "Total Questions", "Time", "Rank"]
            db_cols = "student_id, correct, wrong, total, time_or_duration"
        elif type_id == 2: # Essay
            cols = ["Student ID", "Correct Questions", "Wrong Questions", "Total Questions", "Duration", "Rank"]
            db_cols = "student_id, correct, wrong, total, time_or_duration"
        else: # Speed Test
            cols = ["Student ID", "Correct Questions", "Wrong Questions", "Total Questions", "Marks", "Rank"]
            db_cols = "student_id, correct, wrong, total, marks"
            
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        db_path = os.path.join(self.data_path, self.folder_name, "data.db")
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT {db_cols} FROM paper_results WHERE paper_id = ? ORDER BY correct DESC", (paper_id,))
            rows = cursor.fetchall()
            conn.close()
            
            self.table.setRowCount(len(rows))
            
            current_rank = 1
            prev_correct = -1
            
            for i, row in enumerate(rows):
                correct_count = row[1] 
                
                if i == 0:
                    current_rank = 1
                else:
                    if correct_count != prev_correct:
                        current_rank = i + 1
                
                prev_correct = correct_count
                
                display_row = [str(row[0]), str(row[1]), str(row[2]), str(row[3]), str(row[4]), str(current_rank)]
                
                for j, val in enumerate(display_row):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    self.table.setItem(i, j, item)
                    
        except Exception as e:
            print(f"Error loading daily results: {e}")

# --- 3. No Answer View ---
class NoAnswerView(BaseResultView):
    def __init__(self, parent_page):
        super().__init__("No Answer Students (Absent > 5 Papers)", parent_page)
        self.lbl_count = QLabel("Total: 0")
        self.lbl_count.setStyleSheet(f"font-weight: bold; color: {COLOR_DANGER}; margin-right: 10px; font-family: '{FONT_FAMILY}';")
        self.filter_layout.addWidget(self.lbl_count)
        self.folder_name = None

    def load_data(self, folder_name):
        self.folder_name = folder_name
        
        cols = ["Student ID", "Student Name", "School", "Absent Count"]
        self.table.setColumnCount(len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        db_path = os.path.join(self.data_path, folder_name, "data.db")
        if not os.path.exists(db_path): return
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            query = """
                SELECT a.student_id, s.name, s.school, a.drop_count 
                FROM attendance a
                LEFT JOIN student_details s ON a.student_id = s.student_id
                WHERE a.drop_count > 5
                ORDER BY a.drop_count DESC
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()
            
            self.table.setRowCount(len(rows))
            self.lbl_count.setText(f"Total: {len(rows)}")
            
            for i, row in enumerate(rows):
                sid = str(row[0])
                name = str(row[1]) if row[1] else "Unknown"
                school = str(row[2]) if row[2] else "Unknown"
                count = str(row[3])
                
                display_data = [sid, name, school, count]
                
                for j, val in enumerate(display_data):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    self.table.setItem(i, j, item)
                    
        except Exception as e:
            print(f"Error loading no answer students: {e}")

    def get_export_filename(self):
        return f"{self.folder_name} AL - No Answer Student List"

    def get_pdf_metadata(self):
        return "NO ANSWER STUDENT LIST", f"Class Year: {self.folder_name} AL | Students Absent for more than 5 papers"

# --- Main Reports Page ---
class ReportsPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.combos = []
        self.year_combos = [] 
        self.inputs = []
        
        self.stack = QStackedWidget(self)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.stack)

        self.menu_widget = QWidget()
        self.init_menu_ui()
        self.stack.addWidget(self.menu_widget)

        self.monthly_view = MonthlyResultView(self)
        self.stack.addWidget(self.monthly_view)

        self.daily_view = DailyResultView(self)
        self.stack.addWidget(self.daily_view)

        self.no_answer_view = NoAnswerView(self)
        self.stack.addWidget(self.no_answer_view)
        
        # Apply global styles
        self.setStyleSheet(STYLES)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_all_year_combos()

    def refresh_all_year_combos(self):
        for combo in self.year_combos:
            current = combo.currentText()
            self.populate_years(combo)
            if current: combo.setCurrentText(current)

    def init_menu_ui(self):
        layout = QVBoxLayout(self.menu_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(40, 30, 40, 0)
        top_bar.addStretch()
        reset_btn = QPushButton("Reset All Parameters")
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.setFixedWidth(180)
        reset_btn.setStyleSheet(f"""
            QPushButton {{ 
                background-color: {COLOR_WHITE}; 
                color: {COLOR_DANGER}; 
                border: 2px solid {COLOR_DANGER}; 
                padding: 8px; 
                border-radius: 6px; 
                font-weight: bold; 
            }} 
            QPushButton:hover {{ 
                background-color: {COLOR_DANGER}; 
                color: white; 
            }}
        """)
        reset_btn.clicked.connect(self.reset_all_fields)
        top_bar.addWidget(reset_btn)
        layout.addLayout(top_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")
        
        content = QWidget()
        content.setStyleSheet(f"background-color: {COLOR_BG};")
        self.grid_layout = QGridLayout(content)
        self.grid_layout.setContentsMargins(40, 20, 40, 40)
        self.grid_layout.setSpacing(30)
        self.grid_layout.setColumnStretch(0, 1)
        self.grid_layout.setColumnStretch(1, 1)

        self.create_report_card("Student Monthly Report", "📄", 0, 0, self.build_monthly_report_content)
        self.create_report_card("Monthly Result Sheet", "📊", 0, 1, self.build_monthly_result_content)
        self.create_report_card("Daily Result View", "📅", 1, 0, self.build_daily_result_content)
        self.create_report_card("No Answer Students", "⚠️", 1, 1, self.build_no_answer_content)

        scroll.setWidget(content)
        layout.addWidget(scroll)

    def create_report_card(self, title, icon, row, col, content_builder):
        card = QFrame()
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        card.setStyleSheet("QFrame { background-color: white; border-radius: 12px; border: 1px solid #e1e4e8; }")
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20); shadow.setColor(QColor(0,0,0,15)); shadow.setOffset(0,4)
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title_lbl = QLabel(f"{icon}  {title}")
        title_lbl.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {COLOR_PRIMARY}; border: none;")
        layout.addWidget(title_lbl)
        
        line = QFrame()
        line.setStyleSheet("background-color: #f0f0f0; max-height: 1px; border: none;")
        layout.addWidget(line)

        content_layout = QVBoxLayout()
        content_layout.setSpacing(15)
        content_builder(content_layout)
        layout.addLayout(content_layout)
        self.grid_layout.addWidget(card, row, col)

    def show_message(self, title, msg, mode="info"):
        ModernMessageDialog(title, msg, mode, self).exec()

    # --- Builders ---
    def build_monthly_report_content(self, layout):
        yc = self.create_combo(); self.year_combos.append(yc)
        mc = self.create_combo(); self.setup_dropdown_logic(yc, mc)
        
        layout.addLayout(self.create_input_row("Class Year :", yc))
        layout.addLayout(self.create_input_row("Select Month :", mc))
        
        # Output Folder Selection
        path_input = QLineEdit(); path_input.setPlaceholderText("Select output location..."); path_input.setReadOnly(True)
        self.inputs.append(path_input)
        
        browse_btn = QPushButton("Browse")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.setStyleSheet("QPushButton { background-color: #6c757d; color: white; border-radius: 4px; padding: 7px; border: none; }")
        browse_btn.clicked.connect(lambda: self.browse_directory(path_input))
        
        row = QHBoxLayout(); row.addWidget(path_input); row.addWidget(browse_btn)
        layout.addLayout(row)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar { border: none; background: #e9ecef; height: 10px; border-radius: 5px; text-align: center; } 
            QProgressBar::chunk { background: #003366; border-radius: 5px; }
        """)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Generate Button
        btn = self.create_action_button("Generate PDF Reports", lambda: self.run_bulk_generation(yc, mc, path_input))
        layout.addWidget(btn)

    def build_monthly_result_content(self, layout):
        yc = self.create_combo(); self.year_combos.append(yc)
        mc = self.create_combo(); self.setup_dropdown_logic(yc, mc)
        
        layout.addLayout(self.create_input_row("Class Year :", yc))
        layout.addLayout(self.create_input_row("Select Month :", mc))
        layout.addStretch()
        
        btn = self.create_action_button("View Results", lambda: self.open_monthly_view(yc, mc))
        layout.addWidget(btn)

    def build_daily_result_content(self, layout):
        yc = self.create_combo(); self.year_combos.append(yc)
        mc = self.create_combo(); self.setup_dropdown_logic(yc, mc)
        
        layout.addLayout(self.create_input_row("Class Year :", yc))
        layout.addLayout(self.create_input_row("Select Month :", mc))
        layout.addStretch()
        
        btn = self.create_action_button("View Daily Log", lambda: self.open_daily_view(yc, mc))
        layout.addWidget(btn)

    def build_no_answer_content(self, layout):
        yc = self.create_combo(); self.year_combos.append(yc)
        self.populate_years(yc)
        
        layout.addLayout(self.create_input_row("Class Year :", yc))
        layout.addStretch()
        
        btn = self.create_action_button("Find Students", lambda: self.open_no_answer_view(yc))
        layout.addWidget(btn)

    # --- Action Handlers ---
    def run_bulk_generation(self, year_combo, month_combo, path_input):
        folder_name = year_combo.currentText() # Class Year (e.g., "2025")
        month_str = month_combo.currentText()
        output_root = path_input.text()

        # Validation
        if not folder_name or folder_name == "Select Year":
            self.show_message("Error", "Please select a Class Year.", "error")
            return
        if not month_str or month_str == "Select Month":
            self.show_message("Error", "Please select a Month.", "error")
            return
        if not output_root:
            self.show_message("Error", "Please select an output folder.", "error")
            return

        # Parse Date
        try:
            parts = month_str.split()
            year = int(parts[0])
            month = list(calendar.month_name).index(parts[1])
        except:
            self.show_message("Error", "Invalid Date Selection.", "error")
            return

        db_path = os.path.join(self.data_path, folder_name, "data.db")
        
        # Import the generator
        try:
            from pdf import generate_bulk_reports
        except ImportError:
            self.show_message("Error", "pdf.py module not found.", "error")
            return

        # Run Generation
        self.progress_bar.setValue(0)
        
        # Set Cursor
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        # Pass folder_name as class_year_folder
        success, msg = generate_bulk_reports(
            db_path=db_path,
            year=year,
            month=month,
            output_root=output_root,
            class_year_folder=folder_name, 
            progress_callback=self.progress_bar.setValue
        )
        
        QApplication.restoreOverrideCursor()
        
        if success:
            self.show_message("Success", msg, "success")
        else:
            self.show_message("Error", msg, "error")

    def open_monthly_view(self, year_combo, month_combo):
        folder_name = year_combo.currentText()
        month_str = month_combo.currentText()
        if not folder_name or folder_name == "Select Year" or not month_str or month_str == "Select Month":
            self.show_message("Selection Required", "Please select a Year and Month.", "error")
            return
        
        self.monthly_view.load_data(folder_name, month_str)
        self.stack.setCurrentWidget(self.monthly_view)

    def open_daily_view(self, year_combo, month_combo):
        folder_name = year_combo.currentText()
        month_str = month_combo.currentText()
        if not folder_name or folder_name == "Select Year" or not month_str or month_str == "Select Month":
            self.show_message("Selection Required", "Please select a Year and Month.", "error")
            return
            
        self.daily_view.load_papers(folder_name, month_str)
        self.stack.setCurrentWidget(self.daily_view)

    def open_no_answer_view(self, year_combo):
        folder_name = year_combo.currentText()
        if not folder_name or folder_name == "Select Year":
            self.show_message("Selection Required", "Please select a Class Year.", "error")
            return
            
        self.no_answer_view.load_data(folder_name)
        self.stack.setCurrentWidget(self.no_answer_view)

    # --- Helpers ---
    def populate_years(self, combo):
        combo.clear(); combo.addItem("Select Year")
        if os.path.exists(self.data_path):
            folders = sorted([d for d in os.listdir(self.data_path) if os.path.isdir(os.path.join(self.data_path, d)) and d.isdigit() and len(d)==4])
            combo.addItems(folders)

    def setup_dropdown_logic(self, year_combo, month_combo):
        self.populate_years(year_combo)
        month_combo.setEnabled(False)
        year_combo.currentTextChanged.connect(lambda t: self.update_months(t, month_combo))

    def update_months(self, year, combo):
        combo.clear(); combo.addItem("Select Month")
        if not year or year == "Select Year": combo.setEnabled(False); return
        
        db = os.path.join(self.data_path, year, "data.db")
        if os.path.exists(db):
            try:
                con = sqlite3.connect(db); cur = con.cursor()
                cur.execute("SELECT DISTINCT year, month FROM question_meta ORDER BY year DESC, month DESC")
                rows = cur.fetchall(); con.close()
                if rows:
                    combo.setEnabled(True)
                    for y, m in rows: combo.addItem(f"{y} {calendar.month_name[int(m)]}")
                else: combo.addItem("No Data"); combo.setEnabled(False)
            except: combo.setEnabled(False)
        else: combo.setEnabled(False)

    def create_input_row(self, text, widget):
        l = QHBoxLayout(); lbl = QLabel(text); lbl.setFixedWidth(110); lbl.setStyleSheet("font-weight: 500; color: #555; border: none;")
        l.addWidget(lbl); l.addWidget(widget); return l

    def create_combo(self):
        c = QComboBox(); c.setStyleSheet(self.get_input_style()); self.combos.append(c); return c

    def create_action_button(self, text, slot):
        b = QPushButton(text); b.setCursor(Qt.PointingHandCursor); b.setFixedHeight(40)
        b.setStyleSheet(f"QPushButton {{ background-color: {COLOR_PRIMARY}; color: white; font-weight: 600; border-radius: 6px; border: none; }} QPushButton:hover {{ background-color: #004080; }}")
        b.clicked.connect(slot); return b

    def get_input_style(self): return "QComboBox, QLineEdit { border: 1px solid #ced4da; border-radius: 6px; padding: 7px; background: white; }"
    
    def browse_directory(self, le):
        d = QFileDialog.getExistingDirectory(self, "Select Location"); 
        if d: le.setText(d)

    def reset_all_fields(self):
        for c in self.combos: 
            if c.count() > 0: c.setCurrentIndex(0)
        for i in self.inputs: i.clear()
        if hasattr(self, 'progress_bar'): self.progress_bar.setValue(0)
