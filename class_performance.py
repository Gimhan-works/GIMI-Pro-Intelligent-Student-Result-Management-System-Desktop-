import os
import sqlite3
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QPainter
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QGridLayout, QPushButton, QSizePolicy, QScrollArea
)
from PySide6.QtCharts import QChart, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis

from analysis_utils import (
    apply_shadow, COLOR_TEXT_MAIN,
    ChartView, DetailedChartWindow, DetailTableWindow, FilterDialog, ModernMessageDialog
)


class ClassAnalysisDashboard(QMainWindow):
    """
    Class performance dashboard optimized for Desktop & Laptop screens.
    - Logic Updated: Grades are calculated based on ROUNDED averages.
    - Display Updated: Raw decimals are shown in tables.
    """

    KPI_ORDER = [
        "Total Students", "MCQ Questions", "Essay Questions",
        "Class Average", "Total Papers", "Paper Score"
    ]

    def __init__(self, year, month, analyze_type, data_path, parent=None):
        super().__init__(parent)
        self.year = str(year)
        self.month = month
        self.analyze_type = analyze_type
        self.data_path = data_path
        self.db_path = os.path.join(self.data_path, self.year, "data.db")

        # state
        self.current_filter = "Total"
        self.kpi_data = {}
        self.grade_counts = []
        self.top_performers = []
        self.chart_data_line = []
        self.chart_data_bar = []

        # cached widgets
        self.kpi_cards = {}
        self.trend_chart_view = None 
        self.trend_chart_title = None
        self.grade_content_layout = None
        self.top_performers_layout = None

        # window setup
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

        # build UI once
        self._init_ui()
        # initial data load
        self.load_dashboard_data()

    # ---------- UI creation (one-time) ----------
    def _init_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)
        central.setStyleSheet("background-color: #F0F4F8;")
        
        # Main vertical layout
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Header (Fixed Height)
        main_layout.addWidget(self._create_header())

        # 2. Scroll Area for Body (Prevents layout dropping/cutting on small screens)
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background: transparent;")
        
        # The container inside the scroll area
        self.body_widget = QWidget()
        self.body_widget.setStyleSheet("background-color: #F0F4F8;")
        
        # Layout for the body content
        self.body_layout = QHBoxLayout(self.body_widget)
        # Margins optimized: 15px is enough for clean look
        self.body_layout.setContentsMargins(15, 15, 15, 15) 
        self.body_layout.setSpacing(15)

        scroll_area.setWidget(self.body_widget)
        main_layout.addWidget(scroll_area)

        # Create panels
        self._build_left_panel()
        self._build_right_panel()

    def _create_header(self):
        header = QFrame(self)
        header.setFixedHeight(60)
        header.setStyleSheet("background-color: #2d3748; border-bottom: 1px solid #4a5568;")
        apply_shadow(header, blur=20, color=QColor(0, 0, 0, 80))
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(10)

        self.header_title = QLabel(self._header_text(), header)
        self.header_title.setStyleSheet("font-family: 'Segoe UI'; font-size: 20px; font-weight: 800; color: white;")
        layout.addWidget(self.header_title)
        layout.addStretch()

        btn_style = """
            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 6px 15px;
                color: white;
                font-weight: 700;
                font-size: 12px;
                font-family: 'Segoe UI';
            }
        """

        if self.month != "All Months":
            btn_filter = QPushButton("⚡ Filter", header)
            btn_filter.setCursor(Qt.PointingHandCursor)
            btn_filter.setStyleSheet(btn_style + "QPushButton { background: #3b82f6; } QPushButton:hover { background: #2563eb; }")
            btn_filter.clicked.connect(self.open_filter_dialog)
            layout.addWidget(btn_filter)

        btn_close = QPushButton("✖ Exit", header)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet(btn_style + "QPushButton { background: #ef4444; } QPushButton:hover { background: #dc2626; }")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

        return header

    def _header_text(self):
        base = f"{self.year} Class Performance"
        if self.month and self.month != "All Months":
            base += f" - {self.month}"
        return f"{base} | {self.current_filter}"

    def _build_left_panel(self):
        left_panel = QWidget()
        left_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(15)

        # 1. KPI grid
        self.kpi_grid_widget = QWidget(left_panel)
        self.kpi_grid_widget.setMinimumHeight(200) 
        self.kpi_grid = QGridLayout(self.kpi_grid_widget)
        self.kpi_grid.setSpacing(15)
        self.kpi_grid.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.kpi_grid_widget)

        # Charts area
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(15)

        # 2. Trend chart container
        self.trend_chart_container = QFrame(left_panel)
        self.trend_chart_container.setStyleSheet("background: #1e293b; border-radius: 16px;")
        self.trend_chart_container.setMinimumWidth(300)
        apply_shadow(self.trend_chart_container)
        self.trend_chart_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        trend_layout = QVBoxLayout(self.trend_chart_container)
        trend_layout.setContentsMargins(15, 15, 15, 15)

        self.trend_chart_title = QLabel("Paper Overview", self.trend_chart_container)
        self.trend_chart_title.setStyleSheet("color: white; font-weight: 700; font-size: 16px;")
        trend_layout.addWidget(self.trend_chart_title)
        trend_layout.addSpacing(10)

        initial_chart = QChart()
        initial_chart.setBackgroundBrush(QColor("#1e293b"))
        initial_chart.legend().hide()
        
        self.trend_chart_view = ChartView(initial_chart, parent=self.trend_chart_container)
        self.trend_chart_view.setRenderHint(QPainter.Antialiasing)
        self.trend_chart_view.setStyleSheet("background: transparent;")
        self.trend_chart_view.clicked.connect(self.open_detailed_chart)
        
        trend_layout.addWidget(self.trend_chart_view)

        charts_layout.addWidget(self.trend_chart_container, 2)

        # 3. Grade distribution container
        self.grade_dist_container = QFrame(left_panel)
        self.grade_dist_container.setStyleSheet("background: white; border-radius: 16px;")
        self.grade_dist_container.setMinimumWidth(200)
        apply_shadow(self.grade_dist_container)
        self.grade_dist_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        grade_layout = QVBoxLayout(self.grade_dist_container)
        grade_layout.setSpacing(10)
        grade_layout.setContentsMargins(15, 15, 15, 15)

        title = QLabel("Grade Distribution", self.grade_dist_container)
        title.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 700; font-size: 16px;")
        grade_layout.addWidget(title)

        self.grade_content_container = QWidget(self.grade_dist_container)
        self.grade_content_layout = QVBoxLayout(self.grade_content_container)
        self.grade_content_layout.setSpacing(8)
        self.grade_content_layout.setContentsMargins(0, 10, 0, 0)
        grade_layout.addWidget(self.grade_content_container)
        grade_layout.addStretch()

        charts_layout.addWidget(self.grade_dist_container, 1)
        left_layout.addLayout(charts_layout, 1)

        self._replace_body_widget_at_index(0, left_panel)

    def _build_right_panel(self):
        # Container for Top Performers
        container = QFrame(self.body_widget)
        container.setFixedWidth(330) 
        container.setMinimumHeight(500)
        container.setStyleSheet("background: rgba(255,255,255,0.95); border-radius: 16px;")
        apply_shadow(container)
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)

        h_layout = QHBoxLayout()
        title = QLabel("🏆 Top Performers", container)
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #1e293b;")
        h_layout.addWidget(title)
        h_layout.addStretch()

        btn_view_all = QPushButton("View All", container)
        btn_view_all.setFixedSize(100, 36)
        btn_view_all.setStyleSheet("""
            QPushButton {
                background-color: #000080;
                color: white;
                border-radius: 6px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #000066; }
        """)
        btn_view_all.setCursor(Qt.PointingHandCursor)
        btn_view_all.clicked.connect(self.open_all_students_table)
        h_layout.addWidget(btn_view_all)

        layout.addLayout(h_layout)
        layout.addSpacing(10)

        self.top_performers_container = QWidget(container)
        self.top_performers_layout = QVBoxLayout(self.top_performers_container)
        self.top_performers_layout.setContentsMargins(0, 0, 0, 0)
        self.top_performers_layout.setSpacing(8) 
        layout.addWidget(self.top_performers_container)
        layout.addStretch()

        self._replace_body_widget_at_index(1, container)

    def _replace_body_widget_at_index(self, index, widget):
        while self.body_layout.count() <= index:
            spacer = QWidget(self.body_widget)
            spacer.setFixedWidth(0)
            self.body_layout.addWidget(spacer)

        existing_item = self.body_layout.itemAt(index)
        existing_widget = existing_item.widget() if existing_item else None
        if existing_widget:
            if existing_widget is not widget:
                self.body_layout.removeWidget(existing_widget)
                existing_widget.setParent(None)
                self.body_layout.insertWidget(index, widget)
        else:
            self.body_layout.insertWidget(index, widget)

    # ---------- Data loading & updating ----------
    def open_filter_dialog(self):
        dlg = FilterDialog(self)
        if dlg.exec():
            self.current_filter = dlg.selected_type
            self.header_title.setText(self._header_text())
            self.load_dashboard_data()

    def get_db_connection(self):
        if not os.path.exists(self.db_path):
            return None
        return sqlite3.connect(self.db_path)

    def load_dashboard_data(self):
        self.setUpdatesEnabled(False)
        conn = self.get_db_connection()
        if not conn:
            self.setUpdatesEnabled(True)
            ModernMessageDialog("Error", "Database not found for this class year.", "error", self).exec()
            return

        try:
            cursor = conn.cursor()

            is_all_months = (self.month == "All Months")
            filter_year = 0
            filter_month = 0
            if not is_all_months:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    filter_year = dt.year
                    filter_month = dt.month
                except Exception:
                    pass

            if is_all_months:
                table_result = "total_result"
            elif self.current_filter == "Total":
                table_result = "total_month_result"
            elif self.current_filter == "MCQ":
                table_result = "mcq_month_result"
            else:
                table_result = "essay_month_result"

            paper_type_clause = ""
            if self.current_filter == "MCQ":
                paper_type_clause = "AND type_id = 1"
            elif self.current_filter == "Essay":
                paper_type_clause = "AND type_id IN (2,3)"

            date_clause = ""
            params_date = []
            if not is_all_months:
                date_clause = "AND strftime('%Y', upload_date) = ? AND strftime('%m', upload_date) = ?"
                params_date = [str(filter_year), f"{filter_month:02d}"]

            result_where = ""
            params_result = []
            if not is_all_months:
                result_where = "WHERE year = ? AND month = ?"
                params_result = [filter_year, filter_month]

            # KPI Data
            cursor.execute(f"SELECT COUNT(student_id) FROM {table_result} {result_where}", params_result)
            total_students = cursor.fetchone()[0] or 0

            q_where = ""
            q_params = []
            if not is_all_months:
                q_where = "WHERE year = ? AND month = ?"
                q_params = [filter_year, filter_month]
            cursor.execute(f"SELECT SUM(mcq), SUM(essay) FROM question_meta {q_where}", q_params)
            row_q = cursor.fetchone()
            mcq_qs = row_q[0] if row_q and row_q[0] else 0
            essay_qs = row_q[1] if row_q and row_q[1] else 0

            # CAST average to REAL for numeric sorting
            query_paper = f"""
                SELECT COUNT(paper_id), MAX(CAST(average AS REAL)), MIN(CAST(average AS REAL))
                FROM paper_meta
                WHERE 1=1 {date_clause} {paper_type_clause}
            """
            cursor.execute(query_paper, params_date)
            row_p = cursor.fetchone()
            total_papers = row_p[0] if row_p and row_p[0] else 0
            highest_score = row_p[1] if row_p and row_p[1] is not None else 0
            lowest_score = row_p[2] if row_p and row_p[2] is not None else 0

            avg_query = f"SELECT SUM(common_average), COUNT(student_id) FROM {table_result} {result_where}"
            cursor.execute(avg_query, params_result)
            row_avg = cursor.fetchone()
            sum_student_scores = row_avg[0] if row_avg and row_avg[0] else 0
            count_students_val = row_avg[1] if row_avg and row_avg[1] else 0
            class_avg = round(sum_student_scores / count_students_val, 2) if count_students_val > 0 else 0.0

            self.kpi_data = {
                "Students": total_students,
                "MCQ Qs": mcq_qs,
                "Essay Qs": essay_qs,
                "Average": f"{class_avg}%",
                "Papers": total_papers,
                "Highest": f"{highest_score}%",
                "Lowest": f"{lowest_score}%"
            }

            # Top Performers
            sql_top = f"""
                SELECT r.rank, COALESCE(s.name, 'Unknown'), r.student_id, r.common_average, COALESCE(s.school, 'Unknown')
                FROM {table_result} r
                LEFT JOIN student_details s ON r.student_id = s.student_id
                {result_where}
                ORDER BY r.rank ASC
                LIMIT 10
            """
            cursor.execute(sql_top, params_result)
            self.top_performers = cursor.fetchall() or []

            # Charts
            sql_line = f"""
                SELECT paper_name, average
                FROM paper_meta
                WHERE 1=1 {date_clause} {paper_type_clause}
                ORDER BY upload_date ASC
            """
            cursor.execute(sql_line, params_date)
            self.chart_data_line = cursor.fetchall() or []

            sql_bar = f"""
                SELECT paper_name, average
                FROM paper_meta
                WHERE 1=1 {date_clause} {paper_type_clause}
                ORDER BY upload_date DESC
                LIMIT 30
            """
            cursor.execute(sql_bar, params_date)
            data = cursor.fetchall() or []
            self.chart_data_bar = data[::-1]  # ලිස්ට් එක අනිත් පැත්ත හරවයි

        except Exception as e:
            print("Data Load Error:", e)
        finally:
            conn.close()

        try:
            self._ensure_kpi_cards()
            self._update_kpi_cards()
            self._update_trend_chart()
            self._update_grade_distribution()
            self._update_top_performers()
        finally:
            self.setUpdatesEnabled(True)
            self.update()

    # ---------- KPI logic ----------
    def _ensure_kpi_cards(self):
        if self.kpi_cards:
            return

        kpi_definitions = [
            ("Total Students", "Students", "👨‍🎓", ["#0f2027", "#203a43"]),
            ("MCQ Questions", "MCQ Qs", "📝", ["#c31432", "#240b36"]),
            ("Essay Questions", "Essay Qs", "✍️", ["#200122", "#6f0000"]),
            ("Class Average", "Average", "📈", ["#0f0c29", "#302b63"]),
            ("Total Papers", "Papers", "📄", ["#141e30", "#243b55"]),
            ("Paper Score", "Paper Score", "📊", ["#c04848", "#480048"]),
        ]

        for title, key, icon, colors in kpi_definitions:
            card = QFrame(self.kpi_grid_widget)
            stops = ", ".join([f"stop:{i} {c}" for i, c in enumerate(colors)])
            card.setStyleSheet(f"QFrame {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, {stops}); border-radius: 16px; border: none; }}")
            
            card.setMinimumHeight(90)
            card.setMaximumHeight(120)
            card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

            layout = QHBoxLayout(card)
            layout.setContentsMargins(15, 15, 15, 15)

            text_layout = QVBoxLayout()
            text_layout.setSpacing(2)

            lbl_title = QLabel(title, card)
            lbl_title.setStyleSheet("color: #cbd5e1; font-size: 13px; font-weight: 600; background: transparent;")

            lbl_value = QLabel("", card)
            lbl_value.setObjectName(f"value_label_{title}")
            lbl_value.setTextFormat(Qt.PlainText)
            lbl_value.setWordWrap(True)
            lbl_value.setStyleSheet("color: white; font-size: 32px; font-weight: 800; font-family: 'Segoe UI';")

            text_layout.addWidget(lbl_title)
            text_layout.addWidget(lbl_value)

            lbl_icon = QLabel(icon, card)
            lbl_icon.setFixedSize(40, 40)
            lbl_icon.setAlignment(Qt.AlignCenter)
            lbl_icon.setStyleSheet("font-size: 22px; background: rgba(255,255,255,0.15); border-radius: 20px;")

            layout.addLayout(text_layout)
            layout.addStretch()
            layout.addWidget(lbl_icon)

            self.kpi_cards[title] = {
                "widget": card,
                "value_label": lbl_value,
                "key": key
            }
        
        self._reorganize_kpi_grid()

    def _reorganize_kpi_grid(self):
        while self.kpi_grid.count():
            item = self.kpi_grid.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(self.kpi_grid_widget)
                w.hide()

        row = col = 0
        for title in self.KPI_ORDER:
            entry = self.kpi_cards.get(title)
            if not entry:
                continue
            widget = entry["widget"]
            
            visible = True
            if self.current_filter == "MCQ" and "Essay" in title:
                visible = False
            if self.current_filter == "Essay" and "MCQ" in title:
                visible = False
            
            widget.setVisible(visible)
            if visible:
                self.kpi_grid.addWidget(widget, row, col)
                col += 1
                if col >= 3:
                    col = 0
                    row += 1

    def _update_kpi_cards(self):
        paper_score_str = f"Highest: {self.kpi_data.get('Highest')}   Lowest: {self.kpi_data.get('Lowest')}"
        mapping = {
            "Total Students": self.kpi_data.get("Students", 0),
            "MCQ Questions": self.kpi_data.get("MCQ Qs", 0),
            "Essay Questions": self.kpi_data.get("Essay Qs", 0),
            "Class Average": self.kpi_data.get("Average", "0%"),
            "Total Papers": self.kpi_data.get("Papers", 0),
            "Paper Score": paper_score_str,
        }

        for title, entry in self.kpi_cards.items():
            value_label = entry["value_label"]
            if title in mapping:
                text = str(mapping[title])
                value_label.setText(text)
                if len(text) > 15:
                    fs = "15px"
                    fw = "700"
                else:
                    fs = "32px"
                    fw = "800"
                value_label.setStyleSheet(f"color: white; font-size: {fs}; font-weight: {fw}; font-family: 'Segoe UI';")

        self._reorganize_kpi_grid()

    # ---------- Trend chart (IN-PLACE Update) ----------
    def _update_trend_chart(self):
        count = len(self.chart_data_bar)
        self.trend_chart_title.setText(f"Paper Overview (Latest {count} papers)")

        chart = self.trend_chart_view.chart()
        chart.removeAllSeries()
        for axis in chart.axes():
            chart.removeAxis(axis)

        bar_set = QBarSet("Avg Score")
        bar_set.setColor(QColor("#3b82f6"))
        data_points = [p[1] for p in self.chart_data_bar] or [0]
        bar_set.append(data_points)

        series = QBarSeries()
        series.append(bar_set)
        
        chart.setAnimationOptions(QChart.NoAnimation) 
        chart.addSeries(series)

        axisX = QBarCategoryAxis()
        axisX.setVisible(False)
        chart.addAxis(axisX, Qt.AlignBottom)
        series.attachAxis(axisX)

        axisY = QValueAxis()
        axisY.setRange(0, 100)
        axisY.setLabelsBrush(QBrush(QColor("#94a3b8")))
        axisY.setGridLineColor(QColor("#334155"))
        chart.addAxis(axisY, Qt.AlignLeft)
        series.attachAxis(axisY)
        
        chart.setAnimationOptions(QChart.SeriesAnimations)

    # ---------- Grade distribution (Updated for Rounded Logic) ----------
    def _update_grade_distribution(self):
        while self.grade_content_layout.count():
            item = self.grade_content_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        class ClickableBubble(QLabel):
            def __init__(self, text, min_v, max_v, color, parent=None):
                super().__init__(text, parent)
                self.min_v = min_v
                self.max_v = max_v
                self.setFixedSize(50, 50)
                self.setAlignment(Qt.AlignCenter)
                self.setCursor(Qt.PointingHandCursor)
                self.setStyleSheet(
                    f"QLabel {{ background-color: {color}; color: white; border-radius: 25px; "
                    "font-weight: bold; font-size: 16px; border: 2px solid transparent; }} "
                    "QLabel:hover { border: 2px solid #ffffff; }"
                )

            def mousePressEvent(self, ev):
                top = self.window()
                if hasattr(top, "open_grade_details"):
                    top.open_grade_details(self.text(), self.min_v, self.max_v)

        # Grade Configuration: (Name, Min, Max, Color)
        # Uses Integer logic for display and grouping
        grades_config = [
            ("A", 75, 100, "#10B981"),
            ("B", 65, 74,  "#3B82F6"),
            ("C", 55, 64,  "#F59E0B"),
            ("S", 35, 54,  "#8B5CF6"),
            ("F", 0,  34,  "#EF4444"),
        ]

        conn = self.get_db_connection()
        if not conn:
            return
            
        try:
            cursor = conn.cursor()
            is_all_months = (self.month == "All Months")
            
            if is_all_months:
                table_result = "total_result"
            elif self.current_filter == "Total":
                table_result = "total_month_result"
            elif self.current_filter == "MCQ":
                table_result = "mcq_month_result"
            else:
                table_result = "essay_month_result"
            
            base_where = ""
            base_params = []
            if not is_all_months:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    base_where = "WHERE year = ? AND month = ?"
                    base_params = [dt.year, dt.month]
                except:
                    pass

            for g_name, min_v, max_v, color in grades_config:
                # IMPORTANT: Round the average first, then check range
                cond = "ROUND(common_average) BETWEEN ? AND ?"

                sql = f"SELECT COUNT(*) FROM {table_result} {base_where}"
                if base_where:
                    sql += f" AND {cond}"
                    params = base_params + [min_v, max_v]
                else:
                    sql += f" WHERE {cond}"
                    params = [min_v, max_v]

                cursor.execute(sql, params)
                count = cursor.fetchone()[0] or 0

                row_widget = QWidget(self.grade_content_container)
                row_layout = QHBoxLayout(row_widget)
                row_layout.setContentsMargins(0, 0, 0, 0)
                row_layout.setSpacing(8)

                circle = ClickableBubble(g_name, min_v, max_v, color, parent=row_widget)
                info = QLabel(f"{count} Students", row_widget)
                info.setStyleSheet("color: #334155; font-weight: 600; font-size: 14px;")
                
                row_layout.addWidget(circle)
                row_layout.addWidget(info)
                row_layout.addStretch()
                self.grade_content_layout.addWidget(row_widget)
        
        except Exception as e:
            print(f"Error in grades: {e}")
        finally:
            conn.close()

        self.grade_content_layout.addStretch()

    # ---------- Top performers ----------
    def _update_top_performers(self):
        while self.top_performers_layout.count():
            item = self.top_performers_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for row_data in self.top_performers[:10]:
            rank, name, sid, avg, school = row_data
            score = f"{avg}%"
            bg_color = "#fffbeb" if rank <= 3 else "#f0fdf4"
            text_color = "#b45309" if rank <= 3 else "#166534"

            row = QFrame(self.top_performers_container)
            row.setStyleSheet(f"QFrame {{ background-color: {bg_color}; border-radius: 10px; }}")
            row.setFixedHeight(48) 
            
            r_layout = QHBoxLayout(row)
            r_layout.setContentsMargins(15, 5, 15, 5)
            r_layout.setSpacing(10)

            lbl_rank = QLabel("🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else str(rank), row)
            lbl_rank.setFixedWidth(30)
            lbl_rank.setAlignment(Qt.AlignCenter)
            lbl_rank.setStyleSheet(f"color: {text_color}; font-weight: bold; font-size: 15px;")

            name_box = QWidget(row)
            name_layout = QVBoxLayout(name_box)
            name_layout.setContentsMargins(0, 0, 0, 0)
            name_layout.setSpacing(2)
            
            lbl_name = QLabel(name, name_box)
            lbl_name.setStyleSheet("font-weight: 700; color: #1e293b; font-size: 14px;")
            
            lbl_id = QLabel(str(sid), name_box)
            lbl_id.setStyleSheet("font-weight: 500; color: #64748b; font-size: 12px;")
            
            name_layout.addWidget(lbl_name)
            name_layout.addWidget(lbl_id)

            lbl_score = QLabel(score, row)
            lbl_score.setFixedSize(60, 30)
            lbl_score.setAlignment(Qt.AlignCenter)
            lbl_score.setStyleSheet(f"background-color: {text_color}; color: white; border-radius: 6px; font-weight: 800; font-size: 14px;")

            r_layout.addWidget(lbl_rank)
            r_layout.addWidget(name_box, 1)
            r_layout.addWidget(lbl_score)
            self.top_performers_layout.addWidget(row)

        self.top_performers_layout.addStretch()

    # ---------- Helper actions ----------
    def open_detailed_chart(self):
        DetailedChartWindow(self.chart_data_line, self).exec()

    def open_grade_details(self, grade_label, min_v, max_v):
        # Updated Title to be Simple
        cols = [
            "Student ID", "Student Name", "School", "Correct\nQuestions",
            "Wrong\nQuestions", "Not Answered\nQuestions", "Total\nQuestions",
            "Average", "Rank"
        ]
        
        conn = self.get_db_connection()
        if not conn:
            return
            
        try:
            cursor = conn.cursor()
            is_all_months = (self.month == "All Months")
            
            if is_all_months:
                table_result = "total_result"
            elif self.current_filter == "Total":
                table_result = "total_month_result"
            elif self.current_filter == "MCQ":
                table_result = "mcq_month_result"
            else:
                table_result = "essay_month_result"

            # Filter Logic: Using ROUND
            cond = "ROUND(common_average) BETWEEN ? AND ?"
            params = [min_v, max_v]
            
            where_clause = f"WHERE {cond}"
            if not is_all_months:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    where_clause += " AND year = ? AND month = ?"
                    params.extend([dt.year, dt.month])
                except Exception:
                    pass

            # Selection Logic: Using RAW Value (common_average)
            sql = f"""
                SELECT r.student_id, COALESCE(s.name,'Unknown'), COALESCE(s.school,'Unknown'),
                       r.correct, r.wrong, r.not_answered, r.common_total, 
                       r.common_average, 
                       r.rank
                FROM {table_result} r
                LEFT JOIN student_details s ON r.student_id = s.student_id
                {where_clause}
                ORDER BY r.rank ASC
            """
            cursor.execute(sql, params)
            rows = cursor.fetchall() or []
        finally:
            conn.close()

        formatted = []
        for r in rows:
            row = list(r)
            # Display Raw Decimal Value with %
            row[7] = f"{row[7]}%" 
            formatted.append(row)

        window_title = f"GRADE {grade_label} STUDENTS"
        DetailTableWindow(window_title, cols, formatted, self).exec()

    def open_all_students_table(self):
        cols = ["Student ID", "Student Name", "School", "Average", "Rank"]
        conn = self.get_db_connection()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            is_all_months = (self.month == "All Months")
            if is_all_months:
                table_result = "total_result"
            elif self.current_filter == "Total":
                table_result = "total_month_result"
            elif self.current_filter == "MCQ":
                table_result = "mcq_month_result"
            else:
                table_result = "essay_month_result"

            where_clause = ""
            params = []
            if not is_all_months:
                try:
                    dt = datetime.strptime(self.month, "%Y %B")
                    where_clause = "WHERE year = ? AND month = ?"
                    params = [dt.year, dt.month]
                except Exception:
                    pass

            # Displaying Raw Values for Consistency
            sql = f"""
                SELECT r.student_id, COALESCE(s.name,'Unknown'), COALESCE(s.school,'Unknown'),
                       r.common_average, 
                       r.rank
                FROM {table_result} r
                LEFT JOIN student_details s ON r.student_id = s.student_id
                {where_clause}
                ORDER BY r.rank ASC
            """
            cursor.execute(sql, params)
            rows = cursor.fetchall() or []
        finally:
            conn.close()

        formatted = [[r[0], r[1], r[2], f"{r[3]}%", r[4]] for r in rows]
        DetailTableWindow("All Students Performance", cols, formatted, self).exec()
