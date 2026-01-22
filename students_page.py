import os
import sqlite3
import pandas as pd
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, 
    QLineEdit, QPushButton, QTableView, QHeaderView, 
    QAbstractItemView, QFrame, QDialog, QGridLayout,
    QStyledItemDelegate, QFileDialog, QMessageBox,
    QGraphicsDropShadowEffect
)
from PySide6.QtCore import (
    Qt, QSize, QRegularExpression, Signal, 
    QAbstractTableModel, QModelIndex, QTimer
)
from PySide6.QtGui import (
    QFont, QIcon, QColor, QIntValidator, 
    QRegularExpressionValidator
)

# Import for PDF export
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("PDF export not available. Install reportlab: pip install reportlab")

# --- Theme Colors & Fonts ---
COLOR_PRIMARY_BG = "#f8fafc"
COLOR_DIALOG_BG = "#f1f5f9"
COLOR_HEADER_START = "#1e1b4b"     
COLOR_HEADER_MID = "#312e81"       
COLOR_HEADER_END = "#4c1d95" 
COLOR_ACCENT_BLUE = "#3b82f6"
COLOR_ACCENT_GREEN = "#10b981"
COLOR_ACCENT_RED = "#ef4444"
COLOR_TEXT_MAIN = "#0f172a"
COLOR_TEXT_MUTED = "#64748b"
FONT_FAMILY = "Segoe UI"

# Table UI Colors (LaTeX Style)
TABLE_HEADER_BG = "#1E3A5F"          # Navy Blue for headers
TABLE_HEADER_TEXT = "#FFFFFF"        # White text for headers
TABLE_ROW_EVEN = "#FFFFFF"           # White for even rows
TABLE_ROW_ODD = "#F2F2F2"            # Light Gray for odd rows (zebra stripe)
TABLE_GRID_COLOR = "#CCCCCC"         # Light Gray for grid lines
TABLE_TEXT_COLOR = "#333333"         # Dark Gray for text
TABLE_SELECTION_BG = "#1E3A5F"       # Navy Blue for selection
TABLE_SELECTION_TEXT = "#FFFFFF"     # white for selected text

# PDF Colors (same as table for consistency)
PDF_TITLE_COLOR = "#1E3A5F"          # Navy Blue for titles
PDF_HEADER_BG = "#1E3A5F"            # Navy Blue for headers
PDF_HEADER_TEXT = "#FFFFFF"          # White text for headers
PDF_ROW_EVEN = "#FFFFFF"             # White for even rows
PDF_ROW_ODD = "#F2F2F2"              # Light Gray for odd rows (zebra stripe)
PDF_GRID_COLOR = "#CCCCCC"           # Soft gray for grid
PDF_TEXT_COLOR = "#333333"           # Dark gray for text
PDF_FOOTER_COLOR = "#666666"         # Medium gray for footer

