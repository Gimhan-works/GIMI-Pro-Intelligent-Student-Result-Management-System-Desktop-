import sys
import os
import sqlite3
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QPushButton, QFrame, QScrollArea, QMessageBox, QCompleter
)
from PySide6.QtCore import Qt, QStringListModel, QTimer

# Import shared utils and other pages
from analysis_utils import (
    COLOR_BG, COLOR_WHITE, COLOR_DANGER, COLOR_PRIMARY, 
    COLOR_CARD_BG, COLOR_TEXT_MAIN, COLOR_TEXT_MUTED,
    FONT_FAMILY, STYLE_COMBO, STYLE_BTN, apply_shadow,
    LoadingDialog, ModernMessageDialog
)
from class_performance import ClassAnalysisDashboard
from student_performance import StudentAnalysisDashboard

class AnalysisPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.initUI()
        self.active_dashboard = None 

    def initUI(self):
        self.setObjectName("analysisPage")
        self.setStyleSheet(f"#analysisPage {{ background-color: {COLOR_BG}; }}")

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(content_widget)
        self.content_layout.setContentsMargins(40, 40, 40, 40)
        self.content_layout.setSpacing(30)

        top_bar = QHBoxLayout()
        top_bar.addStretch()
        
        self.reset_btn = QPushButton("Refresh / Reset")
        self.reset_btn.setCursor(Qt.PointingHandCursor)
        self.reset_btn.setFixedWidth(160)
        self.reset_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {COLOR_WHITE}; color: {COLOR_DANGER}; border: 2px solid {COLOR_DANGER}; padding: 8px; border-radius: 8px; font-weight: bold; font-family: '{FONT_FAMILY}'; font-size: 10pt; }} 
            QPushButton:hover {{ background-color: {COLOR_DANGER}; color: {COLOR_WHITE}; }}
        """)
        self.reset_btn.clicked.connect(self.reset_all_fields)
        top_bar.addWidget(self.reset_btn)
        self.content_layout.addLayout(top_bar)

        header_lbl = QLabel("Performance Analysis")
        header_lbl.setStyleSheet(f"font-size: 28px; font-weight: 800; color: {COLOR_PRIMARY}; font-family: '{FONT_FAMILY}';")
        self.content_layout.addWidget(header_lbl)

        # --- Class Performance Card ---
        self.class_card = self.create_card("Class Performance", "📈")
        self.setup_class_card_content()
        self.content_layout.addWidget(self.class_card)

        # --- Student Performance Card ---
        self.student_card = self.create_card("Student Performance", "🎓")
        self.setup_student_card_content()
        self.content_layout.addWidget(self.student_card)

        self.content_layout.addStretch()
        scroll.setWidget(content_widget)
        self.main_layout.addWidget(scroll)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_all_data()

    def create_card(self, title, icon):
        card = QFrame()
        card.setStyleSheet(f"background-color: {COLOR_CARD_BG}; border-radius: 16px; border: 1px solid #e2e8f0;")
        apply_shadow(card, blur=20, opacity=0.05)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(30, 25, 30, 30)
        layout.setSpacing(20)
        
        title_box = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size: 24px; background: transparent; border: none;")
        text_lbl = QLabel(title)
        text_lbl.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {COLOR_TEXT_MAIN}; border: none; background: transparent;")
        title_box.addWidget(icon_lbl); title_box.addWidget(text_lbl); title_box.addStretch()
        layout.addLayout(title_box)
        
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #f1f5f9; border: none; max-height: 1px;")
        layout.addWidget(line)
        return card

    # -------------------------------------------------------------------------
    # CLASS PERFORMANCE SETUP
    # -------------------------------------------------------------------------
    def setup_class_card_content(self):
        layout = self.class_card.layout()
        form_layout = QHBoxLayout(); form_layout.setSpacing(20)
        
        self.c1_year_combo = QComboBox(); self.c1_year_combo.setStyleSheet(STYLE_COMBO); self.c1_year_combo.setFixedWidth(180)
        self.add_labeled_input(form_layout, "Class Year", self.c1_year_combo)
        
        self.c1_month_combo = QComboBox(); self.c1_month_combo.setStyleSheet(STYLE_COMBO); self.c1_month_combo.setFixedWidth(200); self.c1_month_combo.setEnabled(False)
        self.add_labeled_input(form_layout, "Select Month", self.c1_month_combo)
        
        self.c1_type_combo = QComboBox()
        self.c1_type_combo.addItem("Common") 
        self.c1_type_combo.setStyleSheet(STYLE_COMBO)
        self.c1_type_combo.setFixedWidth(150)
        self.c1_type_combo.setEnabled(False)
        self.add_labeled_input(form_layout, "Analyze Type", self.c1_type_combo)
        
        layout.addLayout(form_layout)

        btn_box = QHBoxLayout(); btn_box.addStretch()
        self.c1_btn = QPushButton("Analyze"); self.c1_btn.setCursor(Qt.PointingHandCursor); self.c1_btn.setStyleSheet(STYLE_BTN)
        self.c1_btn.clicked.connect(self.on_class_analyze)
        btn_box.addWidget(self.c1_btn)
        layout.addLayout(btn_box)
        
        # Connect Signals
        self.c1_year_combo.currentTextChanged.connect(self.load_class_months)

    # -------------------------------------------------------------------------
    # STUDENT PERFORMANCE SETUP
    # -------------------------------------------------------------------------
    def setup_student_card_content(self):
        layout = self.student_card.layout()
        row1 = QHBoxLayout(); row1.setSpacing(20)
        
        # Year Combo
        self.c2_year_combo = QComboBox(); self.c2_year_combo.setStyleSheet(STYLE_COMBO); self.c2_year_combo.setFixedWidth(150)
        self.add_labeled_input(row1, "Class Year", self.c2_year_combo)
        
        # Month Combo
        self.c2_month_combo = QComboBox(); self.c2_month_combo.setStyleSheet(STYLE_COMBO); self.c2_month_combo.setFixedWidth(180); self.c2_month_combo.setEnabled(False)
        self.add_labeled_input(row1, "Select Month", self.c2_month_combo)
        
        # Student ID Search
        self.c2_student_combo = QComboBox(); self.c2_student_combo.setEditable(True); self.c2_student_combo.setInsertPolicy(QComboBox.NoInsert); self.c2_student_combo.setStyleSheet(STYLE_COMBO); self.c2_student_combo.setFixedWidth(200); self.c2_student_combo.setEnabled(False)
        self.c2_student_combo.lineEdit().setPlaceholderText("Select Year/Month first...")
        
        self.student_completer = QCompleter(); self.student_completer.setFilterMode(Qt.MatchContains); self.student_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.c2_student_combo.setCompleter(self.student_completer)
        self.add_labeled_input(row1, "Student ID", self.c2_student_combo)
        
        # Analyze Type
        self.c2_type_combo = QComboBox(); self.c2_type_combo.addItems(["Individual", "Common"]); self.c2_type_combo.setStyleSheet(STYLE_COMBO); self.c2_type_combo.setFixedWidth(140)
        self.add_labeled_input(row1, "Analyze Type", self.c2_type_combo)
        layout.addLayout(row1)

        btn_box = QHBoxLayout(); btn_box.addStretch()
        self.c2_btn = QPushButton("Analyze"); self.c2_btn.setCursor(Qt.PointingHandCursor); self.c2_btn.setStyleSheet(STYLE_BTN)
        self.c2_btn.clicked.connect(self.on_student_analyze)
        btn_box.addWidget(self.c2_btn)
        layout.addLayout(btn_box)
        
        # Connect Signals (Using Real Logic)
        self.c2_year_combo.currentTextChanged.connect(self.load_student_months)
        self.c2_month_combo.currentIndexChanged.connect(self.load_student_ids)

    def reset_all_fields(self):
        self.c1_month_combo.clear(); self.c1_month_combo.setEnabled(False)
        self.c2_month_combo.clear(); self.c2_month_combo.setEnabled(False)
        self.c2_student_combo.clear(); self.c2_student_combo.setEnabled(False)
        self.refresh_all_data()

    def add_labeled_input(self, layout, label_text, widget):
        container = QVBoxLayout(); container.setSpacing(5)
        lbl = QLabel(label_text); lbl.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {COLOR_TEXT_MUTED}; background: transparent; border: none;")
        container.addWidget(lbl); container.addWidget(widget)
        layout.addLayout(container)

    def refresh_all_data(self):
        self.c1_year_combo.blockSignals(True)
        self.c2_year_combo.blockSignals(True)
        
        self.c1_year_combo.clear()
        self.c2_year_combo.clear()
        
        available_years = []
        if os.path.exists(self.data_path):
            try:
                items = os.listdir(self.data_path)
                for item in items:
                    full_path = os.path.join(self.data_path, item)
                    if os.path.isdir(full_path) and item.isdigit():
                        available_years.append(item)
            except Exception as e:
                print(f"Error scanning directories: {e}")

        available_years.sort(reverse=True)
        combo_items = ["Select Year"] + available_years
        
        self.c1_year_combo.addItems(combo_items)
        self.c2_year_combo.addItems(combo_items)

        self.c1_year_combo.blockSignals(False)
        self.c2_year_combo.blockSignals(False)

    # -------------------------------------------------------------------------
    # LOGIC: Load Months (Generic Helper)
    # -------------------------------------------------------------------------
    def _get_months_for_year(self, year_text):
        """Helper to fetch months from DB."""
        if year_text == "Select Year" or not year_text:
            return []

        db_path = os.path.join(self.data_path, year_text, "data.db")
        if not os.path.exists(db_path):
            return []

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            # Fetch months where papers exist (from paper_meta or question_meta)
            # Assuming 'paper_meta' or similar holds the dates. 
            # Based on previous context, user used 'question_meta' in mockup, 
            # but usually it's 'paper_meta'. Let's check 'paper_meta' logic first 
            # or stick to the previous file logic which used 'question_meta' (assuming it exists).
            # BUT: In database_manager.py, table is 'paper_meta'. Let's use 'paper_meta'.
            
            try:
                # Check paper_meta first
                query = "SELECT DISTINCT upload_date FROM paper_meta ORDER BY upload_date DESC"
                cursor.execute(query)
                rows = cursor.fetchall()
                dates = [datetime.strptime(row[0], "%Y-%m-%d") for row in rows]
            except:
                # Fallback if paper_meta structure is different (Error handling)
                conn.close()
                return []
            
            conn.close()

            # Process unique Year-Month combinations
            unique_months = set()
            sorted_months = []
            
            for dt in dates:
                key = (dt.year, dt.month)
                if key not in unique_months:
                    unique_months.add(key)
                    sorted_months.append(key)
            
            # Sort descending
            sorted_months.sort(key=lambda x: (x[0], x[1]), reverse=True)
            
            display_list = []
            for y, m in sorted_months:
                date_obj = datetime(y, m, 1)
                display_str = date_obj.strftime("%Y %B") # e.g., 2025 January
                display_list.append(display_str)
                
            return display_list

        except Exception as e:
            print(f"Error loading months: {e}")
            return []

    def load_class_months(self, year_text):
        self.c1_month_combo.clear()
        months = self._get_months_for_year(year_text)
        
        if months:
            self.c1_month_combo.setEnabled(True)
            self.c1_month_combo.addItem("All Months")
            self.c1_month_combo.addItems(months)
            self.c1_type_combo.setEnabled(True)
        else:
            self.c1_month_combo.setEnabled(False)
            self.c1_month_combo.addItem("No Data")
            self.c1_type_combo.setEnabled(False)

    def load_student_months(self, year_text):
        self.c2_month_combo.blockSignals(True)
        self.c2_month_combo.clear()
        self.c2_student_combo.clear()
        self.c2_student_combo.lineEdit().setPlaceholderText("Select Year/Month first...")
        
        months = self._get_months_for_year(year_text)
        
        if months:
            self.c2_month_combo.setEnabled(True)
            self.c2_month_combo.addItem("All Months")
            self.c2_month_combo.addItems(months)
        else:
            self.c2_month_combo.setEnabled(False)
            self.c2_month_combo.addItem("No Data")
            self.c2_student_combo.setEnabled(False)
            
        self.c2_month_combo.blockSignals(False)
        # Trigger student load manually for default selection
        if months:
            self.load_student_ids()

    # -------------------------------------------------------------------------
    # LOGIC: Load Student IDs (Connected to Database)
    # -------------------------------------------------------------------------
    def load_student_ids(self):
        year_text = self.c2_year_combo.currentText()
        month_text = self.c2_month_combo.currentText()
        
        if year_text == "Select Year" or not month_text or month_text == "No Data":
            self.c2_student_combo.setEnabled(False)
            return

        db_path = os.path.join(self.data_path, year_text, "data.db")
        if not os.path.exists(db_path):
            return

        self.c2_student_combo.setEnabled(True)
        self.c2_student_combo.lineEdit().setPlaceholderText("🔍 Search ID...")
        self.c2_student_combo.clear()

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            student_ids = []
            
            if month_text == "All Months":
                # Logic: Fetch from total_result (Global Aggregate)
                query = "SELECT student_id FROM total_result ORDER BY CAST(student_id AS INTEGER) ASC, student_id ASC"
                cursor.execute(query)
                rows = cursor.fetchall()
                student_ids = [str(r[0]) for r in rows]
                
            else:
                # Logic: Fetch from total_month_result (Specific Month Aggregate)
                try:
                    # Parse "2025 January" -> Year: 2025, Month: 1
                    dt = datetime.strptime(month_text, "%Y %B")
                    target_year = dt.year
                    target_month = dt.month
                    
                    query = """
                        SELECT DISTINCT student_id 
                        FROM total_month_result 
                        WHERE year = ? AND month = ?
                        ORDER BY CAST(student_id AS INTEGER) ASC, student_id ASC
                    """
                    cursor.execute(query, (target_year, target_month))
                    rows = cursor.fetchall()
                    student_ids = [str(r[0]) for r in rows]
                    
                except ValueError:
                    print("Date parsing error")
            
            conn.close()
            
            if student_ids:
                self.c2_student_combo.addItems(student_ids)
                self.student_completer.setModel(QStringListModel(student_ids))
            else:
                self.c2_student_combo.addItem("No Students Found")

        except Exception as e:
            print(f"Error loading students: {e}")
            self.c2_student_combo.addItem("Error")

    # -------------------------------------------------------------------------
    # ANALYSIS EXECUTION
    # -------------------------------------------------------------------------
    def on_class_analyze(self):
        year = self.c1_year_combo.currentText()
        if year == "Select Year": 
            ModernMessageDialog("Selection Missing", "Please select a Class Year.", "warning", self).exec()
            return

        self.loading_dialog = LoadingDialog(self)
        self.loading_dialog.show()
        
        QTimer.singleShot(500, lambda: self.process_class_analyze(year))

    def process_class_analyze(self, year):
        month = self.c1_month_combo.currentText()
        analyze_type = self.c1_type_combo.currentText()
        
        self.active_dashboard = ClassAnalysisDashboard(year, month, analyze_type, self.data_path)
        self.loading_dialog.accept()
        
        self.active_dashboard.show()
        self.active_dashboard.raise_()
        self.active_dashboard.activateWindow()


    def on_student_analyze(self):
            year = self.c2_year_combo.currentText()
            # User ඇතුලත් කළ හෝ තෝරාගත් Student ID එක (හිස්තැන් ඉවත් කර)
            student_id = self.c2_student_combo.currentText().strip()
            
            # 1. Basic Validation: Year සහ ID තෝරාගෙන තිබේද?
            if year == "Select Year" or not student_id: 
                ModernMessageDialog("Selection Missing", "Please select Year and Student ID.", "warning", self).exec()
                return
                
            # 2. Check for Placeholder texts (දත්ත නැති විට පෙන්වන පාඨ)
            if student_id in ["No Students Found", "Error", "Select Year/Month first..."]:
                ModernMessageDialog("Invalid Selection", "There are no valid students to analyze.", "warning", self).exec()
                return

            # 3. *** NEW VALIDATION ***: ඇතුලත් කළ ID එක List එකේ තිබේදැයි පරීක්ෂා කිරීම
            # Combo box එකේ ඇති සියලුම items ලබා ගැනීම
            valid_ids = [self.c2_student_combo.itemText(i) for i in range(self.c2_student_combo.count())]
            
            if student_id not in valid_ids:
                # List එකේ නැති ID එකක් නම් Error එක පෙන්වා නවතින්න
                ModernMessageDialog(
                    "Invalid Student ID", 
                    f"The Student ID '{student_id}' is not found in the selected record list.\nPlease select a valid ID from the list.", 
                    "error", 
                    self
                ).exec()
                return

            # සියල්ල නිවැරදි නම් පමණක් ඉදිරියට යන්න
            self.loading_dialog = LoadingDialog(self)
            self.loading_dialog.show()
            
            QTimer.singleShot(500, lambda: self.process_student_analyze(year, student_id))


    def process_student_analyze(self, year, student_id):
            month = self.c2_month_combo.currentText()
            # පහත පේළිය අලුතින් එක් කරන ලදී
            analyze_type = self.c2_type_combo.currentText() 
            
            # analyze_type එක pass කරන්න
            self.active_dashboard = StudentAnalysisDashboard(year, month, student_id, analyze_type, self.data_path)
            self.loading_dialog.accept()
            
            self.active_dashboard.show()
            self.active_dashboard.raise_()
            self.active_dashboard.activateWindow()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AnalysisPage(os.getcwd()) 
    window.resize(1200, 800)
    window.show()
    sys.exit(app.exec())
