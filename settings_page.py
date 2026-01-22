import os
import json
import sqlite3
import pandas as pd
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox, QLineEdit, 
    QPushButton, QFrame, QDialog, QFileDialog, QHBoxLayout,
    QGraphicsDropShadowEffect, QScrollArea
)
from PySide6.QtCore import Qt, QRegularExpression
from PySide6.QtGui import QColor, QFont, QRegularExpressionValidator

# Import DatabaseManager to rebuild charts/ranks
from database_manager import DatabaseManager 

# --- Constants & Styles ---
CONFIG_FILENAME = "settings_config.json"
ADMIN_PASS = "Gimipro@192gimhan"

# Colors
COLOR_PRIMARY = "#003366"
COLOR_DANGER = "#dc2626"
COLOR_SUCCESS = "#16a34a"
COLOR_WARNING = "#f59e0b"
COLOR_TEXT_MAIN = "#0f172a"
COLOR_TEXT_MUTED = "#64748b"
COLOR_DIALOG_BG = "#f1f5f9"
COLOR_HEADER_START = "#1e1b4b"
COLOR_HEADER_MID = "#312e81"

FONT_FAMILY = "Segoe UI"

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
        icon_char = "ℹ️"; color = "#3b82f6"
        if mode == "error": icon_char, color = "⚠️", COLOR_DANGER
        elif mode == "success": icon_char, color = "✅", COLOR_SUCCESS
        elif mode == "question": icon_char, color = "🗑️", COLOR_DANGER
        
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
            btn_del = self.add_button("Confirm", color, self.accept, is_primary=True)
            btn_del.setFocus()
        elif mode == "error":
             self.add_button("Close", color, self.reject, is_primary=True)
        else:
            self.add_button("OK", color, self.accept, is_primary=True)

