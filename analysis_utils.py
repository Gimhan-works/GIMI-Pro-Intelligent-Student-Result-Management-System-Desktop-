import sys
import random
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, 
    QGraphicsDropShadowEffect, QTableWidget, QTableWidgetItem, 
    QHeaderView, QAbstractItemView, QLineEdit, QComboBox, QScrollArea, QWidget,
    QProgressBar, QScrollBar, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer, QPointF, QSize, QRectF
from PySide6.QtGui import QColor, QFont, QBrush, QPainter, QPen, QLinearGradient, QGradient
from PySide6.QtCharts import (
    QChart, QChartView, QSplineSeries, QValueAxis, QCategoryAxis, QBarSeries, 
    QBarSet, QBarCategoryAxis, QAbstractBarSeries, QAreaSeries
)

# --- CONSTANTS & STYLES ---
FONT_FAMILY = "Segoe UI"
COLOR_PRIMARY = "#003366"
COLOR_BG = "#f1f5f9"            
COLOR_TEXT_MAIN = "#0f172a"     
COLOR_ACCENT_BLUE = "#2563eb"
COLOR_DANGER = "#dc2626"
COLOR_SUCCESS = "#10b981"
COLOR_WARNING = "#f59e0b"
COLOR_WHITE = "#ffffff"
COLOR_HEADER_START = "#1e1b4b"     
COLOR_HEADER_MID = "#312e81"       
COLOR_HEADER_END = "#4c1d95" 
COLOR_CARD_BG = "#ffffff"       
COLOR_TEXT_MUTED = "#64748b"    
COLOR_TABLE_HEADER_BG = "#1e293b" 
COLOR_TABLE_HEADER_TXT = "#ffffff"
COLOR_ROW_ODD = "#ffffff"
COLOR_ROW_EVEN = "#f1f5f9"        
COLOR_GRID_LINES = "#cbd5e1"      
COLOR_SELECTION = "#334155"       

STYLE_COMBO = f"""
    QComboBox {{
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 10pt;
        font-family: '{FONT_FAMILY}';
        background-color: #ffffff;
        color: {COLOR_TEXT_MAIN};
    }}
    QComboBox:focus {{ border: 1px solid {COLOR_ACCENT_BLUE}; }}
    QComboBox::drop-down {{ width: 20px; border: none; }}
"""

STYLE_BTN = f"""
    QPushButton {{
        background-color: {COLOR_PRIMARY};
        color: white;
        border: none;
        padding: 10px 24px;
        border-radius: 8px;
        font-family: '{FONT_FAMILY}';
        font-weight: 600;
        font-size: 10pt;
    }}
    QPushButton:hover {{ background-color: #004080; }}
    QPushButton:pressed {{ background-color: #002b55; }}
"""

STYLE_TABLE_DARK = f"""
    QTableWidget {{
        background-color: #0f172a; 
        alternate-background-color: #1e293b; 
        gridline-color: #334155; 
        border: 1px solid #334155;
        border-radius: 8px;
        font-family: '{FONT_FAMILY}';
        font-size: 10pt; 
        color: #f8fafc;
        outline: none; 
    }}
    QTableWidget::item:focus {{ border: none; outline: none; }}
    QHeaderView::section {{
        background-color: #0f172a; 
        color: #38bdf8; 
        padding: 8px 10px;
        border: none;
        border-bottom: 2px solid #38bdf8;
        font-weight: 800;
        font-family: '{FONT_FAMILY}';
        font-size: 10pt;
    }}
    QTableWidget::item {{ padding: 4px 8px; border-bottom: 1px solid #334155; color: #f1f5f9; }}
    QTableWidget::item:selected {{ background-color: #3b82f6; color: white; }}
    
    QScrollBar:vertical {{ border: none; background: #0f172a; width: 12px; margin: 0px; border-radius: 6px; }}
    QScrollBar::handle:vertical {{ background: #475569; min-height: 20px; border-radius: 6px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ background: none; border: none; }}
"""

def apply_shadow(widget, blur=20, y_offset=4, opacity=0.08, color=None):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    c = color if color else QColor(0, 0, 0, int(255 * opacity))
    shadow.setColor(c)
    shadow.setOffset(0, y_offset)
    widget.setGraphicsEffect(shadow)

