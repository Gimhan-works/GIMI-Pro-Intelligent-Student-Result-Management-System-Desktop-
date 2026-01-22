from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton, QFrame, 
                             QHBoxLayout, QAbstractItemView, QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
import os
from database_manager import DatabaseManager

class SystemAlertDialog(QDialog):
    def __init__(self, folder_path, parent=None):
        super().__init__(parent)
        self.folder_path = folder_path
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(650, 500) # Slightly increased width for 4 columns
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.container = QFrame()
        self.container.setStyleSheet("""
            QFrame {
                background-color: #f1f5f9; 
                border: 0.3px solid #cbd5e1;
                border-radius: 16px;
            }
        """)
        
        # Shadow effect
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 8)
        self.container.setGraphicsEffect(shadow)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # Header (Red for Alert)
        header = QFrame()
        header.setStyleSheet("""
            background-color: #dc2626;
            border-top-left-radius: 15px;
            border-top-right-radius: 15px;
            border-bottom: 1px solid #b91c1c;
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(25, 20, 25, 20)
        
        t_lbl = QLabel("⚠️ System Alert: High Absenteeism")
        t_lbl.setStyleSheet("font-size: 14pt; font-weight: 700; color: #ffffff; font-family: 'Segoe UI'; border: none; background: transparent;")
        header_layout.addWidget(t_lbl)
        
        desc_lbl = QLabel("The students listed below have not answered several consecutive papers.\nPlease pay attention to this matter.")
        desc_lbl.setStyleSheet("font-size: 10pt; color: #fecaca; font-family: 'Segoe UI'; margin-top: 5px; border: none; background: transparent;")
        header_layout.addWidget(desc_lbl)
        
        container_layout.addWidget(header)

        # Body
        self.body_frame = QFrame()
        self.body_frame.setStyleSheet("border: none; background: transparent;")
        self.body_layout = QVBoxLayout(self.body_frame)
        self.body_layout.setContentsMargins(20, 20, 20, 20)

        # Table
        self.table = QTableWidget()
        # --- Column Count set to 4 ---
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Student ID", "Student Name", "Class Year", "Absent Count"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(True) 
        
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                gridline-color: #e2e8f0;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-family: 'Segoe UI';
                font-size: 10pt;
                outline: none;
            }
            QTableWidget::item:focus {
                border: none;
                outline: none;
            }
            QHeaderView::section {
                background-color: #334155; 
                color: white;
                padding: 12px;
                border: none;
                border-right: 1px solid #475569;
                font-weight: 600;
                font-family: 'Segoe UI';
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f1f5f9;
                color: #0f172a;
            }
            QTableWidget::item:selected {
                background-color: #e0e7ff; 
                color: #312e81;
                border: none;
            }
        """)
        self.body_layout.addWidget(self.table)
        container_layout.addWidget(self.body_frame)

        # Footer
        footer = QFrame()
        footer.setStyleSheet("border-top: 1px solid #e2e8f0; background-color: #f8fafc; border-bottom-left-radius: 15px; border-bottom-right-radius: 15px;")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 15, 20, 15)
        footer_layout.addStretch()
        
        btn_ok = QPushButton("Understand")
        btn_ok.setCursor(Qt.PointingHandCursor)
        btn_ok.setStyleSheet("""
            QPushButton {
                background-color: #dc2626; color: white;
                border: none; padding: 10px 32px;
                border-radius: 6px; font-family: 'Segoe UI'; font-weight: 600;
                min-width: 100px;
            }
            QPushButton:hover { background-color: #b91c1c; }
        """)
        btn_ok.clicked.connect(self.accept)
        footer_layout.addWidget(btn_ok)
        
        container_layout.addWidget(footer)
        layout.addWidget(self.container)

    def load_data(self):
        all_dropout_rows = []
        target_folders = []

        # Determine target folders
        direct_db_path = os.path.join(self.folder_path, "data.db")
        if os.path.exists(direct_db_path):
            target_folders.append(self.folder_path)
        else:
            try:
                if os.path.exists(self.folder_path):
                    target_folders = [f.path for f in os.scandir(self.folder_path) if f.is_dir()]
            except Exception as e:
                print(f"Error scanning directory: {e}")

        # Fetch data
        for year_folder in target_folders:
            db_path = os.path.join(year_folder, "data.db")
            if not os.path.exists(db_path):
                continue
            
            try:
                year_name = os.path.basename(year_folder) # Get folder name as Class Year
                db = DatabaseManager(year_folder)
                rows = db.get_dropout_students(threshold=15)
                
                # Append rows with year info
                for row in rows:
                    sid, name, school, count = row
                    # Storing: (ID, Name, Year, Count) - discarding school
                    all_dropout_rows.append((sid, name, year_name, count))
            except Exception as e:
                print(f"Error reading database for {year_folder}: {e}")

        # Sort by absent count (descending)
        all_dropout_rows.sort(key=lambda x: x[3], reverse=True)

        if not all_dropout_rows:
            return

        self.table.setRowCount(len(all_dropout_rows))
        for i, (sid, name, year, count) in enumerate(all_dropout_rows):
            
            # 1. ID (Column 0)
            item_id = QTableWidgetItem(str(sid))
            item_id.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(i, 0, item_id)
            
            # 2. Name (Column 1)
            self.table.setItem(i, 1, QTableWidgetItem(str(name)))
            
            # 3. Class Year (Column 2) - New Column
            year_item = QTableWidgetItem(str(year))
            year_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(i, 2, year_item)
            
            # 4. Absent Count (Column 3)
            count_item = QTableWidgetItem(str(count))
            count_item.setTextAlignment(Qt.AlignCenter)
            count_item.setForeground(QColor("#dc2626")) 
            count_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.table.setItem(i, 3, count_item)
            
    @staticmethod
    def check_and_show(folder_path, parent=None):
        has_dropouts = False
        target_folders = []

        try:
            if not os.path.exists(folder_path):
                return

            if os.path.exists(os.path.join(folder_path, "data.db")):
                target_folders.append(folder_path)
            else:
                target_folders = [f.path for f in os.scandir(folder_path) if f.is_dir()]
            
            for year_folder in target_folders:
                db_path = os.path.join(year_folder, "data.db")
                if not os.path.exists(db_path):
                    continue
                
                try:
                    db = DatabaseManager(year_folder)
                    rows = db.get_dropout_students(threshold=15)
                    if rows:
                        has_dropouts = True
                        break
                except:
                    continue
                    
        except Exception as e:
            print(f"Error in check_and_show: {e}")
            return

        if has_dropouts:
            dlg = SystemAlertDialog(folder_path, parent)
            dlg.exec()
