import os
import sqlite3
from datetime import datetime
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QFrame, QGridLayout, QPushButton, QSizePolicy, QApplication,
    QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QColor, QBrush, QPainter, QPixmap, QPen
from PySide6.QtCharts import (
    QChart, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis
)

# Import utils
from analysis_utils import (
    apply_shadow, COLOR_TEXT_MAIN, 
    ChartView, DetailedChartWindow, DetailTableWindow, 
    FilterDialog, ModernMessageDialog
)

class StudentAnalysisDashboard(QMainWindow):
    def __init__(self, year, month, student_id, analyze_type, data_path, parent=None):
        super().__init__()
        self.year = year
        self.month = month
        self.student_id = str(student_id)
        self.analyze_type = analyze_type  # "Individual" or "Common"
        self.data_path = data_path
        self.db_path = os.path.join(data_path, year, "data.db")
        
        # Data Containers
        self.chart_data_bar = []
        self.chart_data_line = []
        self.grade_distribution = {"A": 0, "B": 0, "C": 0, "S": 0, "F": 0}
        self.paper_details_by_grade = {
            "A": [], "B": [], "C": [], "S": [], "F": []
        }
        self.kpi_data_store = {}
        
        # UI References (For in-place updates)
        self.kpi_widgets = {} 
        self.profile_labels = {}
        
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.showFullScreen()
        
        self.current_filter = "Total" 
        
        # 1. Ensure Database Indices (Performance Optimization)
        self.ensure_database_indices()

        # 2. Initialize UI Structure (Static Widgets)
        self.initUI()
        
        # 3. Initial Data Load and Populate
        self.process_filter_update()

    def ensure_database_indices(self):
        """Creates indices only if they don't exist to boost performance."""
        conn = self.get_db_connection()
        if not conn: return

        try:
            cursor = conn.cursor()
            indices = [
                # Optimize filtering by student_id
                "CREATE INDEX IF NOT EXISTS idx_res_total_student ON total_month_result (student_id)",
                "CREATE INDEX IF NOT EXISTS idx_res_mcq_student ON mcq_month_result (student_id)",
                "CREATE INDEX IF NOT EXISTS idx_res_essay_student ON essay_month_result (student_id)",
                "CREATE INDEX IF NOT EXISTS idx_res_global_student ON total_result (student_id)",
                
                # Optimize paper metadata
                "CREATE INDEX IF NOT EXISTS idx_meta_date ON paper_meta (upload_date)",
                "CREATE INDEX IF NOT EXISTS idx_meta_type ON paper_meta (type_id)",
                
                # Optimize Joins
                "CREATE INDEX IF NOT EXISTS idx_paper_res_student ON paper_results (student_id)",
                'CREATE INDEX IF NOT EXISTS idx_chart_join ON student_chart ("paper_id/student_id")'
            ]
            
            for sql in indices:
                cursor.execute(sql)
                
            conn.commit()
        except Exception as e:
            print(f"Index Check Warning: {e}")
        finally:
            conn.close()

    def initUI(self):
        """Initialize the static UI layout"""
        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet("background-color: #F0F4F8;")
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        main_layout.addWidget(self.create_header())
        
        # Body
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(15, 15, 15, 15)
        body_layout.setSpacing(15)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0,0,0,0)
        left_layout.setSpacing(15)

        # KPI Grid
        self.kpi_grid_layout = QGridLayout()
        self.kpi_grid_layout.setSpacing(15)
        self.init_static_kpi_cards() # Create cards once
        left_layout.addLayout(self.kpi_grid_layout, 1)

        # Charts Area
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(15)
        
        self.trend_chart_container = self.create_trend_chart_view()
        self.distribution_container = self.create_distribution_view()
        
        charts_layout.addWidget(self.trend_chart_container, 2)
        charts_layout.addWidget(self.distribution_container, 1)
        left_layout.addLayout(charts_layout, 2)

        # Right Panel (Profile)
        self.profile_container = self.create_static_profile_view()
        
        body_layout.addWidget(left_panel, 3) 
        body_layout.addWidget(self.profile_container, 1)
        
        main_layout.addWidget(body)

    # -------------------------------------------------------------------------
    # STATIC UI CREATION
    # -------------------------------------------------------------------------

    def create_header(self):
        self.header_frame = QFrame()
        self.header_frame.setFixedHeight(60) 
        self.header_frame.setStyleSheet("background-color: #2d3748; border-bottom: 1px solid #4a5568;")
        apply_shadow(self.header_frame, blur=20, color=QColor(0,0,0,80))
        
        layout = QHBoxLayout(self.header_frame)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(10)
        
        self.header_title = QLabel("Loading...")
        self.header_title.setStyleSheet("font-family: 'Segoe UI'; font-size: 20px; font-weight: 800; color: white;")
        layout.addWidget(self.header_title)
        
        layout.addStretch()

        btn_style = """
            QPushButton { 
                border: none; border-radius: 8px; padding: 6px 15px; 
                color: white; font-weight: 700; font-size: 12px; font-family: 'Segoe UI';
            } 
        """

        is_all_months = (self.month == "All Months" or not self.month)
        if not is_all_months:
            self.btn_filter = QPushButton("⚡ Filter")
            self.btn_filter.setCursor(Qt.PointingHandCursor)
            self.btn_filter.setStyleSheet(btn_style + "QPushButton { background: #3b82f6; } QPushButton:hover { background: #2563eb; }")
            self.btn_filter.clicked.connect(self.open_filter_dialog)
            layout.addWidget(self.btn_filter)

        btn_close = QPushButton("✖ Exit")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet(btn_style + "QPushButton { background: #ef4444; } QPushButton:hover { background: #dc2626; }")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)
        
        return self.header_frame

    def init_static_kpi_cards(self):
        """Create KPI cards once. 'Rank' card removed as requested."""
        definitions = [
            ("Total Questions", "🔢", ["#0f2027", "#203a43", "#2c5364"]),
            ("Correct Questions", "✅", ["#c31432", "#240b36"]),
            ("Wrong Questions", "❌", ["#0f0c29", "#302b63", "#24243e"]),
            ("Not Answered", "⚠️", ["#093028", "#237a57"]),
            ("Class Average", "📊", ["#16222a", "#3a6073"]),
            ("Your Average", "📈", ["#44a08d", "#093637"]),
            ("Grade", "🏆", ["#c31432", "#240b36"]),
            ("Paper Score", "📝", ["#200122", "#6f0000"]) 
        ]

        for title, icon, colors in definitions:
            card, val_label = self.create_single_kpi_card(title, icon, colors)
            self.kpi_widgets[title] = {"card": card, "label": val_label}
            self.kpi_grid_layout.addWidget(card)
            card.hide() 

    def create_single_kpi_card(self, title, icon, accent_colors):
        card = QFrame()
        if len(accent_colors) > 2:
            stops = "".join([f"stop:{i/(len(accent_colors)-1):.2f} {c}, " for i, c in enumerate(accent_colors)]).rstrip(", ")
        else:
            stops = "".join([f"stop:{i} {c}, " for i, c in enumerate(accent_colors)]).rstrip(", ")

        card.setStyleSheet(f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, {stops}); border-radius: 16px; border: none; }}")
        apply_shadow(card, blur=15, opacity=0.2)
        card.setMinimumHeight(90) 
        card.setMaximumHeight(120)
        card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        
        layout = QHBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #cbd5e1; font-size: 13px; font-weight: 600; background: transparent; letter-spacing: 0.5px;")
        
        lbl_val = QLabel("-") 
        lbl_val.setStyleSheet("QLabel { color: white; font-size: 32px; font-weight: 800; background: transparent; font-family: 'Segoe UI'; }")
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(2, 2)
        lbl_val.setGraphicsEffect(shadow)

        text_layout.addWidget(lbl_title)
        text_layout.addWidget(lbl_val)
        
        lbl_icon = QLabel(icon)
        lbl_icon.setFixedSize(40, 40)
        lbl_icon.setAlignment(Qt.AlignCenter)
        lbl_icon.setStyleSheet("font-size: 22px; background: rgba(255,255,255,0.15); border-radius: 20px;")
        
        layout.addLayout(text_layout)
        layout.addStretch()
        layout.addWidget(lbl_icon)
        
        return card, lbl_val

    def create_trend_chart_view(self):
        container = QFrame()
        container.setStyleSheet("background: #1e293b; border-radius: 16px;")
        apply_shadow(container)
        container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(15, 15, 15, 15)
        
        self.chart_title = QLabel("Performance Overview")
        self.chart_title.setStyleSheet("color: white; font-weight: 700; font-size: 16px;")
        layout.addWidget(self.chart_title)
        
        chart = QChart()
        chart.setBackgroundBrush(QColor("#1e293b"))
        chart.legend().hide()
        chart.setAnimationOptions(QChart.SeriesAnimations) 

        self.chart_view = ChartView(chart)
        self.chart_view.setStyleSheet("background: transparent;")
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        self.chart_view.clicked.connect(self.open_detailed_chart)
        layout.addWidget(self.chart_view)
        return container

    def create_distribution_view(self):
        container = QFrame()
        container.setStyleSheet("background: white; border-radius: 16px;")
        apply_shadow(container)
        container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout = QVBoxLayout(container)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Paper Distribution")
        title.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 700; font-size: 16px;")
        layout.addWidget(title)

        self.grade_bubbles = {} 
        grade_colors = {"A": "#10B981", "B": "#3B82F6", "C": "#F59E0B", "S": "#8B5CF6", "F": "#EF4444"}
        
        class ClickableBubble(QLabel):
            clicked = Signal(str)
            def __init__(self, text, color):
                super().__init__(text)
                self.setFixedSize(50, 50)
                self.setAlignment(Qt.AlignCenter)
                self.setStyleSheet(f"QLabel {{ background-color: {color}; color: white; border-radius: 25px; font-weight: bold; font-size: 16px; border: 2px solid transparent; }} QLabel:hover {{ border: 2px solid #ffffff; background-color: {color}; }}")
                self.setCursor(Qt.PointingHandCursor)
            def mousePressEvent(self, ev): self.clicked.emit(self.text())

        for g in ["A", "B", "C", "S", "F"]:
            row = QHBoxLayout()
            circle = ClickableBubble(g, grade_colors[g])
            circle.clicked.connect(self.open_paper_grade_details)
            info = QLabel("0 Papers")
            info.setStyleSheet("color: #334155; font-weight: 600; font-size: 14px;")
            
            row.addWidget(circle)
            row.addWidget(info)
            row.addStretch()
            layout.addLayout(row)
            
            self.grade_bubbles[g] = (circle, info)

        layout.addStretch()
        return container

    def create_static_profile_view(self):
        container = QFrame()
        container.setStyleSheet("background: white; border-radius: 16px;")
        apply_shadow(container)
        container.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 30, 20, 30)
        layout.setSpacing(15)

        self.photo_label = QLabel()
        self.photo_label.setFixedSize(220, 220)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("background-color: #f1f5f9; border-radius: 20px; border: 1px solid #e2e8f0; color: #94a3b8;")
        layout.addWidget(self.photo_label, alignment=Qt.AlignCenter)
        layout.addSpacing(10)

        def add_field(label_text, is_rank=False):
            v = QVBoxLayout()
            v.setSpacing(4)
            l1 = QLabel(label_text)
            l1.setAlignment(Qt.AlignCenter)
            l1.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 600;")
            l2 = QLabel("-")
            l2.setAlignment(Qt.AlignCenter)
            l2.setWordWrap(True)
            if is_rank:
                l2.setStyleSheet("color: #d97706; font-size: 36px; font-weight: 800; margin-top: 5px;")
            else:
                l2.setStyleSheet("color: #1e293b; font-size: 16px; font-weight: 700;")
            v.addWidget(l1)
            v.addWidget(l2)
            layout.addLayout(v)
            if not is_rank: layout.addSpacing(10)
            return l1, l2, v

        _, self.lbl_id, _ = add_field("Student ID")
        _, self.lbl_name, _ = add_field("Student Name")
        _, self.lbl_school, _ = add_field("School")
        
        # Rank is shown in profile (if Common mode), but removed from KPI cards
        self.lbl_rank_title, self.lbl_rank_val, self.layout_rank = add_field("Rank", is_rank=True)
        
        layout.addStretch()
        return container

    # -------------------------------------------------------------------------
    # DYNAMIC DATA & UPDATES
    # -------------------------------------------------------------------------

    def open_filter_dialog(self):
        dlg = FilterDialog(self)
        if dlg.exec():
            selected = dlg.selected_type
            if selected != self.current_filter:
                self.current_filter = selected
                self.process_filter_update()

    def process_filter_update(self):
        """Main Orchestrator for Updating UI"""
        self.setUpdatesEnabled(False)
        try:
            self.load_real_data()
            self.populate_ui_with_data()
        finally:
            self.setUpdatesEnabled(True)

    def populate_ui_with_data(self):
        """Update values in existing widgets without destroying them."""
        self.update_header_title()
        self.update_kpi_text_and_visibility()
        self.update_chart_data()
        self.update_distribution_text()
        self.update_profile_text()

    def update_header_title(self):
        month_display = self.month if self.month else "All Months"
        self.header_title.setText(f"Student Performance - {month_display} | {self.current_filter} [{self.analyze_type}]")

    def update_kpi_text_and_visibility(self):
        """Organize grid and update text based on available data"""
        
        active_keys = [
            "Total Questions", "Correct Questions", "Wrong Questions", 
            "Your Average", "Grade", "Paper Score"
        ]
        
        if self.analyze_type == "Common":
            active_keys.insert(3, "Not Answered")
            active_keys.insert(4, "Class Average")
            # "Rank" removed from active keys for cards

        # Hide all first
        for key, widget_map in self.kpi_widgets.items():
            widget_map["card"].hide()
            self.kpi_grid_layout.removeWidget(widget_map["card"])

        # Re-add to grid
        col_limit = 4 if self.analyze_type == "Common" else 3
        row, col = 0, 0
        
        for key in active_keys:
            if key in self.kpi_widgets:
                w_map = self.kpi_widgets[key]
                card = w_map["card"]
                label = w_map["label"]
                
                raw_val = self.kpi_data_store.get(key, 0)
                txt_val = str(raw_val)
                
                if "\n" in txt_val: 
                     label.setStyleSheet("QLabel { color: white; font-size: 16px; font-weight: 600; background: transparent; font-family: 'Segoe UI'; line-height: 120%; }")
                else:
                     label.setStyleSheet("QLabel { color: white; font-size: 32px; font-weight: 800; background: transparent; font-family: 'Segoe UI'; }")
                
                label.setText(txt_val)
                self.kpi_grid_layout.addWidget(card, row, col)
                card.show()
                
                col += 1
                if col >= col_limit:
                    col = 0
                    row += 1

    def update_chart_data(self):
        if not hasattr(self, 'chart_view'): return
        chart = self.chart_view.chart()
        chart.removeAllSeries()
        for axis in chart.axes(): chart.removeAxis(axis)
        
        series = QBarSeries()
        bar_set = QBarSet("Score")
        bar_set.setColor(QColor("#3b82f6"))
        bar_set.setBorderColor(QColor("#3b82f6"))

        categories = []
        if self.chart_data_bar:
            for i, data in enumerate(self.chart_data_bar):
                bar_set.append(data[1])
                categories.append(str(i+1)) 
        else:
            bar_set.append([0])
            categories.append("-")

        series.append(bar_set)
        chart.addSeries(series)
        
        axisX = QBarCategoryAxis()
        axisX.append(categories)
        axisX.setLabelsVisible(False)
        axisX.setLabelsBrush(QBrush(QColor("#94a3b8")))
        axisX.setGridLineVisible(False)
        chart.addAxis(axisX, Qt.AlignBottom)
        series.attachAxis(axisX)

        axisY = QValueAxis()
        axisY.setRange(0, 100)
        axisY.setTickCount(6)
        axisY.setLabelsBrush(QBrush(QColor("#94a3b8")))
        axisY.setGridLineColor(QColor("#334155"))
        chart.addAxis(axisY, Qt.AlignLeft)
        series.attachAxis(axisY)
        
        count = len(self.chart_data_bar)
        # RENAMED: Last -> Latest
        self.chart_title.setText(f"Paper Performance Overview (Latest {count} Papers)")

    def update_distribution_text(self):
        for g in ["A", "B", "C", "S", "F"]:
            count = self.grade_distribution.get(g, 0)
            _, info_label = self.grade_bubbles[g]
            info_label.setText(f"{count} Papers")

    def update_profile_text(self):
        self.load_student_photo()
        self.lbl_id.setText(self.student_id)
        self.lbl_name.setText(self.student_name)
        self.lbl_school.setText(self.student_school)
        
        # Rank logic only for profile view
        if self.analyze_type == "Common":
            rank = self.kpi_data_store.get("Rank", 0)
            self.lbl_rank_val.setText(str(rank))
            self.lbl_rank_title.show()
            self.lbl_rank_val.show()
        else:
            self.lbl_rank_title.hide()
            self.lbl_rank_val.hide()

    def load_student_photo(self):
        photos_dir = os.path.join(self.data_path, self.year, "photos")
        found = False
        if os.path.exists(photos_dir):
            formats = [".png", ".jpg", ".jpeg", ".bmp", ".gif"]
            for fmt in formats:
                img_path = os.path.join(photos_dir, f"{self.student_id}{fmt}")
                if os.path.exists(img_path):
                    pixmap = QPixmap(img_path)
                    scaled = pixmap.scaled(self.photo_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    self.photo_label.setPixmap(scaled)
                    found = True
                    break
        
        if not found:
            self.photo_label.setText("No Photo")
            self.photo_label.setStyleSheet("QLabel { background-color: #f1f5f9; border-radius: 20px; color: #94a3b8; font-weight: 600; font-size: 16px; border: 1px solid #cbd5e1; }")
        else:
             self.photo_label.setStyleSheet("QLabel { background-color: transparent; border: none; }")

    # -------------------------------------------------------------------------
    # DATA LOGIC
    # -------------------------------------------------------------------------
    def get_db_connection(self):
        if not os.path.exists(self.db_path): return None
        return sqlite3.connect(self.db_path)

    def load_real_data(self):
        conn = self.get_db_connection()
        if not conn: return
        
        try:
            cursor = conn.cursor()
            is_all_months = (self.month == "All Months" or not self.month)
            
            cursor.execute("SELECT name, school FROM student_details WHERE student_id = ?", (self.student_id,))
            student_info = cursor.fetchone()
            self.student_name = student_info[0] if student_info else "Unknown"
            self.student_school = student_info[1] if student_info else "Unknown"
            
            target_year, target_month = 0, 0
            if is_all_months:
                result_table = "total_result"
                filter_where = "WHERE student_id = ?"
                filter_params = [self.student_id]
            else:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    target_year, target_month = dt.year, dt.month
                except:
                    target_year = int(self.year)
                    target_month = 1
                
                result_table = "total_month_result"
                if self.current_filter == "MCQ": result_table = "mcq_month_result"
                elif self.current_filter == "Essay": result_table = "essay_month_result"
                
                filter_where = "WHERE student_id = ? AND year = ? AND month = ?"
                filter_params = [self.student_id, target_year, target_month]

            if self.analyze_type == "Individual":
                cursor.execute(f"SELECT individual_total, correct, wrong, individual_average FROM {result_table} {filter_where}", filter_params)
                res = cursor.fetchone()
                t, c, w, avg = res if res else (0,0,0,0.0)
                
                self.kpi_data_store = {
                    "Total Questions": t, "Correct Questions": c, "Wrong Questions": w,
                    "Your Average": f"{avg}%", "Grade": self.calculate_grade(avg)
                }
            else:
                if is_all_months:
                    cursor.execute(f"SELECT AVG(common_average) FROM {result_table}")
                else:
                    cursor.execute(f"SELECT AVG(common_average) FROM {result_table} WHERE year = ? AND month = ?", [target_year, target_month])
                class_res = cursor.fetchone()
                class_avg = round(class_res[0] if class_res and class_res[0] else 0, 2)
                
                cursor.execute(f"SELECT common_total, correct, wrong, not_answered, common_average, rank FROM {result_table} {filter_where}", filter_params)
                res = cursor.fetchone()
                t, c, w, na, avg, r = res if res else (0,0,0,0,0.0,0)

                self.kpi_data_store = {
                    "Total Questions": t, "Correct Questions": c, "Wrong Questions": w, "Not Answered": na,
                    "Class Average": f"{class_avg}%", "Your Average": f"{avg}%",
                    "Grade": self.calculate_grade(avg), "Rank": r
                }

            self.load_paper_performance_data(cursor, is_all_months)
            self.load_paper_distribution_data(cursor, is_all_months)
            
            if self.chart_data_bar:
                pcts = [p[1] for p in self.chart_data_bar]
                self.kpi_data_store["Paper Score"] = f"Highest: {max(pcts):.1f}%\nLowest: {min(pcts):.1f}%"
            else:
                self.kpi_data_store["Paper Score"] = "No papers"

            conn.close()
        except Exception as e:
            print(f"Data Load Error: {e}")
            if conn: conn.close()


    def calculate_grade(self, avg):
            if not avg: return "F"
            
            # අගය පූර්ණ සංඛ්‍යාවට වටයන්න (Round to nearest integer)
            # මෙය Grade එක තීරණය කිරීමට පමණක් බලපායි.
            # Display වන raw අගය වෙනස් නොවේ.
            rounded_avg = int(avg + 0.5)

            if rounded_avg >= 75: return "A"
            elif rounded_avg >= 65: return "B"
            elif rounded_avg >= 55: return "C"
            elif rounded_avg >= 35: return "S"
            return "F"

    def load_paper_performance_data(self, cursor, is_all_months):
        try:
            type_filter = ""
            if self.current_filter == "MCQ": type_filter = "AND pm.type_id = 1"
            elif self.current_filter == "Essay": type_filter = "AND pm.type_id IN (2, 3)"
            
            params, date_filter = [], ""
            if not is_all_months:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    date_filter = "AND strftime('%Y', pm.upload_date) = ? AND strftime('%m', pm.upload_date) = ?"
                    params.extend([str(dt.year), f"{dt.month:02d}"])
                except: pass

            if self.analyze_type == "Individual":
                params = [self.student_id] + params
                query = f"""
                    SELECT pm.paper_name, pm.type_id, pr.correct, pr.total
                    FROM paper_meta pm JOIN paper_results pr ON pm.paper_id = pr.paper_id
                    WHERE pr.student_id = ? {type_filter} {date_filter} ORDER BY pm.upload_date ASC
                """
                cursor.execute(query, params)
                results = cursor.fetchall()
                self.chart_data_line = []
                for row in results:
                    p_name, t_id, c, t = row
                    if t and t > 0:
                        pct = round((c / t) * 100, 1)
                        self.chart_data_line.append((self._format_paper_name(p_name, t_id), pct))
            else:
                col = f'"{self.student_id}"'
                query = f"""
                    SELECT pm.paper_name, pm.type_id, sc.{col}
                    FROM paper_meta pm JOIN student_chart sc ON pm.paper_id = sc."paper_id/student_id"
                    WHERE sc.{col} IS NOT NULL {type_filter} {date_filter} ORDER BY pm.upload_date ASC
                """
                cursor.execute(query, params)
                results = cursor.fetchall()
                self.chart_data_line = []
                for row in results:
                    p_name, t_id, s = row
                    if s is not None:
                        self.chart_data_line.append((self._format_paper_name(p_name, t_id), float(s)))

            # UPDATED: Limit to 30 columns
            self.chart_data_bar = self.chart_data_line[-30:] if len(self.chart_data_line) > 30 else self.chart_data_line
        except Exception as e:
            print(f"Chart Load Error: {e}")
            self.chart_data_bar = []

    def _format_paper_name(self, name, type_id):
        if type_id == 1: return name + " (MCQ)"
        elif type_id == 2: return name + " (Essay)"
        elif type_id == 3: return name + " (Speed Test)"
        return name

    def load_paper_distribution_data(self, cursor, is_all_months):
        try:
            self.grade_distribution = {"A": 0, "B": 0, "C": 0, "S": 0, "F": 0}
            self.paper_details_by_grade = {"A": [], "B": [], "C": [], "S": [], "F": []}
            
            type_filter = ""
            if self.current_filter == "MCQ": type_filter = "AND pm.type_id = 1"
            elif self.current_filter == "Essay": type_filter = "AND pm.type_id IN (2, 3)"
            
            params, date_filter = [], ""
            if not is_all_months:
                 try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    date_filter = "AND strftime('%Y', pm.upload_date) = ? AND strftime('%m', pm.upload_date) = ?"
                    params.extend([str(dt.year), f"{dt.month:02d}"])
                 except: pass

            # SORT ORDER: New to Old (DESC) enforced here
            if self.analyze_type == "Individual":
                params = [self.student_id] + params
                query = f"""
                    SELECT pm.paper_name, pm.type_id, pm.upload_date, pr.correct, pr.total
                    FROM paper_meta pm JOIN paper_results pr ON pm.paper_id = pr.paper_id
                    WHERE pr.student_id = ? {type_filter} {date_filter} ORDER BY pm.upload_date DESC
                """
                cursor.execute(query, params)
                results = cursor.fetchall()
                for row in results:
                    p, t, d, c, tot = row
                    if tot and tot > 0: self._process_grade_row(round(c/tot*100, 1), p, t, d)
            else:
                col = f'"{self.student_id}"'
                query = f"""
                    SELECT pm.paper_name, pm.type_id, pm.upload_date, sc.{col}
                    FROM paper_meta pm JOIN student_chart sc ON pm.paper_id = sc."paper_id/student_id"
                    WHERE sc.{col} IS NOT NULL {type_filter} {date_filter} ORDER BY pm.upload_date DESC
                """
                cursor.execute(query, params)
                results = cursor.fetchall()
                for row in results:
                    p, t, d, s = row
                    if s is not None: self._process_grade_row(float(s), p, t, d)

        except Exception as e:
            print(f"Dist Load Error: {e}")

    def _process_grade_row(self, pct, name, tid, date):
        grade = self.calculate_grade(pct)
        self.grade_distribution[grade] += 1
        ptype = "MCQ" if tid == 1 else "Essay" if tid == 2 else "Speed Test"
        self.paper_details_by_grade[grade].append((name, ptype, f"{pct:.1f}%", date.split()[0]))

    def open_detailed_chart(self):
        if self.chart_data_line: DetailedChartWindow(self.chart_data_line, self).exec()
        else: ModernMessageDialog("No Data", "No paper performance data.", "warning", self).exec()

    def open_paper_grade_details(self, grade):
        cols = ["Paper Name", "Paper Type", "Average", "Date"]
        data = self.paper_details_by_grade.get(grade, [])
        if not data: data = [("No papers found", "", "", "")]
        DetailTableWindow(f"Papers with Grade {grade}", cols, data, self, stretch_columns=True).exec()