# --- Settings Page ---
class SettingsPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        
        self.config_path = os.path.join(self.data_path, CONFIG_FILENAME)
        
        self.config = self.load_config()
        self.initUI()
        self.load_year_options()
        self.apply_saved_settings()

    def showEvent(self, event):
        super().showEvent(event)
        self.load_year_options()
        self.apply_saved_settings()

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Scroll Area Setup
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; } QWidget { background: transparent; }")
        
        content_widget = QWidget()
        self.content_layout = QVBoxLayout(content_widget)
        self.content_layout.setSpacing(25)
        self.content_layout.setAlignment(Qt.AlignTop)

        # --- SECTIONS ---
        self.setup_section_1()
        self.setup_section_2()
        self.setup_section_3()
        self.setup_section_4()
        self.section4_container.setVisible(False) 

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

    def show_message(self, title, msg, mode="info"): 
        ModernMessageDialog(title, msg, mode, self).exec()

    def get_input_style(self):
        return f"""
            QLineEdit, QComboBox {{
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 8px;
                font-family: '{FONT_FAMILY}';
                font-size: 10pt;
                background: white;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid {COLOR_PRIMARY};
            }}
        """

    def create_section_container(self, title):
        container = QFrame()
        container.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border-radius: 10px;
                border: 1px solid #e2e8f0;
            }}
        """)
        shadow = QGraphicsDropShadowEffect(container)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 20))
        shadow.setOffset(0, 4)
        container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font-size: 12pt; font-weight: bold; color: {COLOR_PRIMARY}; border: none;")
        layout.addWidget(title_lbl)
        
        return container, layout

    # -------------------------------------------------------------------------
    # SECTION 1: Permanent Student Delete
    # -------------------------------------------------------------------------
    def setup_section_1(self):
        container, layout = self.create_section_container("Permanent Student Delete")
        
        input_layout = QHBoxLayout()
        
        vbox1 = QVBoxLayout()
        lbl1 = QLabel("Class Year :") 
        lbl1.setStyleSheet("border: none; color: #475569; font-weight: 600;")
        self.sec1_year_combo = QComboBox() 
        self.sec1_year_combo.setStyleSheet(self.get_input_style())
        vbox1.addWidget(lbl1)
        vbox1.addWidget(self.sec1_year_combo)
        
        vbox2 = QVBoxLayout()
        lbl2 = QLabel("Select Student ID :") 
        lbl2.setStyleSheet("border: none; color: #475569; font-weight: 600;")
        self.sec1_id_input = QLineEdit() 
        self.sec1_id_input.setPlaceholderText("Enter ID (e.g. 1001)")
        self.sec1_id_input.setStyleSheet(self.get_input_style())
        
        reg_ex = QRegularExpression("^[1-9][0-9]*$")
        validator = QRegularExpressionValidator(reg_ex, self.sec1_id_input)
        self.sec1_id_input.setValidator(validator)
        
        vbox2.addWidget(lbl2)
        vbox2.addWidget(self.sec1_id_input)
        
        input_layout.addLayout(vbox1)
        input_layout.addLayout(vbox2)
        layout.addLayout(input_layout)

        btn_delete = QPushButton("Delete Student Permanently") 
        btn_delete.setCursor(Qt.PointingHandCursor)
        btn_delete.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_DANGER}; color: white;
                border-radius: 6px; padding: 10px; font-weight: bold;
                border: none;
            }}
            QPushButton:hover {{ background-color: #b91c1c; }}
        """)
        btn_delete.clicked.connect(self.handle_manual_delete)
        layout.addWidget(btn_delete)

        self.content_layout.addWidget(container)

    def handle_manual_delete(self):
        year = self.sec1_year_combo.currentText()
        student_id = self.sec1_id_input.text()

        if not year or not student_id:
            self.show_message("Input Error", "Please select a year and enter a valid Student ID.", "error")
            return

        dlg = ModernMessageDialog(
            "Confirm Delete", 
            f"Are you sure you want to permanently delete Student ID {student_id} from {year}?\nThis action cannot be undone.",
            "question", self
        )
        
        if dlg.exec() == QDialog.Accepted:
            success = self.delete_student_data(year, student_id) 
            if success:
                self.show_message("Success", f"Student {student_id} deleted successfully.", "success")
                self.sec1_id_input.clear()
            else:
                self.show_message("Error", "Failed to delete student. Check if the ID exists.", "error")

    # -------------------------------------------------------------------------
    # SECTION 2: Student Auto Delete
    # -------------------------------------------------------------------------
    def setup_section_2(self):
        container, layout = self.create_section_container("Student Auto Delete")
        
        lbl = QLabel("Number of Papers Absent (Threshold) :") 
        lbl.setStyleSheet("border: none; color: #475569; font-weight: 600;")
        layout.addWidget(lbl)

        input_row = QHBoxLayout()
        self.sec2_count_input = QLineEdit() 
        self.sec2_count_input.setPlaceholderText("Count")
        self.sec2_count_input.setStyleSheet(self.get_input_style())
        
        reg_ex = QRegularExpression("^[1-9][0-9]*$")
        validator = QRegularExpressionValidator(reg_ex, self.sec2_count_input)
        self.sec2_count_input.setValidator(validator)
        input_row.addWidget(self.sec2_count_input)
        
        layout.addLayout(input_row)

        btn_row = QHBoxLayout()
        self.btn_enable = QPushButton("Enable & Run") 
        self.btn_enable.setCursor(Qt.PointingHandCursor)
        self.btn_enable.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_PRIMARY}; color: white;
                border-radius: 6px; padding: 10px; font-weight: bold; border: none;
            }}
            QPushButton:hover {{ background-color: #1e40af; }}
        """)
        self.btn_enable.clicked.connect(self.handle_auto_delete_enable)

        self.btn_disable = QPushButton("Disable") 
        self.btn_disable.setCursor(Qt.PointingHandCursor)
        self.btn_disable.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_WARNING}; color: white;
                border-radius: 6px; padding: 10px; font-weight: bold; border: none;
            }}
            QPushButton:hover {{ background-color: #d97706; }}
        """)
        self.btn_disable.clicked.connect(self.handle_auto_delete_disable)

        btn_row.addWidget(self.btn_enable)
        btn_row.addWidget(self.btn_disable)
        layout.addLayout(btn_row)
        
        self.sec2_status_lbl = QLabel("Status: Disabled")
        self.sec2_status_lbl.setStyleSheet("color: #64748b; font-size: 10pt; font-weight: bold; border: none;")
        layout.addWidget(self.sec2_status_lbl)

        self.content_layout.addWidget(container)

    def handle_auto_delete_enable(self):
        count_text = self.sec2_count_input.text()
        if not count_text:
            self.show_message("Input Error", "Please enter a valid number for absent papers.", "error")
            return

        self.config["auto_delete_enabled"] = True
        self.config["absent_count"] = count_text
        self.save_config()
        self.update_sec2_ui_state()

        deleted_count = self.run_auto_delete_logic(int(count_text))
        self.show_message("Auto Delete", f"Auto delete enabled.\n{deleted_count} students found and deleted across all years.", "success")

    def handle_auto_delete_disable(self):
        self.config["auto_delete_enabled"] = False
        self.save_config()
        self.update_sec2_ui_state()
        self.show_message("Status", "Auto delete disabled.", "info")

    def run_auto_delete_logic(self, threshold):
        total_deleted = 0
        folders = self.get_available_years()
        
        for year in folders:
            db_path = os.path.join(self.data_path, year, "data.db")
            if not os.path.exists(db_path): continue
            
            # Use DatabaseManager logic where possible or direct check
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='attendance'")
                if not cursor.fetchone():
                    conn.close(); continue

                cursor.execute("SELECT student_id FROM attendance WHERE drop_count >= ?", (threshold,))
                students_to_delete = cursor.fetchall()
                conn.close()

                for student_tuple in students_to_delete:
                    sid = str(student_tuple[0])
                    if self.delete_student_data(year, sid):
                        total_deleted += 1
            except Exception as e: print(f"Error in auto delete for {year}: {e}")
        return total_deleted

    # -------------------------------------------------------------------------
    # SECTION 3: Admin Access
    # -------------------------------------------------------------------------
    def setup_section_3(self):
        container, layout = self.create_section_container("Admin Access")
        
        lbl = QLabel("Password :")
        lbl.setStyleSheet("border: none; color: #475569; font-weight: 600;")
        layout.addWidget(lbl)

        self.sec3_pass_input = QLineEdit()
        self.sec3_pass_input.setPlaceholderText("Enter Admin Password")
        self.sec3_pass_input.setEchoMode(QLineEdit.Password)
        self.sec3_pass_input.setStyleSheet(self.get_input_style())
        layout.addWidget(self.sec3_pass_input)

        btn_submit = QPushButton("Submit")
        btn_submit.setCursor(Qt.PointingHandCursor)
        btn_submit.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_PRIMARY}; color: white;
                border-radius: 6px; padding: 10px; font-weight: bold; border: none;
            }}
            QPushButton:hover {{ background-color: #1e40af; }}
        """)
        btn_submit.clicked.connect(self.check_password)
        layout.addWidget(btn_submit)

        self.content_layout.addWidget(container)

    def check_password(self):
        password = self.sec3_pass_input.text()
        if password == ADMIN_PASS:
            self.section4_container.setVisible(True)
            self.show_message("Access Granted", "Admin Verified. Bulk update section is now visible.", "success")
        else:
            self.section4_container.setVisible(False)
            self.show_message("Access Denied", "Incorrect Password.", "error")

    # -------------------------------------------------------------------------
    # SECTION 4: Bulk Update (Excel)
    # -------------------------------------------------------------------------
    def setup_section_4(self):
        self.section4_container, layout = self.create_section_container("Add Student Details (Bulk)")
        
        form_layout = QHBoxLayout()

        vbox1 = QVBoxLayout()
        lbl1 = QLabel("Class Year :")
        lbl1.setStyleSheet("border: none; color: #475569; font-weight: 600;")
        self.sec4_year_combo = QComboBox()
        self.sec4_year_combo.setStyleSheet(self.get_input_style())
        vbox1.addWidget(lbl1)
        vbox1.addWidget(self.sec4_year_combo)
        
        form_layout.addLayout(vbox1)
        layout.addLayout(form_layout)

        btn_browse = QPushButton("Browse Excel File")
        btn_browse.setCursor(Qt.PointingHandCursor)
        btn_browse.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_SUCCESS}; color: white;
                border-radius: 6px; padding: 10px; font-weight: bold; border: none;
            }}
            QPushButton:hover {{ background-color: #15803d; }}
        """)
        btn_browse.clicked.connect(self.handle_excel_upload)
        layout.addWidget(btn_browse)

        note = QLabel("Required Columns: student_id, name, school, phone")
        note.setStyleSheet("color: #64748b; font-size: 9pt; font-style: italic; border: none;")
        layout.addWidget(note)

        self.content_layout.addWidget(self.section4_container)

    def handle_excel_upload(self):
            year = self.sec4_year_combo.currentText()
            if not year:
                self.show_message("Error", "Please select a Class Year.", "error")
                return

            file_path, _ = QFileDialog.getOpenFileName(self, "Select Excel File", "", "Excel Files (*.xlsx *.xls)")
            if not file_path:
                return

            try:
                df = pd.read_excel(file_path)
                df = df.fillna("") 
                
                if 'phone' in df.columns:
                    df['phone'] = df['phone'].astype(str).replace("nan", "")
                    df['phone'] = df['phone'].apply(lambda x: x.split('.')[0] if '.' in x else x)

                required_cols = {'student_id', 'name', 'school', 'phone'}
                if not required_cols.issubset(df.columns):
                    self.show_message("Invalid Format", f"Excel must contain exactly these columns:\n{', '.join(required_cols)}", "error")
                    return

                db_path = os.path.join(self.data_path, year, "data.db")
                # Ensure folder exists
                if not os.path.exists(os.path.dirname(db_path)):
                    os.makedirs(os.path.dirname(db_path))

                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS student_details (
                        student_id INTEGER PRIMARY KEY,
                        name TEXT,
                        school TEXT,
                        phone TEXT
                    )
                ''')

                # --- START UPDATE: Ensure attendance table exists ---
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS attendance (
                        student_id TEXT PRIMARY KEY,
                        drop_count INTEGER DEFAULT 0
                    )
                """)
                # --- END UPDATE ---

                count = 0
                for _, row in df.iterrows():
                    try:
                        # 1. Insert into student_details
                        cursor.execute("""
                            INSERT OR REPLACE INTO student_details (student_id, name, school, phone)
                            VALUES (?, ?, ?, ?)
                        """, (row['student_id'], row['name'], row['school'], row['phone']))
                        
                        # --- START UPDATE: Attendance Logic ---
                        student_id_str = str(row['student_id'])
                        
                        # Check if student exists in total_result
                        in_total_result = False
                        try:
                            cursor.execute("SELECT 1 FROM total_result WHERE student_id = ?", (student_id_str,))
                            if cursor.fetchone():
                                in_total_result = True
                        except sqlite3.OperationalError:
                            pass # Table doesn't exist yet

                        # If NOT in total_result, add to attendance with drop_count = 0
                        if not in_total_result:
                            cursor.execute("""
                                INSERT OR IGNORE INTO attendance (student_id, drop_count) 
                                VALUES (?, 0)
                            """, (student_id_str,))
                        # --- END UPDATE ---

                        count += 1
                    except Exception as e:
                        print(f"Skipped row: {e}")
                
                conn.commit()
                conn.close()
                
                self.show_message("Success", f"Successfully updated details for {count} students.", "success")

            except Exception as e:
                self.show_message("Error", f"Failed to process file:\n{str(e)}", "error")

    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------
    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"auto_delete_enabled": False, "absent_count": ""}

    def save_config(self):
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f)

    def apply_saved_settings(self):
        count = self.config.get("absent_count", "")
        self.sec2_count_input.setText(count)
        self.update_sec2_ui_state()

    def update_sec2_ui_state(self):
        enabled = self.config.get("auto_delete_enabled", False)
        if enabled:
            self.sec2_status_lbl.setText("Status: Enabled (Active)")
            self.sec2_status_lbl.setStyleSheet(f"color: {COLOR_SUCCESS}; font-size: 10pt; font-weight: bold; border: none;")
            self.sec2_count_input.setEnabled(False) 
        else:
            self.sec2_status_lbl.setText("Status: Disabled")
            self.sec2_status_lbl.setStyleSheet("color: #64748b; font-size: 10pt; font-weight: bold; border: none;")
            self.sec2_count_input.setEnabled(True)

    def load_year_options(self):
        folders = self.get_available_years()
        self.sec1_year_combo.clear()
        self.sec1_year_combo.addItems(folders)
        self.sec4_year_combo.clear()
        self.sec4_year_combo.addItems(folders)

    def get_available_years(self):
        if not os.path.exists(self.data_path):
            return []
        items = os.listdir(self.data_path)
        return sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])

    def delete_student_data(self, year, student_id):
        """
        Deletes a student from all main tables AND recalculates result tables.
        This ensures student_chart and rankings are updated.
        """
        folder_path = os.path.join(self.data_path, year)
        db_path = os.path.join(folder_path, "data.db")
        
        if not os.path.exists(db_path):
            return False
            
        try:
            # 1. Delete row data from Source of Truth tables
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # List of tables to delete specific rows from
            # Note: total_result etc will be rebuilt by recalculate_all, but deleting here is safe
            tables = [
                "student_details", 
                "attendance", 
                "paper_results" 
            ]
            
            for table in tables:
                try: cursor.execute(f"DELETE FROM {table} WHERE student_id = ?", (student_id,))
                except: pass
            
            conn.commit()
            conn.close()

            # 2. Rebuild Aggregate Tables (student_chart, total_result, ranks)
            # This fixes the "student_chart column not deleting" issue
            db_manager = DatabaseManager(folder_path)
            db_manager.recalculate_all()
            
            return True
        except Exception as e:
            print(f"Delete Error: {e}")
            return False
