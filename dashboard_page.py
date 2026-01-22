from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QFrame, QPushButton, QGridLayout, QScrollArea,
                             QMessageBox, QDialog, QFormLayout, QLineEdit, 
                             QComboBox, QDateEdit, QFileDialog, QGraphicsDropShadowEffect,
                             QSpacerItem, QSizePolicy, QCalendarWidget,
                             QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView)
from PySide6.QtCore import Qt, QDate, Signal, QSize, QRegularExpression
from PySide6.QtGui import QColor, QFont, QPixmap, QCursor
import os
import sys
import shutil
import sqlite3
from upload_manager import UploadManager
from database_manager import DatabaseManager

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Theme Colors & Fonts ---
COLOR_PRIMARY_BG = "#f8fafc"       
COLOR_DIALOG_BG = "#f1f5f9"        
COLOR_HEADER_START = "#1e1b4b"     
COLOR_HEADER_MID = "#312e81"       
COLOR_HEADER_END = "#4c1d95"       
COLOR_ACCENT_BLUE = "#3b82f6"      
COLOR_ACCENT_GREEN = "#10b981"     
COLOR_ACCENT_RED = "#ef4444"       
COLOR_ACCENT_ORANGE = "#f59e0b"    
COLOR_ACCENT_PURPLE = "#8b5cf6"    
COLOR_TEXT_MAIN = "#0f172a"        
COLOR_TEXT_MUTED = "#64748b"       

FONT_FAMILY = "Segoe UI"

# --- Stylesheets ---
STYLE_DASHBOARD_BG = f"background-color: {COLOR_PRIMARY_BG};"

STYLE_ACTION_BTN = """
    QPushButton {{
        background-color: {color};
        color: white;
        border: none;
        padding: 10px 24px;
        border-radius: 8px;
        font-family: '{font}';
        font-weight: 600;
        font-size: 10pt;
        min-width: 100px;
    }}
    QPushButton:hover {{
        background-color: {hover_color};
        margin-top: -2px;
    }}
    QPushButton:pressed {{
        background-color: {pressed_color};
        margin-top: 0px;
    }}
    QPushButton:focus {{
        outline: none;
        border: none;
    }}
"""

STYLE_INPUT = f"""
    QLineEdit, QComboBox, QDateEdit {{
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 10px;
        font-size: 10pt;
        font-family: '{FONT_FAMILY}';
        background-color: #ffffff;
        color: {COLOR_TEXT_MAIN};
    }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus {{
        border: 1px solid {COLOR_ACCENT_BLUE}; /* Subtle border change only */
        background-color: #ffffff;
        outline: none;
    }}
    QComboBox::drop-down {{ border: none; }}
"""

STYLE_CALENDAR = """
    QCalendarWidget {
        background-color: #f1f5f9;  
        border: 1px solid #cbd5e1;
        border-radius: 10px;
    }
    QCalendarWidget QWidget#qt_calendar_navigationbar {
        background-color: #1e40af;  
        border-top-left-radius: 9px;
        border-top-right-radius: 9px;
        border-bottom: 1px solid #1e3a8a;
    }
    QCalendarWidget QToolButton {
        color: white;  
        font-size: 13px;
        font-weight: bold;
        background: transparent;
        margin: 6px;
        padding: 4px 8px;
        border-radius: 6px;
    }
    QCalendarWidget QToolButton:hover {
        background-color: rgba(255, 255, 255, 0.2); 
    }
    QCalendarWidget QMenu {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
    }
    QCalendarWidget QAbstractItemView {
        background-color: #f1f5f9;  
        selection-background-color: #2563eb;
        selection-color: white;
        font-size: 12px;
        outline: none;
    }
    QCalendarWidget QAbstractItemView:hover {
        background-color: #e2e8f0;
    }
    QDateEdit::down-arrow {{
        image: none;
        width: 0;
        height: 0;
        border-left: 6px solid transparent;
        border-right: 6px solid transparent;
        border-top: 7px solid #374151;   
    }}
    QDateEdit::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 28px;
        border-left: 1px solid #d1d5db;
        border-top-right-radius: 8px;
        border-bottom-right-radius: 8px;
        background-color: #e5e7eb;
    }}
    QDateEdit::drop-down:hover {{
        background-color: #dbeafe;
    }}
"""

STYLE_SCROLLBAR = """
    QScrollBar:vertical {
        border: none;
        background: #f1f5f9;
        width: 10px;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical {
        background: #cbd5e1;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
"""

STYLE_TABLE = f"""
    QTableWidget {{
        background-color: white;
        gridline-color: #e2e8f0;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        font-family: '{FONT_FAMILY}';
        font-size: 10pt;
        outline: none; /* Remove focus border */
    }}
    QTableWidget::item:focus {{
        border: none;
        outline: none;
    }}
    QHeaderView::section {{
        background-color: #334155; 
        color: white;
        padding: 12px;
        border: none;
        border-right: 1px solid #475569;
        font-weight: 600;
        font-family: '{FONT_FAMILY}';
    }}
    QTableWidget::item {{
        padding: 8px;
        border-bottom: 1px solid #f1f5f9;
        color: {COLOR_TEXT_MAIN};
    }}
    QTableWidget::item:selected {{
        background-color: #e0e7ff; 
        color: {COLOR_HEADER_MID};
        border: none;
    }}
"""