def create_student_table_if_not_exists(db_path):
    """Create student_details table if it doesn't exist"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='student_details'")
        if not cursor.fetchone():
            # Create student_details table with student_id as INTEGER PRIMARY KEY
            cursor.execute('''
                CREATE TABLE student_details (
                    student_id INTEGER PRIMARY KEY NOT NULL,
                    name TEXT NOT NULL,
                    school TEXT NOT NULL,
                    phone TEXT
                )
            ''')
            conn.commit()
            print(f"Created student_details table in {db_path}")
        else:
            # Check if table has old structure and update if needed
            cursor.execute("PRAGMA table_info(student_details)")
            columns_info = cursor.fetchall()
            columns = [col[1] for col in columns_info]
            
            # Check if we need to update the table structure
            needs_update = False
            column_types = {col[1]: col[2] for col in columns_info}
            
            # 1. Check if student_no column exists and rename it to student_id
            if 'student_no' in columns and 'student_id' not in columns:
                if column_types.get('student_no') == 'TEXT':
                    cursor.execute('''
                        CREATE TABLE student_details_temp (
                            student_id INTEGER PRIMARY KEY NOT NULL,
                            name TEXT NOT NULL,
                            school TEXT NOT NULL,
                            phone TEXT
                        )
                    ''')
                    
                    cursor.execute('''
                        INSERT INTO student_details_temp (student_id, name, school, phone)
                        SELECT 
                            CAST(student_no AS INTEGER) as student_id,
                            name,
                            COALESCE(school, '') as school,
                            phone
                        FROM student_details
                        WHERE student_no GLOB '[0-9]*'
                    ''')
                    
                    cursor.execute('DROP TABLE student_details')
                    cursor.execute('ALTER TABLE student_details_temp RENAME TO student_details')
                    needs_update = True
                    print(f"Converted student_no to INTEGER student_id in {db_path}")
                else:
                    cursor.execute('ALTER TABLE student_details RENAME COLUMN student_no TO student_id')
                    conn.commit()
                    needs_update = True
            
            # 2. Check if unwanted columns (year, drop_count, leave_date) exist and remove them
            cursor.execute("PRAGMA table_info(student_details)")
            columns_info = cursor.fetchall()
            current_columns = [col[1] for col in columns_info]
            
            unwanted_columns = ['year', 'drop_count', 'leave_date']
            has_unwanted = any(col in current_columns for col in unwanted_columns)
            
            if has_unwanted:
                cursor.execute('''
                    CREATE TABLE student_details_new (
                        student_id INTEGER PRIMARY KEY NOT NULL,
                        name TEXT NOT NULL,
                        school TEXT NOT NULL,
                        phone TEXT
                    )
                ''')
                
                cursor.execute('''
                    INSERT INTO student_details_new (student_id, name, school, phone)
                    SELECT 
                        student_id,
                        name,
                        COALESCE(school, '') as school,
                        phone
                    FROM student_details
                ''')
                
                cursor.execute('DROP TABLE student_details')
                cursor.execute('ALTER TABLE student_details_new RENAME TO student_details')
                needs_update = True
                print(f"Removed deprecated columns from student_details in {db_path}")
            
            if needs_update:
                conn.commit()
        
        conn.close()
        return True
    except Exception as e:
        print(f"Error creating/updating table: {e}")
        return False

# --- Custom Item Delegate for Alignment ---
class AlignDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.displayAlignment = Qt.AlignLeft | Qt.AlignVCenter
        option.textElideMode = Qt.ElideRight

# --- Student Table Model ---
class StudentTableModel(QAbstractTableModel):
    def __init__(self, data_path, year_folder, parent=None):
        super().__init__(parent)
        self.data_path = data_path
        self.year_folder = year_folder
        self.headers = ["Student ID", "Student Name", "School", "Phone Number"]
        self.student_data = []
        self.load_data()
    
    def load_data(self):
        self.beginResetModel()
        self.student_data = []
        
        if not self.year_folder or self.year_folder in ["No folders available", "Error loading folders"]:
            self.endResetModel()
            return
        
        try:
            db_path = os.path.join(self.data_path, self.year_folder, "data.db")
            if not os.path.exists(db_path):
                self.endResetModel()
                return
            
            if not create_student_table_if_not_exists(db_path):
                self.endResetModel()
                return
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT student_id, name, school, phone FROM student_details ORDER BY student_id")
            self.student_data = cursor.fetchall()
            conn.close()
        except Exception as e:
            print(f"Error loading data: {e}")
            self.student_data = []
        
        self.endResetModel()
    
    def rowCount(self, parent=QModelIndex()):
        return len(self.student_data)
    
    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)
    
    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        
        if role == Qt.DisplayRole:
            row = index.row()
            col = index.column()
            if row < len(self.student_data) and col < len(self.student_data[row]):
                return str(self.student_data[row][col])
        
        elif role == Qt.TextAlignmentRole:
            return Qt.AlignLeft | Qt.AlignVCenter
        
        elif role == Qt.BackgroundRole:
            if index.row() % 2 == 0:
                return QColor(TABLE_ROW_EVEN)
            else:
                return QColor(TABLE_ROW_ODD)
        
        elif role == Qt.ForegroundRole:
            return QColor(TABLE_TEXT_COLOR)
        
        return None
    
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if section < len(self.headers):
                return self.headers[section]
        
        if orientation == Qt.Horizontal and role == Qt.BackgroundRole:
            return QColor(TABLE_HEADER_BG)
        
        if orientation == Qt.Horizontal and role == Qt.ForegroundRole:
            return QColor(TABLE_HEADER_TEXT)
        
        if orientation == Qt.Horizontal and role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
        
        return None
    
    def flags(self, index):
        if not index.isValid():
            return Qt.NoItemFlags
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable
    

    def add_student(self, student_data):
        try:
            db_path = os.path.join(self.data_path, self.year_folder, "data.db")
            if not create_student_table_if_not_exists(db_path):
                return False
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT student_id FROM student_details WHERE student_id = ?", (int(student_data[0]),))
            if cursor.fetchone():
                conn.close()
                return False
            
            # 1. Insert into student_details
            cursor.execute("""
                INSERT INTO student_details (student_id, name, school, phone)
                VALUES (?, ?, ?, ?)
            """, student_data)
            
            # --- START UPDATE: Attendance Logic ---
            student_id_str = str(student_data[0])
            
            # Ensure attendance table exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS attendance (
                    student_id TEXT PRIMARY KEY,
                    drop_count INTEGER DEFAULT 0
                )
            """)

            # Check if student exists in total_result (meaning they have faced an exam)
            # We use try-except because total_result might not exist in a new DB
            in_total_result = False
            try:
                cursor.execute("SELECT 1 FROM total_result WHERE student_id = ?", (student_id_str,))
                if cursor.fetchone():
                    in_total_result = True
            except sqlite3.OperationalError:
                pass # total_result table doesn't exist yet, so student is definitely not in it

            # If NOT in total_result, add to attendance with drop_count = 0
            if not in_total_result:
                cursor.execute("""
                    INSERT OR IGNORE INTO attendance (student_id, drop_count) 
                    VALUES (?, 0)
                """, (student_id_str,))
            # --- END UPDATE ---

            conn.commit()
            conn.close()
            self.load_data()
            return True
        except Exception as e:
            print(f"Error adding student: {e}")
            return False
    
    def update_student(self, old_id, new_data):
        try:
            db_path = os.path.join(self.data_path, self.year_folder, "data.db")
            if not create_student_table_if_not_exists(db_path):
                return False
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            if int(new_data[0]) != int(old_id):
                cursor.execute("SELECT student_id FROM student_details WHERE student_id = ?", (int(new_data[0]),))
                if cursor.fetchone():
                    conn.close()
                    return False
            
            # 1. Update student_details
            cursor.execute("""
                UPDATE student_details 
                SET student_id = ?, name = ?, school = ?, phone = ?
                WHERE student_id = ?
            """, (*new_data, int(old_id)))
            
            # --- START UPDATE: Attendance Logic for Edit ---
            # If the student ID changed, we treat the new ID as a potential new entry for attendance
            student_id_str = str(new_data[0])

            # Ensure attendance table exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS attendance (
                    student_id TEXT PRIMARY KEY,
                    drop_count INTEGER DEFAULT 0
                )
            """)

            # Check if NEW student_id exists in total_result
            in_total_result = False
            try:
                cursor.execute("SELECT 1 FROM total_result WHERE student_id = ?", (student_id_str,))
                if cursor.fetchone():
                    in_total_result = True
            except sqlite3.OperationalError:
                pass 

            # If NOT in total_result, add to attendance
            if not in_total_result:
                cursor.execute("""
                    INSERT OR IGNORE INTO attendance (student_id, drop_count) 
                    VALUES (?, 0)
                """, (student_id_str,))
            
            # Optional: Remove old ID from attendance if ID changed? 
            # Given the prompt's strict instruction, we only focus on Adding the new one.
            # --- END UPDATE ---

            conn.commit()
            conn.close()
            self.load_data()
            return True
        except Exception as e:
            print(f"Error updating student: {e}")
            return False
    
    def delete_student(self, student_id):
        try:
            db_path = os.path.join(self.data_path, self.year_folder, "data.db")
            if not create_student_table_if_not_exists(db_path):
                return False
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM student_details WHERE student_id = ?", (int(student_id),))
            conn.commit()
            conn.close()
            self.load_data()
            return True
        except Exception as e:
            print(f"Error deleting student: {e}")
            return False
    
    def search_students(self, search_text):
        if not search_text:
            self.load_data()
            return
        
        self.beginResetModel()
        try:
            db_path = os.path.join(self.data_path, self.year_folder, "data.db")
            if not create_student_table_if_not_exists(db_path):
                self.endResetModel()
                return
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            search_term = f"%{search_text}%"
            cursor.execute("""
                SELECT student_id, name, school, phone 
                FROM student_details 
                WHERE CAST(student_id AS TEXT) LIKE ? OR name LIKE ? OR school LIKE ? OR phone LIKE ?
                ORDER BY student_id
            """, (search_term, search_term, search_term, search_term))
            
            self.student_data = cursor.fetchall()
            conn.close()
        except Exception as e:
            print(f"Error searching: {e}")
            self.student_data = []
        self.endResetModel()
    
    def get_student_at_row(self, row):
        if 0 <= row < len(self.student_data):
            return self.student_data[row]
        return None
    
    def get_all_data(self):
        return self.student_data
    
    def get_headers(self):
        return self.headers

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
            btn_del = self.add_button("Delete", COLOR_ACCENT_RED, self.accept, is_primary=True)
            btn_del.setFocus()
        elif mode == "error":
             self.add_button("Close", COLOR_ACCENT_RED, self.reject, is_primary=True)
        else:
            self.add_button("OK", color, self.accept, is_primary=True)

# --- Main Students Page ---
class StudentsPage(QWidget):
    folder_list_updated = Signal(list)
    
    def __init__(self, data_path, dashboard_page=None):
        super().__init__()
        self.data_path = data_path
        self.dashboard_page = dashboard_page
        self.model = None
        self.table_view = None
        self.initUI()
        self.load_year_options()

    def initUI(self):
        self.setObjectName("StudentsPage")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        self.control_bar = self.create_control_bar()
        main_layout.addWidget(self.control_bar)

        self.table = self.create_table_view()
        main_layout.addWidget(self.table)

        self.apply_styles()

    def create_control_bar(self):
        container = QFrame()
        container.setObjectName("ControlBar")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        lbl_year = QLabel("A/L Year :")
        lbl_year.setStyleSheet(f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}'; font-size: 14px;")
        layout.addWidget(lbl_year)

        self.year_combo = QComboBox()
        self.year_combo.setPlaceholderText("Select Academic Year")
        self.year_combo.setFixedWidth(120)
        self.year_combo.currentTextChanged.connect(self.on_year_changed)
        layout.addWidget(self.year_combo)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search across all columns...")
        self.search_input.setFixedWidth(320)
        self.search_input.textChanged.connect(self.search_students)
        layout.addWidget(self.search_input)

        layout.addStretch()

        self.btn_add = QPushButton("+ Add Student")
        self.btn_add.setObjectName("btnAdd")
        self.btn_add.setCursor(Qt.PointingHandCursor)
        self.btn_add.clicked.connect(self.add_student)

        self.btn_edit = QPushButton("Edit")
        self.btn_edit.setObjectName("btnEdit")
        self.btn_edit.setCursor(Qt.PointingHandCursor)
        self.btn_edit.clicked.connect(self.edit_student)

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setObjectName("btnDelete")
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.clicked.connect(self.delete_student)

        self.btn_export = QPushButton("Export Data")
        self.btn_export.setObjectName("btnExport")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.clicked.connect(self.open_export_dialog)

        layout.addWidget(self.btn_add)
        layout.addWidget(self.btn_edit)
        layout.addWidget(self.btn_delete)
        layout.addSpacing(10)
        layout.addWidget(self.btn_export)

        return container

    def create_table_view(self):
        table_view = QTableView()
        self.table_view = table_view
        table_view.setSelectionBehavior(QAbstractItemView.SelectRows)
        table_view.setSelectionMode(QAbstractItemView.SingleSelection)
        table_view.setAlternatingRowColors(True)
        table_view.verticalHeader().setVisible(False)
        table_view.setShowGrid(True)
        table_view.setGridStyle(Qt.SolidLine)
        table_view.setSortingEnabled(True)
        table_view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table_view.setWordWrap(False)
        table_view.setItemDelegate(AlignDelegate())
        
        header = table_view.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(True)
        header.setSectionsMovable(False)
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setMinimumSectionSize(80)
        table_view.verticalHeader().setDefaultSectionSize(30)
        return table_view

    def adjust_column_widths(self):
        if not self.model or not self.table_view:
            return
        self.table_view.resizeColumnsToContents()
        total_width = self.table_view.viewport().width() - 20
        col_widths = [total_width * 0.15, total_width * 0.35, total_width * 0.35, total_width * 0.15]
        for col in range(self.model.columnCount()):
            self.table_view.setColumnWidth(col, int(col_widths[col]))

    def apply_styles(self):
        self.setStyleSheet(f"""
            QWidget {{ 
                font-family: '{FONT_FAMILY}', sans-serif; 
                font-size: 14px; 
                background-color: {COLOR_PRIMARY_BG}; 
                color: {COLOR_TEXT_MAIN}; 
            }}
            QComboBox, QLineEdit {{ 
                background-color: #FFFFFF; 
                border: 1px solid #D1D5DB; 
                border-radius: 6px; 
                padding: 6px 12px; 
                min-height: 24px; 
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
            }}
            QPushButton#btnAdd {{ background-color: #D81B60; }}
            QPushButton#btnEdit {{ background-color: {COLOR_ACCENT_BLUE}; }}
            QPushButton#btnDelete {{ background-color: #D32F2F; }}
            QPushButton#btnExport {{ background-color: #2E7D32; }}
            QTableView {{ 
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
                padding: 10px 12px; 
                border: none;
                border-right: 1px solid {TABLE_HEADER_BG};
                text-align: center;
                font-size: 11pt;
            }}
            QHeaderView::section:last {{ border-right: none; }}
            QTableView::item {{ 
                border-right: 1px solid {TABLE_GRID_COLOR};
                border-bottom: 1px solid {TABLE_GRID_COLOR};
                padding: 6px 10px;
                font-size: 11pt;
                color: {TABLE_TEXT_COLOR};
            }}
            QTableView::item:selected {{ 
                background-color: {TABLE_SELECTION_BG}; 
                color: {TABLE_SELECTION_TEXT}; 
                border-right: 1px solid {TABLE_GRID_COLOR};
                border-bottom: 1px solid {TABLE_GRID_COLOR};
                font-weight: 500;
            }}
            QTableView::item:last {{ border-right: none; }}
            QTableView QTableCornerButton::section {{
                background-color: {TABLE_HEADER_BG};
                border: 1px solid {TABLE_HEADER_BG};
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
            QScrollBar::handle:vertical:hover {{ background-color: #a8a8a8; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        """)

    def load_year_options(self):
        self.year_combo.clear()
        try:
            if self.dashboard_page:
                folders = self.dashboard_page.get_folder_list()
            else:
                items = os.listdir(self.data_path)
                folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
            
            if folders:
                self.year_combo.addItems(folders)
                self.year_combo.setCurrentText(folders[0])
                self.on_year_changed(folders[0])
            else:
                self.year_combo.addItem("No folders available")
        except Exception as e:
            print(f"Error loading year options: {e}")
            self.year_combo.addItem("Error loading folders")

    def on_year_changed(self, year):
        if year and year not in ["No folders available", "Error loading folders"]:
            if not self.model:
                self.model = StudentTableModel(self.data_path, year, self)
                self.table.setModel(self.model)
            else:
                self.model.year_folder = year
                self.model.load_data()
            QTimer.singleShot(100, self.adjust_column_widths)
            self.search_input.clear()
        else:
            if self.model:
                self.model.student_data = []
                self.model.beginResetModel()
                self.model.endResetModel()

    def search_students(self, text):
        if self.model and self.year_combo.currentText() not in ["No folders available", "Error loading folders"]:
            self.model.search_students(text)

    def add_student(self):
        current_year = self.year_combo.currentText()
        if not current_year or current_year in ["No folders available", "Error loading folders"]:
            self.show_custom_message("Error", "Please select a valid A/L Year first.", "error")
            return
        
        dialog = StudentFormDialog("Add New Student", self)
        if dialog.exec():
            data = dialog.get_data()
            if self.model.add_student(data):
                self.show_custom_message("Success", "Student record added successfully.", "success")
            else:
                self.show_custom_message("Error", "Failed to save student. Student ID might already exist.", "error")

    def edit_student(self):
        if not self.model or self.model.rowCount() == 0:
            self.show_custom_message("Action Required", "No student data available.", "error")
            return
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            self.show_custom_message("Action Required", "Please select a student record to edit.", "error")
            return
        row_idx = selected_rows[0].row()
        current_data = self.model.get_student_at_row(row_idx)
        if not current_data:
            return
        dialog = StudentFormDialog("Edit Student Record", self, 
                                  student_id=str(current_data[0]),
                                  name=current_data[1], 
                                  school=current_data[2], 
                                  phone=current_data[3])
        if dialog.exec():
            new_data = dialog.get_data()
            if self.model.update_student(current_data[0], new_data):
                self.show_custom_message("Success", "Student record updated successfully.", "success")
            else:
                self.show_custom_message("Error", "Failed to update student. Student ID might already exist.", "error")

    def delete_student(self):
        if not self.model or self.model.rowCount() == 0:
            self.show_custom_message("Action Required", "No student data available.", "error")
            return
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            self.show_custom_message("Action Required", "Please select a student record to delete.", "error")
            return
        row_idx = selected_rows[0].row()
        student_data = self.model.get_student_at_row(row_idx)
        if not student_data:
            return
        student_id = student_data[0]
        dlg = ModernMessageDialog("Delete Record", f"Are you sure you want to permanently delete student {student_id}?", "question", self)
        if dlg.exec() == QDialog.Accepted:
            if self.model.delete_student(student_id):
                self.show_custom_message("Deleted", "Student record has been permanently deleted.", "success")
            else:
                self.show_custom_message("Error", "Failed to delete student.", "error")

    def open_export_dialog(self):
        if not self.model or self.model.rowCount() == 0:
            self.show_custom_message("Action Required", "No student data available to export.", "error")
            return
        dialog = ExportDialog(self)
        if dialog.exec():
            export_format = dialog.get_selected_format()
            if export_format == "excel":
                self.export_to_excel()
            elif export_format == "pdf":
                self.export_to_pdf()

    def show_custom_message(self, title, text, mode):
        dlg = ModernMessageDialog(title, text, mode, self)
        dlg.exec()

    def export_to_excel(self):
        if not self.model: return
        try:
            headers = self.model.get_headers()
            data = self.model.get_all_data()
            if not data: return
            current_year = self.year_combo.currentText()
            default_name = f"students_{current_year}.xlsx"
            file_path, _ = QFileDialog.getSaveFileName(self, "Export to Excel", default_name, "Excel Files (*.xlsx);;All Files (*)")
            if not file_path: return
            if not file_path.lower().endswith('.xlsx'): file_path += '.xlsx'
            df = pd.DataFrame(data, columns=headers)
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Students', index=False)
                worksheet = writer.sheets['Students']
                for i, col in enumerate(df.columns):
                    column_width = max(df[col].astype(str).map(len).max(), len(col)) + 2
                    worksheet.column_dimensions[chr(65 + i)].width = min(column_width, 50)
            self.show_custom_message("Success", f"Data exported successfully to:\n{file_path}", "success")
        except Exception as e:
            self.show_custom_message("Error", f"Failed to export to Excel:\n{str(e)}", "error")

    def export_to_pdf(self):
        if not PDF_AVAILABLE:
            self.show_custom_message("Error", "PDF export requires reportlab library.", "error")
            return
        if not self.model: return
        try:
            headers = self.model.get_headers()
            data = self.model.get_all_data()
            if not data: return
            current_year = self.year_combo.currentText()
            clean_year = "".join(c for c in current_year if c.isalnum() or c in (' ', '-', '_')).replace(' ', '_')
            default_name = f"Student_Registry_{clean_year}.pdf"
            file_path, _ = QFileDialog.getSaveFileName(self, "Export to PDF", default_name, "PDF Files (*.pdf);;All Files (*)")
            if not file_path: return
            if not file_path.lower().endswith('.pdf'): file_path += '.pdf'
            
            page_width, page_height = A4
            margin = 0.5 * inch
            doc = SimpleDocTemplate(file_path, pagesize=A4, rightMargin=margin, leftMargin=margin, topMargin=0.8 * inch, bottomMargin=0.6 * inch, title=f"Student Registry - {current_year}")
            
            col_widths = [90, 171.6, 171.6, 90]
            table_data = [headers]
            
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
            
            for row in data:
                wrapped_row = []
                wrapped_row.append(str(row[0]) if row[0] is not None else "")
                wrapped_row.append(wrap_text(str(row[1]) if row[1] is not None else "", col_widths[1]))
                wrapped_row.append(wrap_text(str(row[2]) if row[2] is not None else "", col_widths[2]))
                wrapped_row.append(str(row[3]) if row[3] is not None else "")
                table_data.append(wrapped_row)
            
            row_heights = [24]
            for row in table_data[1:]:
                max_lines = 1
                for cell in row:
                    if cell and '\n' in str(cell): max_lines = max(max_lines, str(cell).count('\n') + 1)
                h = 18 + (max_lines - 1) * 12
                if max_lines > 1: h += 4
                row_heights.append(h)
            
            table = Table(table_data, colWidths=col_widths, rowHeights=row_heights, repeatRows=1)
            style = TableStyle([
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
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),
                ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ('ALIGN', (3, 1), (3, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor(PDF_GRID_COLOR)),
                ('LINEBELOW', (0, 0), (-1, 0), 1.5, colors.HexColor(PDF_HEADER_BG)),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor(PDF_ROW_EVEN), colors.HexColor(PDF_ROW_ODD)]),
            ])
            table.setStyle(style)
            
            elements = []
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle('ReportTitle', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor(PDF_TITLE_COLOR), spaceAfter=6, alignment=0, fontName='Helvetica-Bold')
            subtitle_style = ParagraphStyle('ReportSubtitle', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor(PDF_TEXT_COLOR), spaceAfter=16, alignment=0)
            
            from datetime import datetime
            gen_date = datetime.now().strftime('%Y-%m-%d')
            gen_time = datetime.now().strftime('%H:%M')
            
            elements.append(Paragraph("STUDENT REGISTRY", title_style))
            elements.append(Paragraph(f"Academic Year: {current_year} | Generated: {gen_date} {gen_time} | Total Students: {len(data)}", subtitle_style))
            elements.append(table)
            elements.append(Spacer(1, 0.3*inch))
            
            def add_footer(canvas, doc):
                canvas.saveState()
                canvas.setFont('Helvetica', 8)
                canvas.setFillColor(colors.HexColor(PDF_FOOTER_COLOR))
                page_num = canvas.getPageNumber()
                canvas.drawString(margin, 0.4*inch, f"{gen_date} {gen_time}")
                canvas.drawCentredString(page_width / 2, 0.4*inch, "Generated by GIMI Pro System")
                canvas.drawRightString(page_width - margin, 0.4*inch, f"Page {page_num}")
                canvas.setStrokeColor(colors.HexColor(PDF_GRID_COLOR))
                canvas.setLineWidth(0.5)
                canvas.line(margin, 0.5*inch, page_width - margin, 0.5*inch)
                canvas.restoreState()
            
            doc.build(elements, onFirstPage=add_footer, onLaterPages=add_footer)
            self.show_custom_message("Success", f"Professional PDF exported successfully to:\n{file_path}", "success")
        except Exception as e:
            self.show_custom_message("Error", f"Failed to export to PDF:\n{str(e)}", "error")

# --- Student Form Dialog ---
class StudentFormDialog(QDialog):
    def __init__(self, title, parent=None, student_id="", name="", school="", phone=""):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(650)
        
        self.year = parent.year_combo.currentText() if parent and parent.year_combo else ""
        
        # Inputs
        self.id_input = QLineEdit(student_id)
        self.id_input.setPlaceholderText("Enter student ID (numbers only)")
        
        # Allow empty strings for navigation, restrict to numbers
        id_regex = QRegularExpression("^[0-9]*$")
        self.id_input.setValidator(QRegularExpressionValidator(id_regex))

        self.name_input = QLineEdit(name)
        self.name_input.setPlaceholderText("e.g. Gimhan Kaushalya")
        self.name_input.textChanged.connect(self.format_name)

        self.school_input = QLineEdit(school)
        self.school_input.setPlaceholderText("e.g. Jinarathana Maha Vidyalaya")
        self.school_input.textChanged.connect(self.format_school)

        self.year_label = QLabel(self.year)
        self.year_label.setStyleSheet(f"""
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            padding: 10px;
            font-size: 10pt;
            font-family: '{FONT_FAMILY}';
            background-color: #f1f5f9;
            color: {COLOR_TEXT_MAIN};
        """)

        self.phone_input = QLineEdit(phone)
        self.phone_input.setPlaceholderText("10 digits (Optional)")
        self.phone_input.setMaxLength(10)
        
        # Allow empty strings for navigation, restrict to numbers
        phone_regex = QRegularExpression("^[0-9]*$")
        self.phone_input.setValidator(QRegularExpressionValidator(phone_regex))
        
        self.setup_ui(title)
        
        # --- Keyboard Navigation Setup (Enter Key) ---
        # Order: ID -> Name -> Phone -> School -> Save Button
        self.id_input.returnPressed.connect(lambda: self.name_input.setFocus())
        self.name_input.returnPressed.connect(lambda: self.phone_input.setFocus())
        self.phone_input.returnPressed.connect(lambda: self.school_input.setFocus())
        self.school_input.returnPressed.connect(self.validate_and_accept)

    def setup_ui(self, title_text):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        self.container = QFrame()
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 8)
        self.container.setGraphicsEffect(shadow)
        self.container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_DIALOG_BG}; 
                border: 0.3px solid #cbd5e1;
                border-radius: 16px;
            }}
        """)
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # Header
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
        container_layout.addWidget(header)

        # Body
        self.body_frame = QFrame()
        self.body_frame.setStyleSheet("border: none; background: transparent;")
        grid = QGridLayout(self.body_frame)
        grid.setContentsMargins(30, 25, 30, 25)
        grid.setSpacing(20)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)

        input_style = f"""
            QLineEdit {{
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 10px;
                font-size: 10pt;
                font-family: '{FONT_FAMILY}';
                background-color: #ffffff;
                color: {COLOR_TEXT_MAIN};
            }}
            QLineEdit:focus {{
                border: 2px solid {COLOR_ACCENT_BLUE};
                background-color: #f8fafc;
            }}
        """
        self.id_input.setStyleSheet(input_style)
        self.name_input.setStyleSheet(input_style)
        self.school_input.setStyleSheet(input_style)
        self.phone_input.setStyleSheet(input_style)

        # --- Adjusted Layout for Navigation Order ---
        # Row 0: ID (Left), Name (Right)
        grid.addWidget(self.create_field_widget("Student ID", self.id_input), 0, 0)
        grid.addWidget(self.create_field_widget("Student Name", self.name_input), 0, 1)
        
        # Row 1: Phone (Left), School (Right)
        # Swapped positions to match: Phone (Left) / School (Right)
        grid.addWidget(self.create_field_widget("Phone Number", self.phone_input), 1, 0)
        grid.addWidget(self.create_field_widget("School", self.school_input), 1, 1)
        
        grid.addWidget(self.create_field_widget("Year", self.year_label), 2, 0)

        container_layout.addWidget(self.body_frame)

        # Footer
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
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_cancel.setAutoDefault(False)
        btn_cancel.setDefault(False)
        btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: white; color: {COLOR_TEXT_MAIN};
                border: 1px solid #cbd5e1; padding: 10px 24px;
                border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                min-width: 90px;
            }}
            QPushButton:hover {{ background-color: #f8fafc; }}
        """)

        self.save_btn = QPushButton("Save Record")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self.validate_and_accept)
        self.save_btn.setAutoDefault(False)
        self.save_btn.setDefault(False)
        self.save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_BLUE}; color: white;
                border: none; padding: 10px 32px;
                border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                min-width: 110px;
            }}
            QPushButton:hover {{ background-color: #2563EB; }}
            QPushButton:pressed {{ background-color: #1e40af; }}
        """)

        self.footer_layout.addWidget(btn_cancel)
        self.footer_layout.addWidget(self.save_btn)
        
        container_layout.addWidget(self.footer_frame)
        layout.addWidget(self.container)
        self.id_input.setFocus()

    def create_field_widget(self, label_text, input_widget):
        wrapper = QWidget()
        vbox = QVBoxLayout(wrapper)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(6)
        lbl = QLabel(label_text)
        lbl.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 600; font-family: '{FONT_FAMILY}'; font-size: 13px; border: none;")
        vbox.addWidget(lbl)
        vbox.addWidget(input_widget)
        return wrapper

    def format_name(self):
        text = self.name_input.text()
        formatted = text.title()
        if text != formatted:
            cursor_pos = self.name_input.cursorPosition()
            self.name_input.setText(formatted)
            self.name_input.setCursorPosition(cursor_pos)

    def format_school(self):
        text = self.school_input.text()
        formatted = text.title()
        if text != formatted:
            cursor_pos = self.school_input.cursorPosition()
            self.school_input.setText(formatted)
            self.school_input.setCursorPosition(cursor_pos)

    def validate_and_accept(self):
            errors = []
            
            # --- Student ID Validation Updated ---
            id_text = self.id_input.text()
            
            if not id_text:
                errors.append("Student ID is required")
            elif not id_text.isdigit():
                errors.append("Student ID must contain only numbers")
            elif id_text.startswith("0"): # මෙම කොටස අලුතින් එකතු කරන ලදි (Checks if ID starts with 0)
                errors.append("Student ID cannot start with 0")
            
            if not self.name_input.text():
                errors.append("Student Name is required")
            
            if not self.school_input.text():
                errors.append("School is required")
            
            phone = self.phone_input.text()
            if phone:
                if len(phone) != 10:
                    errors.append("Phone number must be exactly 10 digits")
                elif not phone.isdigit():
                    errors.append("Phone number must contain only numbers")
            
            if errors:
                error_message = "\n".join(errors)
                ModernMessageDialog("Validation Error", error_message, "error", self).exec()
                
                # Focus Logic Updated
                if not id_text or not id_text.isdigit() or id_text.startswith("0"):
                    self.id_input.setFocus()
                    self.id_input.selectAll()
                elif not self.name_input.text():
                    self.name_input.setFocus()
                    self.name_input.selectAll()
                elif not self.school_input.text():
                    self.school_input.setFocus()
                    self.school_input.selectAll()
                elif phone and (len(phone) != 10 or not phone.isdigit()):
                    self.phone_input.setFocus()
                    self.phone_input.selectAll()
                return
            
            self.accept()
            
    def get_data(self):
        return (
            int(self.id_input.text()),
            self.name_input.text(), 
            self.school_input.text(),
            self.phone_input.text()
        )

# --- Export Dialog ---
class ExportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_format = None
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(380)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        container = QFrame()
        shadow = QGraphicsDropShadowEffect(container)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 8)
        container.setGraphicsEffect(shadow)
        container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_DIALOG_BG}; 
                border: 0.3px solid #cbd5e1;
                border-radius: 16px;
            }}
        """)
        container_layout = QVBoxLayout(container)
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
        title = QLabel("Export Data")
        title.setStyleSheet(f"font-size: 14pt; font-weight: 700; color: white; font-family: '{FONT_FAMILY}'; border: none;")
        header_layout.addWidget(title)
        subtitle = QLabel("Choose Export Format")
        subtitle.setStyleSheet(f"font-size: 10pt; color: #e2e8f0; font-family: '{FONT_FAMILY}'; border: none;")
        header_layout.addWidget(subtitle)
        container_layout.addWidget(header)

        body_frame = QFrame()
        body_frame.setStyleSheet("border: none; background: transparent;")
        body_layout = QVBoxLayout(body_frame)
        body_layout.setContentsMargins(30, 25, 30, 25)
        body_layout.setSpacing(15)
        
        btn_excel = QPushButton("📊 Excel Workbook (.xlsx)")
        btn_excel.setMinimumHeight(48)
        btn_excel.setCursor(Qt.PointingHandCursor)
        btn_excel.setStyleSheet(f"""
            QPushButton {{
                background-color: #2E7D32; 
                color: white; 
                border-radius: 6px; 
                font-weight: bold;
                font-size: 12pt;
                border: none;
                text-align: left;
                padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: #1B5E20; }}
        """)
        btn_excel.clicked.connect(lambda: self.select_format("excel"))
        
        if PDF_AVAILABLE:
            btn_pdf = QPushButton("📄 PDF Document (.pdf)")
            btn_pdf.setMinimumHeight(48)
            btn_pdf.setCursor(Qt.PointingHandCursor)
            btn_pdf.setStyleSheet(f"""
                QPushButton {{
                    background-color: #D32F2F; 
                    color: white; 
                    border-radius: 6px; 
                    font-weight: bold;
                    font-size: 12pt;
                    border: none;
                    text-align: left;
                    padding-left: 20px;
                }}
                QPushButton:hover {{ background-color: #B71C1C; }}
            """)
            btn_pdf.clicked.connect(lambda: self.select_format("pdf"))
            body_layout.addWidget(btn_pdf)
        else:
            pdf_label = QLabel("📄 PDF export requires reportlab library")
            pdf_label.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 10pt; font-style: italic;")
            pdf_label.setAlignment(Qt.AlignCenter)
            body_layout.addWidget(pdf_label)
        
        body_layout.addWidget(btn_excel)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setMinimumHeight(40)
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent; 
                color: #78909C; 
                font-weight: 600;
                font-size: 11pt;
                border: none;
                text-decoration: underline;
            }}
            QPushButton:hover {{ color: #37474F; }}
        """)
        btn_cancel.clicked.connect(self.reject)
        
        body_layout.addWidget(btn_cancel)
        container_layout.addWidget(body_frame)
        layout.addWidget(container)

    def select_format(self, format_type):
        self.selected_format = format_type
        self.accept()

    def get_selected_format(self):
        return self.selected_format