# --- NEW MODERN MESSAGE DIALOG ---
class ModernMessageDialog(QDialog):
    def __init__(self, title, message, icon_type="error", parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(400, 220)
        
        layout = QVBoxLayout(self)
        self.frame = QFrame()
        self.frame.setStyleSheet("QFrame { background-color: white; border-radius: 16px; border: 1px solid #e2e8f0; }")
        apply_shadow(self.frame, blur=30, opacity=0.15)
        
        f_layout = QVBoxLayout(self.frame)
        f_layout.setContentsMargins(25, 25, 25, 25)
        f_layout.setSpacing(15)

        # Icon & Color selection
        if icon_type == "success":
            color = COLOR_SUCCESS
            icon_txt = "✅"
            title_color = "#065f46"
        elif icon_type == "warning":
            color = COLOR_WARNING
            icon_txt = "⚠️"
            title_color = "#92400e"
        else: # error
            color = COLOR_DANGER
            icon_txt = "❌"
            title_color = "#991b1b"

        # Header Area
        h_layout = QHBoxLayout()
        icon_lbl = QLabel(icon_txt)
        icon_lbl.setStyleSheet("font-size: 28px; background: transparent; border: none;")
        
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {title_color}; border: none; background: transparent; font-family: '{FONT_FAMILY}';")
        
        h_layout.addWidget(icon_lbl)
        h_layout.addWidget(title_lbl)
        h_layout.addStretch()
        f_layout.addLayout(h_layout)

        # Message Body
        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(f"font-size: 14px; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        f_layout.addWidget(msg_lbl)
        f_layout.addStretch()

        # Button
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        self.btn_ok = QPushButton("OK")
        self.btn_ok.setCursor(Qt.PointingHandCursor)
        self.btn_ok.setFixedSize(100, 38)
        self.btn_ok.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                font-size: 14px;
            }}
            QPushButton:hover {{ background-color: {QColor(color).darker(110).name()}; }}
        """)
        self.btn_ok.clicked.connect(self.accept)
        btn_box.addWidget(self.btn_ok)
        f_layout.addLayout(btn_box)

        layout.addWidget(self.frame)

# --- HELPER CLASSES ---

class ChartView(QChartView):
    clicked = Signal()
    def __init__(self, chart, parent=None):
        super().__init__(chart, parent)
        self.setRenderHint(QPainter.Antialiasing)
        self.setCursor(Qt.PointingHandCursor)
    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)

class CustomLabelsChartView(QChartView):
    def __init__(self, chart, labels, parent=None):
        super().__init__(chart, parent)
        self.labels = labels
        self.setRenderHint(QPainter.Antialiasing)

    def drawForeground(self, painter, rect):
        super().drawForeground(painter, rect)
        chart = self.chart()
        line_series = None
        for s in chart.series():
            if isinstance(s, QSplineSeries) and s.name() == "MainLine":
                line_series = s; break
        if not line_series: return

        font = QFont(FONT_FAMILY, 9, QFont.Bold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        
        points = line_series.points()
        for i, point in enumerate(points):
            if i < len(self.labels):
                pos = chart.mapToPosition(point)
                text = self.labels[i]
                text_w = fm.horizontalAdvance(text)
                text_h = fm.height()
                
                draw_x = pos.x() - (text_w / 2)
                draw_y = pos.y() - 20 
                
                bg_rect = QRectF(draw_x - 4, draw_y - text_h + 4, text_w + 8, text_h)
                painter.setBrush(QBrush(QColor(0, 0, 0, 150)))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(bg_rect, 4, 4)

                painter.setPen(QPen(QColor("#ffffff"))) 
                painter.drawText(draw_x, draw_y, text)

class LoadingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(300, 200)
        layout = QVBoxLayout(self)
        self.frame = QFrame()
        self.frame.setStyleSheet("QFrame { background-color: white; border-radius: 15px; }")
        apply_shadow(self.frame, blur=30, opacity=0.3)
        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(20, 30, 20, 30)
        self.lbl_icon = QLabel("⏳")
        self.lbl_icon.setAlignment(Qt.AlignCenter)
        self.lbl_icon.setStyleSheet("font-size: 48px; background: transparent;")
        self.lbl_text = QLabel("Analyzing Data...")
        self.lbl_text.setAlignment(Qt.AlignCenter)
        self.lbl_text.setStyleSheet(f"font-size: 14pt; font-weight: bold; color: {COLOR_PRIMARY}; font-family: '{FONT_FAMILY}'; margin-top: 10px;")
        self.progress = QProgressBar()
        self.progress.setRange(0, 0) 
        self.progress.setStyleSheet(f"QProgressBar {{ border: none; background-color: #f1f5f9; border-radius: 4px; height: 6px; }} QProgressBar::chunk {{ background-color: {COLOR_ACCENT_BLUE}; border-radius: 4px; }}")
        frame_layout.addWidget(self.lbl_icon); frame_layout.addWidget(self.lbl_text); frame_layout.addWidget(self.progress)
        layout.addWidget(self.frame)

class FilterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Filter Analysis")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(400, 280)
        self.selected_type = "Total" 
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        self.container = QFrame()
        self.container.setStyleSheet("QFrame { background-color: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 16px; }")
        apply_shadow(self.container, blur=30, opacity=0.2)
        container_layout = QVBoxLayout(self.container); container_layout.setContentsMargins(0, 0, 0, 0); container_layout.setSpacing(0)
        header = QFrame()
        header.setStyleSheet(f"background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLOR_HEADER_START}, stop:1 {COLOR_HEADER_MID}); border-top-left-radius: 15px; border-top-right-radius: 15px; border-bottom: none;")
        header_layout = QVBoxLayout(header); header_layout.setContentsMargins(25, 20, 25, 20)
        title_lbl = QLabel("Filter Results"); title_lbl.setStyleSheet(f"font-size: 14pt; font-weight: 700; color: white; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        header_layout.addWidget(title_lbl); container_layout.addWidget(header)
        body_frame = QFrame(); body_frame.setStyleSheet("background: transparent; border: none;")
        body_layout = QVBoxLayout(body_frame); body_layout.setContentsMargins(30, 25, 30, 25)
        lbl = QLabel("Select Paper Type:"); lbl.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 600; font-family: '{FONT_FAMILY}'; font-size: 10pt;")
        body_layout.addWidget(lbl)
        self.combo = QComboBox(); self.combo.addItems(["Total", "MCQ", "Essay"]); self.combo.setCurrentText("Total"); self.combo.setStyleSheet(STYLE_COMBO)
        body_layout.addWidget(self.combo); container_layout.addWidget(body_frame)
        footer_frame = QFrame(); footer_frame.setStyleSheet("background-color: #f8fafc; border-bottom-left-radius: 15px; border-bottom-right-radius: 15px; border-top: 1px solid #e2e8f0;")
        footer_layout = QHBoxLayout(footer_frame); footer_layout.setContentsMargins(20, 15, 20, 15); footer_layout.addStretch()
        btn_cancel = QPushButton("Cancel"); btn_cancel.setCursor(Qt.PointingHandCursor); btn_cancel.setStyleSheet(f"QPushButton {{ background-color: white; color: {COLOR_TEXT_MAIN}; border: 1px solid #cbd5e1; padding: 8px 20px; border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600; }} QPushButton:hover {{ background-color: #f8fafc; }}")
        btn_cancel.clicked.connect(self.reject)
        btn_apply = QPushButton("Apply Filter"); btn_apply.setCursor(Qt.PointingHandCursor); btn_apply.setStyleSheet(f"QPushButton {{ background-color: {COLOR_ACCENT_BLUE}; color: white; border: none; padding: 8px 24px; border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600; }} QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_BLUE).lighter(110).name()}; }}")
        btn_apply.clicked.connect(self.apply_action)
        footer_layout.addWidget(btn_cancel); footer_layout.addWidget(btn_apply); container_layout.addWidget(footer_frame)
        layout.addWidget(self.container)

    def apply_action(self):
        self.selected_type = self.combo.currentText()
        self.accept()

# --- TABLE WINDOW ---
class DetailTableWindow(QDialog):
    def __init__(self, title, columns, data, parent=None, stretch_columns=False):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.showFullScreen()
        self.columns = columns
        self.data = data
        self.stretch_columns = stretch_columns 
        self.initUI(title)

    def initUI(self, title_text):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        frame = QFrame()
        frame.setStyleSheet("background-color: #020617;") 
        f_layout = QVBoxLayout(frame)
        f_layout.setContentsMargins(40, 40, 40, 40)
        f_layout.setSpacing(20)

        header_layout = QHBoxLayout()
        t_lbl = QLabel(title_text)
        t_lbl.setStyleSheet(f"font-size: 28px; font-weight: 800; color: #f1f5f9; font-family: 'Segoe UI';")
        
        btn_close = QPushButton("✖ Close")
        btn_close.setFixedSize(120, 45)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet("QPushButton { background: #ef4444; color: white; border-radius: 8px; font-weight: bold; font-size: 14px; border: none; } QPushButton:hover { background: #dc2626; }")
        btn_close.clicked.connect(self.close)
        
        header_layout.addWidget(t_lbl)
        header_layout.addStretch()
        header_layout.addWidget(btn_close)
        f_layout.addLayout(header_layout)

        self.search_inp = QLineEdit()
        self.search_inp.setPlaceholderText("🔍 Search data...")
        self.search_inp.setFixedHeight(45)
        self.search_inp.setStyleSheet("""
            QLineEdit { 
                border: 2px solid #334155; 
                border-radius: 8px; 
                padding: 0 15px; 
                font-size: 14px; 
                background: #1e293b; 
                color: #f8fafc; 
                font-family: 'Segoe UI'; 
            } 
            QLineEdit:focus { border: 2px solid #3b82f6; outline: none; }
        """)
        self.search_inp.textChanged.connect(self.filter_table)
        f_layout.addWidget(self.search_inp)

        self.table = QTableWidget()
        self.table.setColumnCount(len(self.columns))
        self.table.setHorizontalHeaderLabels(self.columns)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True) 
        self.table.setShowGrid(True)             
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setWordWrap(True)
        self.table.setFocusPolicy(Qt.StrongFocus) 
        
        self.table.setStyleSheet(STYLE_TABLE_DARK)
        
        f_layout.addWidget(self.table)
        self.populate_table(self.data)
        
        header = self.table.horizontalHeader()
        self.table.verticalHeader().setDefaultSectionSize(38) 
        
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setFixedHeight(50) 
        
        if self.stretch_columns:
            header.setSectionResizeMode(QHeaderView.Stretch)
        else:
            for i, col_name in enumerate(self.columns):
                col_lower = col_name.lower()
                if "name" in col_lower or "school" in col_lower:
                    header.setSectionResizeMode(i, QHeaderView.Stretch)
                else:
                    header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
                    current_width = self.table.columnWidth(i)
                    if current_width < 100:
                        self.table.setColumnWidth(i, 120)

        main_layout.addWidget(frame)
        self.table.setFocus()

    def populate_table(self, rows):
        self.table.setRowCount(len(rows))
        for r, row_data in enumerate(rows):
            for c, val in enumerate(row_data):
                item = QTableWidgetItem(str(val))
                
                col_name = self.columns[c].lower()
                if "name" in col_name or "type" in col_name:
                    item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                elif "average" in col_name or "date" in col_name or "score" in col_name:
                    item.setTextAlignment(Qt.AlignCenter)
                else:
                    s_val = str(val)
                    if s_val.replace('.', '', 1).isdigit() or len(s_val) < 5:
                        item.setTextAlignment(Qt.AlignCenter)
                    else:
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                
                self.table.setItem(r, c, item)

    def filter_table(self, text):
        text = text.lower()
        for i in range(self.table.rowCount()):
            match = False
            for j in range(self.table.columnCount()):
                item = self.table.item(i, j)
                if item and text in item.text().lower():
                    match = True; break
            self.table.setRowHidden(i, not match)

# --- CHART WINDOW (MODERN COLOR GRADIENT) ---
class DetailedChartWindow(QDialog):
    def __init__(self, data_points, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.showFullScreen() 
        self.data_points = data_points 
        self.scroll_speed = 30  
        self.scroll_direction = 0 
        
        self.initUI()
        self.initScrollLogic()

    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        wrapper = QFrame()
        wrapper.setStyleSheet("background-color: #0f172a;") 
        w_layout = QVBoxLayout(wrapper)
        w_layout.setContentsMargins(20, 30, 20, 30)

        # Header
        h_layout = QHBoxLayout()
        paper_count = len(self.data_points)
        title = QLabel(f"📊 Detailed Performance Analysis (Papers: {paper_count})")
        title.setStyleSheet("color: white; font-size: 24px; font-weight: 800;")
        
        btn_close = QPushButton("✖ Close")
        btn_close.setFixedSize(120, 45)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet("QPushButton { background: #ef4444; color: white; border-radius: 8px; font-weight: bold; border: none; }")
        btn_close.clicked.connect(self.close)
        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(btn_close)
        w_layout.addLayout(h_layout)

        # Content Area
        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        arrow_style = """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.1);
                color: #3b82f6;
                border-radius: 8px;
                font-size: 28px;
                font-weight: bold;
                border: 1px solid rgba(59, 130, 246, 0.3);
            }
            QPushButton:hover {
                background-color: rgba(59, 130, 246, 0.2);
                border: 1px solid #3b82f6;
            }
            QPushButton:pressed {
                background-color: rgba(59, 130, 246, 0.4);
            }
        """

        self.btn_left = QPushButton("◀")
        self.btn_left.setFixedSize(60, 100)
        self.btn_left.setCursor(Qt.PointingHandCursor)
        self.btn_left.setStyleSheet(arrow_style)
        content_layout.addWidget(self.btn_left)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("background: transparent; border: none;")
        
        self.chart_container = QWidget()
        self.chart_container.setStyleSheet("background: transparent;")
        
        point_width = 160 
        total_width = max(len(self.data_points) * point_width, self.width())
        self.chart_container.setMinimumWidth(total_width)
        
        c_layout = QVBoxLayout(self.chart_container)
        c_layout.setContentsMargins(0, 0, 0, 0)

        chart = QChart()
        chart.setBackgroundBrush(Qt.transparent)
        chart.legend().setVisible(False)
        
        self.series = QSplineSeries()
        self.series.setName("MainLine")
        pen = QPen(QColor("#3b82f6")) # Blue line
        pen.setWidth(3)
        self.series.setPen(pen)
        
        self.lower_series = QSplineSeries()
        labels = []
        for i, (name, score) in enumerate(self.data_points):
            self.series.append(i, score)
            self.lower_series.append(i, 0) 
            labels.append(f"{name} : {score}%")

        self.area = QAreaSeries(self.series, self.lower_series)
        self.area.setBorderColor(Qt.transparent)
        
        # --- MODERN PROFESSIONAL BLUE GRADIENT ---
        gradient = QLinearGradient(0, 0, 0, 1)
        gradient.setCoordinateMode(QGradient.ObjectBoundingMode)
        gradient.setColorAt(0.0, QColor(59, 130, 246, 180))  # Modern Blue (Top)
        gradient.setColorAt(1.0, QColor(59, 130, 246, 20))   # Faded Blue (Bottom)
        self.area.setBrush(gradient)

        chart.addSeries(self.area)
        chart.addSeries(self.series)

        axisX = QValueAxis()
        axisX.setRange(0, len(self.data_points) - 1)
        axisX.setLabelsVisible(False)
        axisX.setTitleText("Papers")
        axisX.setTitleBrush(QBrush(QColor("white")))
        axisX.setGridLineVisible(False)
        chart.addAxis(axisX, Qt.AlignBottom)
        self.series.attachAxis(axisX); self.area.attachAxis(axisX)

        axisY = QValueAxis()
        axisY.setRange(0, 100)
        axisY.setTickCount(6) 
        axisY.setLabelsBrush(QBrush(QColor("white")))
        axisY.setTitleText("Percentage")
        axisY.setTitleBrush(QBrush(QColor("white")))
        axisY.setTitleFont(QFont(FONT_FAMILY, 12, QFont.Bold))
        axisY.setGridLineVisible(True)
        axisY.setGridLineColor(QColor("#334155"))
        chart.addAxis(axisY, Qt.AlignLeft)
        self.series.attachAxis(axisY); self.area.attachAxis(axisY)

        view = CustomLabelsChartView(chart, labels)
        view.setRenderHint(QPainter.Antialiasing)
        c_layout.addWidget(view)
        
        self.scroll.setWidget(self.chart_container)
        content_layout.addWidget(self.scroll)

        self.btn_right = QPushButton("▶")
        self.btn_right.setFixedSize(60, 100)
        self.btn_right.setCursor(Qt.PointingHandCursor)
        self.btn_right.setStyleSheet(arrow_style)
        content_layout.addWidget(self.btn_right)

        w_layout.addLayout(content_layout)
        layout.addWidget(wrapper)

    def initScrollLogic(self):
        self.timer = QTimer(self)
        self.timer.setInterval(50) 
        self.timer.timeout.connect(self.process_scroll)

        self.btn_left.pressed.connect(lambda: self.start_scroll(-1))
        self.btn_left.released.connect(self.stop_scroll)
        
        self.btn_right.pressed.connect(lambda: self.start_scroll(1))
        self.btn_right.released.connect(self.stop_scroll)
        
        self.btn_left.clicked.connect(lambda: self.scroll_once(-100))
        self.btn_right.clicked.connect(lambda: self.scroll_once(100))

    def start_scroll(self, direction):
        self.scroll_direction = direction
        self.timer.start()

    def stop_scroll(self):
        self.timer.stop()
        self.scroll_direction = 0

    def process_scroll(self):
        if self.scroll_direction == 0: return
        scrollbar = self.scroll.horizontalScrollBar()
        current = scrollbar.value()
        step = self.scroll_speed * self.scroll_direction
        scrollbar.setValue(current + step)

    def scroll_once(self, amount):
        if not self.timer.isActive():
            scrollbar = self.scroll.horizontalScrollBar()
            scrollbar.setValue(scrollbar.value() + amount)