def add_shadow(widget, blur=30, opacity=40, y_offset=8):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setColor(QColor(0, 0, 0, opacity))
    shadow.setOffset(0, y_offset)
    widget.setGraphicsEffect(shadow)

# --- Custom Dialogs ---

class BaseModernDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(450)

    def setup_ui(self, title_text, subtitle_text=""):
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
            border-left: none;
            border-right: none;
            border-top: none;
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
            border-left: none;
            border-right: none;
            border-bottom: none;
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
            
        bg_color = color
        hover_color = QColor(color).lighter(110).name()
        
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
                    background-color: {bg_color}; color: white;
                    border: none; padding: 10px 32px;
                    border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                    min-width: 110px;
                }}
                QPushButton:hover {{ background-color: {hover_color}; }}
            """
        btn.setStyleSheet(style)
        btn.clicked.connect(slot)
        self.footer_layout.addWidget(btn)
        return btn

class StatDetailDialog(BaseModernDialog):
    """Dialog to show year-wise breakdown of stats"""
    def __init__(self, title, metric_name, data_list, parent=None):
        super().__init__(parent)
        self.setup_ui(title, f"Breakdown by Academic Year")
        self.setFixedWidth(500)
        
        # Table Setup
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Academic Year", metric_name])
        self.table.setStyleSheet(STYLE_TABLE)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
        # Populate Data
        self.table.setRowCount(len(data_list))
        total_val = 0
        
        for i, (year, val) in enumerate(data_list):
            item_year = QTableWidgetItem(str(year))
            item_year.setTextAlignment(Qt.AlignCenter)
            
            item_val = QTableWidgetItem(f"{val:,}")
            item_val.setTextAlignment(Qt.AlignCenter)
            
            self.table.setItem(i, 0, item_year)
            self.table.setItem(i, 1, item_val)
            total_val += val
            
        self.body_layout.addWidget(self.table)
        
        # Total Label
        total_lbl = QLabel(f"Total Count: {total_val:,}")
        total_lbl.setStyleSheet(f"font-weight: bold; font-size: 11pt; color: {COLOR_HEADER_MID}; margin-top: 5px;")
        total_lbl.setAlignment(Qt.AlignRight)
        self.body_layout.addWidget(total_lbl)
        
        self.add_button("Close", COLOR_ACCENT_BLUE, self.accept, is_primary=True)

class ModernInputDialog(BaseModernDialog):
    def __init__(self, title, label_text, default_value="", validate_folder=False, parent=None):
        super().__init__(parent)
        self.validate_folder = validate_folder
        self.value = None
        self.setup_ui(title, "Please enter the details below.")
        lbl = QLabel(label_text)
        lbl.setStyleSheet(f"color: {COLOR_TEXT_MAIN}; font-weight: 600; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        self.body_layout.addWidget(lbl)
        self.input_field = QLineEdit(default_value)
        self.input_field.setStyleSheet(STYLE_INPUT)
        self.body_layout.addWidget(self.input_field)
        self.error_lbl = QLabel("")
        self.error_lbl.setStyleSheet(f"color: {COLOR_ACCENT_RED}; font-size: 9pt; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        self.error_lbl.hide()
        self.body_layout.addWidget(self.error_lbl)
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
        confirm_text = "Create" if "Create" in title else "Save"
        color = COLOR_ACCENT_GREEN if "Create" in title else COLOR_ACCENT_BLUE
        self.add_button(confirm_text, color, self.validate_and_accept, is_primary=True)

    def validate_and_accept(self):
        text = self.input_field.text().strip()
        if self.validate_folder:
            if len(text) != 4 or not text.isdigit():
                self.error_lbl.setText("Error: Name must be exactly 4 digits.")
                self.error_lbl.show()
                return
            if text.startswith('0'):
                self.error_lbl.setText("Error: Name cannot start with 0.")
                self.error_lbl.show()
                return
        elif not text:
             self.error_lbl.setText("Error: This field cannot be empty.")
             self.error_lbl.show()
             return
        self.value = text
        self.accept()

class ModernMessageDialog(BaseModernDialog):
    def __init__(self, title, message, mode="info", parent=None, action_text=None, action_color=None):
        super().__init__(parent)
        subtitle_map = {"info": "Information", "success": "Success!", "error": "Error", "question": "Confirmation Required"}
        self.setup_ui(title, subtitle_map.get(mode, ""))
        content_box = QHBoxLayout()
        content_box.setSpacing(20)
        icon_lbl = QLabel()
        icon_char = "ℹ️"; color = COLOR_ACCENT_BLUE
        
        if mode == "error": icon_char, color = "⚠️", COLOR_ACCENT_RED
        elif mode == "success": icon_char, color = "✅", COLOR_ACCENT_GREEN
        elif mode == "question": 
            # If replacing, show a refresh icon, otherwise show delete icon
            if action_text == "Replace":
                icon_char, color = "🔄", COLOR_ACCENT_ORANGE
            else:
                icon_char, color = "🗑️", COLOR_ACCENT_RED
                
        icon_lbl.setText(icon_char)
        icon_lbl.setStyleSheet(f"font-size: 32pt; background: transparent; border: none;")
        content_box.addWidget(icon_lbl, alignment=Qt.AlignTop)
        msg_lbl = QLabel(message); msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 10pt; line-height: 1.4; font-family: '{FONT_FAMILY}'; border: none; background: transparent;")
        content_box.addWidget(msg_lbl, 1)
        self.body_layout.addLayout(content_box)
        
        if mode == "question":
            self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
            
            # Use custom text/color if provided, else default to Delete/Red
            btn_txt = action_text if action_text else "Delete"
            btn_col = action_color if action_color else COLOR_ACCENT_RED
            
            btn_action = self.add_button(btn_txt, btn_col, self.accept, is_primary=True)
            btn_action.setAutoDefault(False)
            btn_action.setDefault(False)
        else:
            self.add_button("OK", color, self.accept, is_primary=True)

class UploadFileDialog(BaseModernDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_file_path = None
        self.setup_ui("Upload Document", "Enter document details and select file.")
        self.setFixedWidth(500)
        form = QFormLayout(); form.setSpacing(15); form.setLabelAlignment(Qt.AlignLeft)
        lbl_style = f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}'; border: none; background: transparent;"
        
        self.paper_no_edit = QLineEdit(); self.paper_no_edit.setStyleSheet(STYLE_INPUT)
        l1 = QLabel("Paper No:"); l1.setStyleSheet(lbl_style); form.addRow(l1, self.paper_no_edit)
        
        self.part_combo = QComboBox(); self.part_combo.addItems(["", "Part 1", "Part 2", "Part 3"]); self.part_combo.setStyleSheet(STYLE_INPUT)
        l2 = QLabel("Part:"); l2.setStyleSheet(lbl_style); form.addRow(l2, self.part_combo)
        
        self.type_combo = QComboBox(); self.type_combo.addItems(["Mcq", "Essay", "Speed Test"]); self.type_combo.setStyleSheet(STYLE_INPUT)
        l3 = QLabel("Type:"); l3.setStyleSheet(lbl_style); form.addRow(l3, self.type_combo)
        
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setStyleSheet(STYLE_INPUT + STYLE_CALENDAR)
        l4 = QLabel("Date:"); l4.setStyleSheet(lbl_style); form.addRow(l4, self.date_edit)
        
        file_box = QHBoxLayout(); self.file_path_edit = QLineEdit(); self.file_path_edit.setReadOnly(True); self.file_path_edit.setStyleSheet(STYLE_INPUT)
        browse_btn = QPushButton("Browse"); browse_btn.setCursor(Qt.PointingHandCursor); browse_btn.setStyleSheet(f"QPushButton {{ background-color: #cbd5e1; color: {COLOR_TEXT_MAIN}; border: 1px solid #94a3b8; border-radius: 8px; padding: 10px; font-family: '{FONT_FAMILY}'; }}")
        browse_btn.clicked.connect(self.browse_file); file_box.addWidget(self.file_path_edit); file_box.addWidget(browse_btn)
        l5 = QLabel("File:"); l5.setStyleSheet(lbl_style); form.addRow(l5, file_box)
        
        self.identify_btn = QPushButton("Auto-identify")
        self.identify_btn.setCursor(Qt.PointingHandCursor)
        self.identify_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #f1f5f9;
                color: {COLOR_TEXT_MAIN};
                border: 1px solid #94a3b8;
                border-radius: 6px;
                padding: 8px 12px;
                font-family: '{FONT_FAMILY}';
                font-size: 9pt;
            }}
            QPushButton:hover {{
                background-color: #e2e8f0;
            }}
        """)
        self.identify_btn.clicked.connect(self.auto_identify_file_type)
        file_box.addWidget(self.identify_btn)
        
        self.body_layout.addLayout(form)
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
        self.add_button("Upload", COLOR_ACCENT_BLUE, self.accept, is_primary=True)
    
    def browse_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, "Select Excel File", "", "Excel Files (*.xlsx *.xls);;All Files (*)")
        if fname:
            self.selected_file_path = fname
            self.file_path_edit.setText(os.path.basename(fname))
    
    def auto_identify_file_type(self):
        if not self.selected_file_path:
            self.show_message("No File", "Please select a file first.", "error")
            return
        paper_type, message, identification_data = UploadManager.identify_paper_type(self.selected_file_path)
        if paper_type:
            index = self.type_combo.findText(paper_type)
            if index >= 0:
                self.type_combo.setCurrentIndex(index)
                sheet_name = identification_data.get('sheet_name', 'Unknown')
                self.show_message("Type Identified", f"{message}\nSheet: {sheet_name}", "success")
            else:
                self.show_message("Identification Error", f"Identified as {paper_type} but not in available types", "error")
        else:
            self.show_message("Cannot Identify", message, "error")

    def accept(self):
        paper_no = self.paper_no_edit.text().strip()
        if not paper_no:
            self.show_message("Missing Paper No", "Please enter a Paper No.", "error")
            return
        if not self.selected_file_path:
            self.show_message("Missing File", "Please select a file to upload.", "error")
            return
        paper_type = self.type_combo.currentText()
        if not paper_type:
            self.show_message("Missing Type", "Please select a paper type.", "error")
            return
        is_valid, message, validation_data = UploadManager.validate_excel_file(self.selected_file_path, paper_type)
        if not is_valid:
            self.show_message("Invalid File", message, "error")
            return
        super().accept()
    
    def show_message(self, title, message, mode="info"):
        dlg = ModernMessageDialog(title, message, mode, self)
        dlg.exec()
    
    def get_data(self):
        return {
            "paper_no": self.paper_no_edit.text(),
            "part": self.part_combo.currentText(),
            "type": self.type_combo.currentText(),
            "date": self.date_edit.date().toString("yyyy-MM-dd"),
            "file_path": self.selected_file_path
        }

