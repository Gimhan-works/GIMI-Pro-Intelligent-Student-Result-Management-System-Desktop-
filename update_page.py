import os
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QApplication, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon

from version import CURRENT_VERSION

class UpdatePage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.settings_file = os.path.join(self.data_path, "settings.json")
        self.is_auto_update = True # Default state
        
        self.initUI()
        self.load_settings()

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(25)

        # --- Header ---
        header_lbl = QLabel("Update Center")
        header_lbl.setStyleSheet("font-size: 28px; font-weight: bold; color: #2c3e50; border: none;")
        main_layout.addWidget(header_lbl)

        # --- Card 1: Version Info ---
        info_card = self.create_card()
        info_layout = QHBoxLayout(info_card)
        info_layout.setContentsMargins(25, 20, 25, 20)

        v_icon = QLabel("🚀")
        v_icon.setStyleSheet("font-size: 35px; border: none; background: transparent;")
        
        v_text_layout = QVBoxLayout()
        current_v_lbl = QLabel(f"Version {CURRENT_VERSION}")
        current_v_lbl.setStyleSheet("font-size: 20px; font-weight: bold; color: #2c3e50; border: none; background: transparent;")
        
        status_lbl = QLabel("System is up to date")
        status_lbl.setStyleSheet("color: #7f8c8d; font-size: 14px; border: none; background: transparent;")
        
        v_text_layout.addWidget(current_v_lbl)
        v_text_layout.addWidget(status_lbl)

        info_layout.addWidget(v_icon)
        info_layout.addSpacing(20)
        info_layout.addLayout(v_text_layout)
        info_layout.addStretch()
        
        main_layout.addWidget(info_card)

        # --- Card 2: Settings (ON/OFF Buttons) ---
        settings_card = self.create_card()
        settings_layout = QHBoxLayout(settings_card)
        settings_layout.setContentsMargins(25, 20, 25, 20)

        sett_text_layout = QVBoxLayout()
        sett_title = QLabel("Auto Updates")
        sett_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #34495e; border: none; background: transparent;")
        
        sett_desc = QLabel("Enable or disable automatic updates on startup")
        sett_desc.setStyleSheet("color: #95a5a6; font-size: 13px; border: none; background: transparent;")
        
        sett_text_layout.addWidget(sett_title)
        sett_text_layout.addWidget(sett_desc)

        # --- Button Container ---
        btn_container = QFrame()
        btn_container.setStyleSheet("""
            QFrame {
                background-color: #ecf0f1; 
                border-radius: 8px;
                border: none;
            }
        """)
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setContentsMargins(4, 4, 4, 4)
        btn_layout.setSpacing(5)

        # ON Button
        self.btn_on = QPushButton("ON")
        self.btn_on.setCursor(Qt.PointingHandCursor)
        self.btn_on.setFixedSize(60, 32)
        self.btn_on.clicked.connect(lambda: self.change_update_state(True))

        # OFF Button
        self.btn_off = QPushButton("OFF")
        self.btn_off.setCursor(Qt.PointingHandCursor)
        self.btn_off.setFixedSize(60, 32)
        self.btn_off.clicked.connect(lambda: self.change_update_state(False))

        btn_layout.addWidget(self.btn_on)
        btn_layout.addWidget(self.btn_off)

        settings_layout.addLayout(sett_text_layout)
        settings_layout.addStretch()
        settings_layout.addWidget(btn_container)

        main_layout.addWidget(settings_card)

        # --- Other Products ---
        products_lbl = QLabel("Other Products")
        products_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50; margin-top: 20px; border: none;")
        main_layout.addWidget(products_lbl)

        # Links
        main_layout.addWidget(self.create_link_row("GIMI Result - Web App", "https://gimi-result.streamlit.app"))
        main_layout.addWidget(self.create_link_row("GIMI Hotel Test - Web APP", "https://gimi-hotel-test.vercel.app"))

        main_layout.addStretch()

    def create_card(self):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 12px;
                border: none;
            }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 15))
        shadow.setOffset(0, 4)
        card.setGraphicsEffect(shadow)
        return card

    def create_link_row(self, name, link):
        row = QFrame()
        row.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 8px;
                border: none;
            }
            QFrame:hover {
                background-color: #f0f2f5;
            }
        """)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(20, 15, 20, 15) # Spacing slightly increased

        # --- UPDATE: Name Size Increased (16px) ---
        lbl_name = QLabel(name)
        lbl_name.setStyleSheet("font-weight: bold; font-size: 16px; color: #2c3e50; border: none; background: transparent;")
        
        # --- UPDATE: Link Size Increased (14px) ---
        lbl_link = QLabel(f'<a href="{link}" style="color: #3498db; text-decoration: none;">{link}</a>')
        lbl_link.setOpenExternalLinks(True)
        lbl_link.setCursor(Qt.PointingHandCursor)
        lbl_link.setStyleSheet("font-size: 14px; font-style: italic; border: none; background: transparent;")
        
        # --- UPDATE: Copy Button is Blue ---
        btn_copy = QPushButton("Copy")
        btn_copy.setCursor(Qt.PointingHandCursor)
        btn_copy.setStyleSheet("""
            QPushButton {
                background-color: #3498db; 
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 15px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2980b9; }
        """)
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(link))

        layout.addWidget(lbl_name)
        layout.addSpacing(15)
        layout.addWidget(lbl_link, 1)
        layout.addWidget(btn_copy)
        
        return row

    def change_update_state(self, is_on):
        """Button click කරන විට ක්‍රියාත්මක වේ"""
        self.is_auto_update = is_on
        self.update_button_styles()
        self.save_settings()

    def update_button_styles(self):
        """ON සහ OFF button වල පාට වෙනස් කිරීම"""
        
        # ON Button Style (Active = Green)
        on_active = """
            QPushButton {
                background-color: #2ecc71; 
                color: white; 
                border-radius: 6px; 
                font-weight: bold; border: none;
            }
        """
        # OFF Button Style (Active = Red)
        off_active = """
            QPushButton {
                background-color: #e74c3c; 
                color: white; 
                border-radius: 6px; 
                font-weight: bold; border: none;
            }
        """
        # Inactive Style (Gray text)
        inactive = """
            QPushButton {
                background-color: transparent; 
                color: #7f8c8d; 
                border-radius: 6px; 
                font-weight: bold; border: none;
            }
            QPushButton:hover { background-color: rgba(0,0,0,0.05); }
        """

        if self.is_auto_update:
            # ON එක Active, OFF එක Inactive
            self.btn_on.setStyleSheet(on_active)
            self.btn_off.setStyleSheet(inactive)
        else:
            # OFF එක Active, ON එක Inactive
            self.btn_on.setStyleSheet(inactive)
            self.btn_off.setStyleSheet(off_active)

    def save_settings(self):
        settings = {"auto_update": self.is_auto_update}
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f:
                    settings = json.load(f)
                    self.is_auto_update = settings.get("auto_update", True)
            except Exception as e:
                print(f"Error loading settings: {e}")
        
        # අන්තිමට button වල පාට update කරනවා
        self.update_button_styles()