class HistoryDialog(QDialog):
    def __init__(self, folder_path, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(900, 600)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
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
        t_lbl = QLabel("Upload History")
        t_lbl.setStyleSheet(f"font-size: 16pt; font-weight: 700; color: white; font-family: '{FONT_FAMILY}'; border: none;")
        header_layout.addWidget(t_lbl)
        container_layout.addWidget(header)

        self.body_frame = QFrame()
        self.body_frame.setStyleSheet("border: none; background: transparent;")
        self.body_layout = QVBoxLayout(self.body_frame)
        self.body_layout.setContentsMargins(30, 25, 30, 25)
        self.body_layout.setSpacing(15)

        action_bar = QHBoxLayout()
        action_bar.addStretch()
        self.btn_replace = QPushButton("Replace")
        self.btn_replace.setCursor(Qt.PointingHandCursor)
        self.btn_replace.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_ORANGE}; color: white;
                border: none; padding: 8px 16px; border-radius: 6px;
                font-family: '{FONT_FAMILY}'; font-weight: 600;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_ORANGE).lighter(110).name()}; }}
        """)
        self.btn_replace.clicked.connect(self.on_replace_clicked)
        
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_RED}; color: white;
                border: none; padding: 8px 16px; border-radius: 6px;
                font-family: '{FONT_FAMILY}'; font-weight: 600;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_RED).lighter(110).name()}; }}
        """)
        self.btn_delete.clicked.connect(self.on_delete_clicked)
        action_bar.addWidget(self.btn_replace)
        action_bar.addWidget(self.btn_delete)
        self.body_layout.addLayout(action_bar)

        search_layout = QHBoxLayout()
        search_lbl = QLabel("Search:")
        search_lbl.setStyleSheet(f"font-weight: 600; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}';")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search any column...")
        self.search_input.setStyleSheet(STYLE_INPUT)
        self.search_input.textChanged.connect(self.filter_table)
        search_layout.addWidget(search_lbl)
        search_layout.addWidget(self.search_input)
        self.body_layout.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Paper Name", "Paper Type", "Upload Date", "Total Questions"])
        self.table.setStyleSheet(STYLE_TABLE)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.body_layout.addWidget(self.table)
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
        close_btn = QPushButton("Close")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_BLUE}; color: white;
                border: none; padding: 10px 32px;
                border-radius: 6px; font-family: '{FONT_FAMILY}'; font-weight: 600;
                min-width: 100px;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_BLUE).lighter(110).name()}; }}
        """)
        close_btn.clicked.connect(self.accept)
        self.footer_layout.addWidget(close_btn)
        container_layout.addWidget(self.footer_frame)
        layout.addWidget(self.container)

    def load_data(self):
        db_path = os.path.join(self.folder_path, "data.db")
        if not os.path.exists(db_path):
            return
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT paper_id, paper_name, upload_date, total_questions, type_id FROM paper_meta ORDER BY upload_date DESC, paper_id DESC")
            rows = cursor.fetchall()
            conn.close()
            self.table.setRowCount(len(rows))
            type_map = {1: "MCQ", 2: "Essay", 3: "Speed Test"}
            for row_idx, row in enumerate(rows):
                p_id, p_name, date, total, type_id = row
                type_str = type_map.get(type_id, "Unknown")
                name_item = QTableWidgetItem(str(p_name))
                name_item.setData(Qt.UserRole, p_id)
                name_item.setData(Qt.UserRole + 1, type_id)
                self.table.setItem(row_idx, 0, name_item)
                self.table.setItem(row_idx, 1, QTableWidgetItem(type_str))
                self.table.setItem(row_idx, 2, QTableWidgetItem(str(date)))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(total)))
        except Exception as e:
            print(f"Error loading history: {e}")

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
            
    def get_selected_paper_info(self):
        selected_items = self.table.selectedItems()
        if not selected_items:
            return None
        row = self.table.row(selected_items[0])
        name_item = self.table.item(row, 0)
        paper_id = name_item.data(Qt.UserRole)
        type_id = name_item.data(Qt.UserRole + 1)
        paper_name = name_item.text()
        return paper_id, paper_name, type_id

    def on_delete_clicked(self):
        info = self.get_selected_paper_info()
        if not info:
            ModernMessageDialog("Selection Required", "Please select a paper to delete.", "error", self).exec()
            return
        paper_id, paper_name, _ = info
        if ModernMessageDialog("Confirm Delete", 
                             f"Are you sure you want to delete '{paper_name}'?\nThis will recalculate all student results.", 
                             "question", self).exec() == QDialog.Accepted:
            db_manager = DatabaseManager(self.folder_path)
            success, msg = db_manager.delete_paper(paper_id)
            if success:
                ModernMessageDialog("Success", msg, "success", self).exec()
                self.load_data()
            else:
                ModernMessageDialog("Error", msg, "error", self).exec()

    def on_replace_clicked(self):
            info = self.get_selected_paper_info()
            if not info:
                ModernMessageDialog("Selection Required", "Please select a paper to replace.", "error", self).exec()
                return
            paper_id, paper_name, type_id = info
            type_map_str = {1: "Mcq", 2: "Essay", 3: "Speed Test"}
            type_str = type_map_str.get(type_id, "Mcq")
            fname, _ = QFileDialog.getOpenFileName(self, f"Select Excel File for {paper_name}", "", "Excel Files (*.xlsx *.xls)")
            if not fname: return
            is_valid, msg, _ = UploadManager.validate_excel_file(fname, type_str)
            if not is_valid:
                 ModernMessageDialog("Invalid File", msg, "error", self).exec()
                 return
            result = UploadManager.process_uploaded_file(fname, type_str)
            if not result["success"]:
                ModernMessageDialog("Processing Error", result["message"], "error", self).exec()
                return
            new_records = result["records"]
            new_total_questions = result["total_questions"]
            
            # --- වෙනස් කළ කොටස (Updated Part) ---
            if ModernMessageDialog("Confirm Replace", 
                                 f"This will replace data for '{paper_name}' with the new file.\nAll results will be recalculated.", 
                                 "question", self, action_text="Replace", action_color=COLOR_ACCENT_ORANGE).exec() == QDialog.Accepted:
            # ------------------------------------
                db_manager = DatabaseManager(self.folder_path)
                success, msg = db_manager.replace_paper(paper_id, new_records, new_total_questions)
                if success:
                    ModernMessageDialog("Success", msg, "success", self).exec()
                    self.load_data()
                else:
                    ModernMessageDialog("Error", msg, "error", self).exec()

class StatCard(QFrame):
    clicked = Signal(str) # Signal emitted when card is clicked, sending title

    def __init__(self, icon, title, value, parent=None):
        super().__init__(parent)
        self.title_text = title 
        self.setFixedSize(240, 140)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(255, 255, 255, 0.12);
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 16px;
            }}
            QFrame:hover {{
                background-color: rgba(255, 255, 255, 0.22);
                border: 1px solid rgba(255, 255, 255, 0.35);
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 15, 10, 15)
        layout.setSpacing(5)
        layout.setAlignment(Qt.AlignCenter)
        icon_lbl = QLabel(icon); icon_lbl.setAlignment(Qt.AlignCenter); icon_lbl.setStyleSheet("font-size: 24pt; background: transparent; border: none;")
        self.title_lbl = QLabel(title); self.title_lbl.setAlignment(Qt.AlignCenter); self.title_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 10pt; color: rgba(255,255,255,0.8); font-weight: 500; background: transparent; border: none;")
        self.val_lbl = QLabel(value); self.val_lbl.setAlignment(Qt.AlignCenter); self.val_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 22pt; font-weight: 800; color: white; background: transparent; border: none;")
        layout.addWidget(icon_lbl); layout.addWidget(self.title_lbl); layout.addWidget(self.val_lbl)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.title_text)
        super().mousePressEvent(event)
    
    def update_value(self, new_value):
        self.val_lbl.setText(str(new_value))

class SyncOptionDialog(BaseModernDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.choice = None 
        self.setup_ui("Cloud Sync Options", "Choose an action for this folder.")
        
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(12)

        self.btn_update = QPushButton("⚡ Update Only (Fast)")
        self.btn_update.setCursor(Qt.PointingHandCursor)
        self.btn_update.setFixedHeight(45)
        self.btn_update.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_BLUE}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_BLUE).lighter(110).name()}; }}
        """)
        self.btn_update.clicked.connect(lambda: self.set_choice('update'))
        
        lbl_update = QLabel("• Uploads new/changed records. Keeps existing cloud data.")
        lbl_update.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 9pt; margin-bottom: 5px;")

        self.btn_replace = QPushButton("🧹 Full Replace (Clean)")
        self.btn_replace.setCursor(Qt.PointingHandCursor)
        self.btn_replace.setFixedHeight(45)
        self.btn_replace.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_ORANGE}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_ORANGE).lighter(110).name()}; }}
        """)
        self.btn_replace.clicked.connect(lambda: self.set_choice('replace'))

        lbl_replace = QLabel("• Deletes ALL cloud data for this year first, then uploads fresh data.")
        lbl_replace.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 9pt; margin-bottom: 5px;")

        self.btn_delete = QPushButton("✖ Cloud Delete (Remove)")
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.setFixedHeight(45)
        self.btn_delete.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_ACCENT_RED}; color: white;
                border-radius: 8px; font-weight: bold; font-size: 11pt;
                text-align: left; padding-left: 20px;
            }}
            QPushButton:hover {{ background-color: {QColor(COLOR_ACCENT_RED).lighter(110).name()}; }}
        """)
        self.btn_delete.clicked.connect(lambda: self.set_choice('delete'))

        lbl_delete = QLabel("• Permanently deletes ALL cloud data for this year. (Local data is safe)")
        lbl_delete.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 9pt;")

        btn_layout.addWidget(self.btn_update)
        btn_layout.addWidget(lbl_update)
        btn_layout.addWidget(self.btn_replace)
        btn_layout.addWidget(lbl_replace)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(lbl_delete)

        self.body_layout.addLayout(btn_layout)
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)

    def set_choice(self, choice):
        self.choice = choice
        self.accept()

class FolderItem(QFrame):
    clicked = Signal(object) 
    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.name = name
        self.setFixedSize(140, 150)
        self.setCursor(Qt.PointingHandCursor)
        self.is_selected = False
        self.setFocusPolicy(Qt.NoFocus) 
        self.default_style = f"QFrame {{ background-color: white; border: none; border-radius: 12px; }} QFrame:hover {{ background-color: #f1f5f9; }}"
        self.selected_style = f"QFrame {{ background-color: {COLOR_ACCENT_BLUE}; border: none; border-radius: 12px; }}"
        self.setStyleSheet(self.default_style)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 15, 10, 10); layout.setSpacing(5)
        self.icon_lbl = QLabel(); self.icon_lbl.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(resource_path("folder.png"))
        if not pixmap.isNull(): self.icon_lbl.setPixmap(pixmap.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else: self.icon_lbl.setText("📂"); self.icon_lbl.setStyleSheet("font-size: 42pt; background: transparent; border: none;")
        self.name_lbl = QLabel(name); self.name_lbl.setAlignment(Qt.AlignCenter); self.name_lbl.setWordWrap(True)
        self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: {COLOR_TEXT_MAIN}; background: transparent; border: none;")
        layout.addWidget(self.icon_lbl); layout.addWidget(self.name_lbl)
        
    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.setStyleSheet(self.selected_style)
            self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: white; background: transparent; border: none;")
        else:
            self.setStyleSheet(self.default_style)
            self.name_lbl.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: 11pt; font-weight: 600; color: {COLOR_TEXT_MAIN}; background: transparent; border: none;")
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton: self.clicked.emit(self)
        super().mousePressEvent(event)

# --- Dashboard Page ---

class DashboardPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.selected_folder_item = None 
        # Caches for stat details
        self.student_breakdown = []
        self.mcq_breakdown = []
        self.essay_breakdown = []
        
        if not os.path.exists(self.data_path):
            try: os.makedirs(self.data_path)
            except: pass
        self.initUI()
        self.refresh_folders()
        self.refresh_dashboard_stats()

    def showEvent(self, event):
        """Auto update stats when the page is shown"""
        super().showEvent(event)
        self.refresh_dashboard_stats()
        
    def initUI(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        self.setStyleSheet(STYLE_DASHBOARD_BG)
        
        header_widget = QWidget(); header_widget.setFixedHeight(400); header_widget.setObjectName("HeaderSection")
        header_widget.setStyleSheet(f"#HeaderSection {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {COLOR_HEADER_START}, stop:0.6 {COLOR_HEADER_MID}, stop:1 {COLOR_HEADER_END}); }}")
        header_layout = QVBoxLayout(header_widget); header_layout.setContentsMargins(40, 40, 40, 30); header_layout.setAlignment(Qt.AlignCenter) 
        title_box = QVBoxLayout(); title_box.setAlignment(Qt.AlignCenter)
        title = QLabel("Student Result Management System"); title.setFont(QFont(FONT_FAMILY, 28, QFont.Bold)); title.setStyleSheet("color: white; background: transparent;"); title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("Quickly and accurately track student and class performance with GIMI Pro."); subtitle.setFont(QFont(FONT_FAMILY, 12)); subtitle.setStyleSheet("color: rgba(255,255,255, 0.7); background: transparent; margin-top: 5px;"); subtitle.setAlignment(Qt.AlignCenter)
        title_box.addWidget(title); title_box.addWidget(subtitle); header_layout.addLayout(title_box)
        header_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        # --- STATS CARDS ---
        stats_container = QHBoxLayout(); stats_container.setAlignment(Qt.AlignCenter); stats_container.setSpacing(30)
        
        self.card_students = StatCard("👨‍🎓", "Total Students", "0")
        self.card_mcq = StatCard("📈", "Mcq Questions", "0")
        self.card_essay = StatCard("✍️", "Essay Questions", "0")
        
        self.card_students.clicked.connect(self.show_stat_details)
        self.card_mcq.clicked.connect(self.show_stat_details)
        self.card_essay.clicked.connect(self.show_stat_details)
        
        stats_container.addWidget(self.card_students)
        stats_container.addWidget(self.card_mcq)
        stats_container.addWidget(self.card_essay)
        
        header_layout.addLayout(stats_container); self.main_layout.addWidget(header_widget)
        
        content_area = QWidget(); content_layout = QVBoxLayout(content_area); content_layout.setContentsMargins(40, 30, 40, 30); content_layout.setSpacing(20)
        actions_layout = QHBoxLayout(); actions_layout.setSpacing(15)
        self.btn_create = self.create_action_btn("＋ Create Folder", COLOR_ACCENT_GREEN, True)
        self.btn_upload = self.create_action_btn("⬆ Upload File", COLOR_ACCENT_BLUE, True)
        self.btn_rename = self.create_action_btn("✏ Rename", COLOR_ACCENT_ORANGE, True)
        self.btn_delete = self.create_action_btn("🗑 Delete", COLOR_ACCENT_RED, False) 
        self.btn_history = self.create_action_btn("⏱ History", COLOR_ACCENT_PURPLE, True)
        self.btn_sync = self.create_action_btn("☁ Sync Cloud", "#6366f1", True)
               
        self.btn_create.clicked.connect(self.on_create_folder)
        self.btn_delete.clicked.connect(self.on_delete_folder)
        self.btn_rename.clicked.connect(self.on_rename_folder)
        self.btn_upload.clicked.connect(self.on_upload_file)
        self.btn_history.clicked.connect(self.on_history_clicked)
        self.btn_sync.clicked.connect(self.on_sync_clicked)
        
        actions_layout.addWidget(self.btn_create); actions_layout.addWidget(self.btn_upload)
        line = QFrame(); line.setFrameShape(QFrame.VLine); line.setStyleSheet("color: #cbd5e1;"); actions_layout.addWidget(line)
        actions_layout.addWidget(self.btn_rename); actions_layout.addWidget(self.btn_delete); actions_layout.addStretch(); actions_layout.addWidget(self.btn_history)
        actions_layout.addWidget(self.btn_sync)
        content_layout.addLayout(actions_layout)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet(STYLE_SCROLLBAR + "QScrollArea { border: none; background: transparent; }")
        self.grid_container = QWidget(); self.grid_container.setStyleSheet("background: transparent;")
        self.folder_grid = QGridLayout(self.grid_container); self.folder_grid.setSpacing(25); self.folder_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(self.grid_container); content_layout.addWidget(scroll); self.main_layout.addWidget(content_area)
        
    def create_action_btn(self, text, color_hex, allow_enter=True):
        btn = QPushButton(text); btn.setMinimumWidth(140); btn.setFixedHeight(42); btn.setCursor(Qt.PointingHandCursor)
        btn.setAutoDefault(allow_enter)
        btn.setStyleSheet(STYLE_ACTION_BTN.format(color=color_hex, hover_color=QColor(color_hex).lighter(110).name(), pressed_color=QColor(color_hex).darker(110).name(), font=FONT_FAMILY))
        add_shadow(btn, blur=10, opacity=20, y_offset=2); return btn
        
    def refresh_folders(self):
        for i in reversed(range(self.folder_grid.count())):
            w = self.folder_grid.itemAt(i).widget(); 
            if w: w.setParent(None)
        self.selected_folder_item = None 
        try:
            items = os.listdir(self.data_path)
            folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
            if not folders: self.show_empty_state()
            else:
                for index, f_name in enumerate(folders):
                    item = FolderItem(f_name); item.clicked.connect(self.on_folder_selected)
                    r, c = divmod(index, 6); self.folder_grid.addWidget(item, r, c)
        except Exception as e: print(f"Error: {e}")
        
    def show_empty_state(self):
        l = QLabel("No folders found.\nCreate a new folder to get started."); l.setAlignment(Qt.AlignCenter)
        l.setStyleSheet(f"color: {COLOR_TEXT_MUTED}; font-size: 14pt; font-family: '{FONT_FAMILY}'; margin-top: 50px;")
        self.folder_grid.addWidget(l, 0, 0, 1, 4)
        
    def on_folder_selected(self, item):
        if self.selected_folder_item: self.selected_folder_item.set_selected(False)
        self.selected_folder_item = item; self.selected_folder_item.set_selected(True)
        
    def show_message(self, title, msg, mode="info"): 
        ModernMessageDialog(title, msg, mode, self).exec()
    
    # --- STATISTICS UPDATE LOGIC ---
    def refresh_dashboard_stats(self):
        """Fetches data from all folders and updates the stat cards."""
        total_students = 0
        total_mcq = 0
        total_essay = 0
        
        self.student_breakdown = []
        self.mcq_breakdown = []
        self.essay_breakdown = []

        folders = self.get_folder_list()
        
        for folder in folders:
            db_path = os.path.join(self.data_path, folder, "data.db")
            if not os.path.exists(db_path):
                continue
                
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # 1. Count Students
                try:
                    cursor.execute("SELECT COUNT(student_id) FROM student_details")
                    s_count = cursor.fetchone()[0]
                    s_count = s_count if s_count else 0
                    if s_count > 0:
                        total_students += s_count
                        self.student_breakdown.append((folder, s_count))
                except:
                    # Table might not exist yet
                    pass

                # 2. Sum Questions (MCQ & Essay)
                try:
                    cursor.execute("SELECT SUM(mcq), SUM(essay) FROM question_meta")
                    row = cursor.fetchone()
                    
                    mcq_val = row[0] if row and row[0] else 0
                    essay_val = row[1] if row and row[1] else 0
                    
                    if mcq_val > 0:
                        total_mcq += mcq_val
                        self.mcq_breakdown.append((folder, mcq_val))
                    
                    if essay_val > 0:
                        total_essay += essay_val
                        self.essay_breakdown.append((folder, essay_val))
                        
                except:
                    # Table might not exist yet
                    pass
                
                conn.close()
            except Exception as e:
                print(f"Error reading stats for {folder}: {e}")

        # Update Labels
        self.card_students.update_value(f"{total_students:,}")
        self.card_mcq.update_value(f"{total_mcq:,}")
        self.card_essay.update_value(f"{total_essay:,}")

    def show_stat_details(self, card_title):
        """Opens detail dialog based on which card was clicked."""
        if "Students" in card_title:
            dlg = StatDetailDialog("Student Distribution", "Total Students", self.student_breakdown, self)
            dlg.exec()
        elif "Mcq" in card_title:
            dlg = StatDetailDialog("MCQ Question Distribution", "MCQ Count", self.mcq_breakdown, self)
            dlg.exec()
        elif "Essay" in card_title:
            dlg = StatDetailDialog("Essay Question Distribution", "Essay Count", self.essay_breakdown, self)
            dlg.exec()

    # --- ACTION HANDLERS ---
    def on_create_folder(self):
        dlg = ModernInputDialog("Create Folder", "Folder Name (4 Digits):", validate_folder=True, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_path = os.path.join(self.data_path, dlg.value)
            if os.path.exists(new_path): 
                self.show_message("Already Exists", "A folder with this name already exists.", "error")
            else:
                try: 
                    os.makedirs(new_path)
                    if UploadManager.create_database_in_folder(new_path):
                        self.refresh_folders()
                        self.refresh_dashboard_stats() # Update stats
                        self.show_message("Success", f"Folder '{dlg.value}' created successfully with database.", "success")
                    else:
                        shutil.rmtree(new_path)
                        self.show_message("Error", "Could not create database in folder.", "error")
                except Exception as e: 
                    self.show_message("Error", f"Could not create folder: {e}", "error")
                    if os.path.exists(new_path):
                        try: shutil.rmtree(new_path)
                        except: pass
                
    def on_delete_folder(self):
        if not self.selected_folder_item: self.show_message("Selection Required", "Please select a folder first.", "error"); return
        folder_name = self.selected_folder_item.name
        if ModernMessageDialog("Delete Folder", f"Are you sure you want to permanently delete '{folder_name}' and all its content?", "question", self).exec() == QDialog.Accepted:
            try: 
                shutil.rmtree(os.path.join(self.data_path, folder_name))
                self.refresh_folders()
                self.refresh_dashboard_stats() # Update stats
                self.show_message("Deleted", "Folder deleted successfully.", "success")
            except Exception as e: self.show_message("Error", f"Could not delete folder: {e}", "error")
            
    def on_rename_folder(self):
        if not self.selected_folder_item: self.show_message("Selection Required", "Please select a folder first.", "error"); return
        old_name = self.selected_folder_item.name
        dlg = ModernInputDialog("Rename Folder", "Enter new name:", default_value=old_name, validate_folder=True, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_name = dlg.value; 
            if new_name == old_name: return
            new_path = os.path.join(self.data_path, new_name)
            if os.path.exists(new_path): self.show_message("Already Exists", "A folder with this name already exists.", "error"); return
            try: 
                old_db_path = os.path.join(self.data_path, old_name, "data.db")
                new_db_path = os.path.join(self.data_path, new_name, "data.db")
                os.rename(os.path.join(self.data_path, old_name), new_path)
                if os.path.exists(old_db_path):
                    os.rename(old_db_path, new_db_path)
                self.refresh_folders()
                self.refresh_dashboard_stats() # Update stats
                self.show_message("Updated", "Folder renamed successfully.", "success")
            except Exception as e: self.show_message("Error", f"Could not rename folder: {e}", "error")
            
    def on_upload_file(self):
        if not self.selected_folder_item: 
            self.show_message("Selection Required", "Please select a folder to upload files.", "error")
            return
        
        dialog = UploadFileDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            folder_path = os.path.join(self.data_path, self.selected_folder_item.name)
            UploadManager.handle_upload_complete(self, folder_path, data)
            self.refresh_dashboard_stats() # Update stats after upload

    def on_sync_clicked(self):
        if not self.selected_folder_item:
            self.show_message("Selection Required", "Please select a folder to sync.", "error")
            return
        folder_name = self.selected_folder_item.name
        folder_path = os.path.join(self.data_path, folder_name)
        dlg = SyncOptionDialog(self)
        if dlg.exec() != QDialog.Accepted or not dlg.choice:
            return
        choice = dlg.choice
        from cloud_manager import CloudManager
        manager = CloudManager()
        if choice == 'delete':
            if ModernMessageDialog("Confirm Delete", 
                                 f"⚠️ Are you sure you want to delete ALL cloud data for '{folder_name}'?\nThis cannot be undone.", 
                                 "question", self).exec() == QDialog.Accepted:
                success, msg = manager.delete_class_data(folder_name)
                if success:
                    self.show_message("Deleted", msg, "success")
                else:
                    self.show_message("Error", msg, "error")
            return
        clean_first = (choice == 'replace') 
        success, msg = manager.sync_folder_data(folder_path, folder_name, clean_first=clean_first)
        if success:
            self.show_message("Sync Success", msg, "success")
        else:
            self.show_message("Sync Failed", msg, "error")

    def on_history_clicked(self):
        if not self.selected_folder_item:
            self.show_message("Selection Required", "Please select a folder to view history.", "error")
            return
        folder_path = os.path.join(self.data_path, self.selected_folder_item.name)
        dlg = HistoryDialog(folder_path, self)
        dlg.exec()
        self.refresh_dashboard_stats() # Update stats after potential deletions in history
    
    def get_folder_list(self):
        """Get list of all folder names (A/L Years)"""
        try:
            items = os.listdir(self.data_path)
            folders = sorted([d for d in items if os.path.isdir(os.path.join(self.data_path, d))])
            return folders
        except:
            return []
