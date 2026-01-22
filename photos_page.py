import sys
import os
import shutil
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QGridLayout, QScrollArea, QFrame,
                             QLineEdit, QComboBox, QFileDialog, QDialog, QApplication)
from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QPixmap, QIcon, QColor, QScreen

# Import styles and dialogs from dashboard_page
from dashboard_page import (STYLE_INPUT, STYLE_ACTION_BTN, COLOR_ACCENT_BLUE, 
                          COLOR_ACCENT_RED, COLOR_ACCENT_GREEN, COLOR_ACCENT_ORANGE,
                          COLOR_TEXT_MAIN, COLOR_TEXT_MUTED, FONT_FAMILY, add_shadow, 
                          ModernInputDialog, ModernMessageDialog, BaseModernDialog)

# --- Resource Path Helper (For EXE Support) ---
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# --- Upload Dialog ---
class PhotoUploadDialog(BaseModernDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui("Upload Photo", "Enter Student ID and select photo.")
        self.file_path = None
        
        # UI Elements
        self.id_input = QLineEdit()
        self.id_input.setPlaceholderText("Enter Student ID (e.g., 1001)")
        self.id_input.setStyleSheet(STYLE_INPUT)
        
        self.file_label = QLineEdit()
        self.file_label.setPlaceholderText("No file selected")
        self.file_label.setReadOnly(True)
        self.file_label.setStyleSheet(STYLE_INPUT)
        
        btn_browse = QPushButton("Browse")
        btn_browse.setCursor(Qt.PointingHandCursor)
        btn_browse.setStyleSheet(f"""
            QPushButton {{ background-color: #cbd5e1; color: {COLOR_TEXT_MAIN}; 
            border-radius: 6px; padding: 8px 12px; font-weight: 600; }}
        """)
        btn_browse.clicked.connect(self.browse_file)
        
        # Layouts
        self.body_layout.addWidget(QLabel("Student ID:"))
        self.body_layout.addWidget(self.id_input)
        self.body_layout.addWidget(QLabel("Photo:"))
        
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(btn_browse)
        self.body_layout.addLayout(file_layout)
        
        # Buttons
        self.add_button("Cancel", "#cbd5e1", self.reject, is_primary=False)
        self.add_button("Upload", COLOR_ACCENT_BLUE, self.validate_and_accept, is_primary=True)

    def browse_file(self):
        fname, _ = QFileDialog.getOpenFileName(
            self, 
            "Select Photo", 
            "", 
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff);;All Files (*)"
        )
        if fname:
            self.file_path = fname
            self.file_label.setText(os.path.basename(fname))

    def validate_and_accept(self):
        if not self.id_input.text().strip():
            ModernMessageDialog("Error", "Student ID is required.", "error", self).exec()
            return
        if not self.file_path:
            ModernMessageDialog("Error", "Please select a photo.", "error", self).exec()
            return
        self.accept()

# --- Photo Card Widget (With Avatar Image & EXE Support) ---
class PhotoCard(QFrame):
    clicked = Signal(str)             # Single click signal (returns path)
    double_clicked = Signal(str, str) # Double click signal (returns path, student_id)

    def __init__(self, student_id, photo_path, parent=None):
        super().__init__(parent)
        self.student_id = student_id
        self.photo_path = photo_path
        self.setFixedSize(160, 200)
        self.setCursor(Qt.PointingHandCursor)
        self.is_selected = False
        
        self.default_style = """
            QFrame {
                background-color: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
            QFrame:hover {
                border: 1px solid #3b82f6;
                background-color: #f8fafc;
            }
        """
        self.selected_style = """
            QFrame {
                background-color: #eff6ff;
                border: 2px solid #3b82f6;
                border-radius: 12px;
            }
        """
        self.setStyleSheet(self.default_style)
        add_shadow(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(10)
        
        # --- Avatar Icon Loading ---
        self.icon_lbl = QLabel()
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        self.icon_lbl.setStyleSheet("border: none; background: transparent;")
        
        # Load avatar.png utilizing resource_path for EXE compatibility
        avatar_path = resource_path("avatar.png") 
        
        if os.path.exists(avatar_path):
            pixmap = QPixmap(avatar_path)
            # Scale the avatar to fit nicely
            if not pixmap.isNull():
                pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.icon_lbl.setPixmap(pixmap)
        else:
            # Fallback if avatar.png is missing
            self.icon_lbl.setText("👤") 
            self.icon_lbl.setStyleSheet("font-size: 50pt; color: #94a3b8; border: none;")

        # ID Label
        self.id_lbl = QLabel(student_id)
        self.id_lbl.setAlignment(Qt.AlignCenter)
        self.id_lbl.setStyleSheet(f"font-weight: bold; color: {COLOR_TEXT_MAIN}; font-size: 12pt; border: none; background: transparent;")
        
        layout.addWidget(self.icon_lbl)
        layout.addWidget(self.id_lbl)

    def set_selected(self, selected):
        self.is_selected = selected
        self.setStyleSheet(self.selected_style if selected else self.default_style)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.photo_path)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.photo_path, self.student_id)
        super().mouseDoubleClickEvent(event)

# --- Zoom Dialog ---
class PhotoZoomDialog(QDialog):
    def __init__(self, photo_path, student_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Student ID: {student_id}")
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint | Qt.WindowMaximizeButtonHint)
        self.setStyleSheet("background-color: #0f172a;") 
        
        screen = QApplication.primaryScreen()
        screen_size = screen.availableGeometry().size()
        max_w = int(screen_size.width() * 0.9)
        max_h = int(screen_size.height() * 0.9)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True) 
        self.scroll_area.setStyleSheet("border: none; background: transparent;")
        
        self.img_lbl = QLabel()
        self.img_lbl.setAlignment(Qt.AlignCenter)
        self.img_lbl.setStyleSheet("background: transparent;")

        # Only load the heavy image when this dialog is opened
        pixmap = QPixmap(photo_path)
        if not pixmap.isNull():
            if pixmap.width() > max_w or pixmap.height() > max_h:
                pixmap = pixmap.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            self.img_lbl.setPixmap(pixmap)
            self.resize(min(pixmap.width() + 40, max_w), min(pixmap.height() + 40, max_h))
        else:
            self.img_lbl.setText("Invalid Image")
            self.img_lbl.setStyleSheet("color: white; font-size: 14pt;")
            self.resize(400, 300)

        self.scroll_area.setWidget(self.img_lbl)
        layout.addWidget(self.scroll_area)

# --- Main Page ---
class PhotosPage(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.selected_card = None
        
        self.setup_ui()
        self.load_years()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)
        
        # Header
        header_lbl = QLabel("Student Photos")
        header_lbl.setStyleSheet(f"font-size: 24pt; font-weight: bold; color: {COLOR_TEXT_MAIN}; font-family: '{FONT_FAMILY}';")
        layout.addWidget(header_lbl)
        
        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(15)
        
        self.year_combo = QComboBox()
        self.year_combo.setPlaceholderText("Select Class Year")
        self.year_combo.setMinimumWidth(200)
        self.year_combo.setStyleSheet(STYLE_INPUT)
        self.year_combo.currentIndexChanged.connect(self.load_photos)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search by Student ID...")
        self.search_input.setStyleSheet(STYLE_INPUT)
        self.search_input.textChanged.connect(self.filter_photos)
        
        toolbar.addWidget(self.year_combo)
        toolbar.addWidget(self.search_input)
        toolbar.addStretch()
        
        btn_upload = QPushButton("📷 Upload")
        btn_upload.setStyleSheet(STYLE_ACTION_BTN.format(color=COLOR_ACCENT_BLUE, hover_color="#60a5fa", pressed_color="#2563eb", font=FONT_FAMILY))
        btn_upload.clicked.connect(self.upload_photo)
        
        btn_edit = QPushButton("✏️ Edit ID")
        btn_edit.setStyleSheet(STYLE_ACTION_BTN.format(color=COLOR_ACCENT_GREEN, hover_color="#34d399", pressed_color="#059669", font=FONT_FAMILY))
        btn_edit.clicked.connect(self.edit_photo)

        btn_delete = QPushButton("🗑️ Delete")
        btn_delete.setStyleSheet(STYLE_ACTION_BTN.format(color=COLOR_ACCENT_RED, hover_color="#f87171", pressed_color="#dc2626", font=FONT_FAMILY))
        btn_delete.clicked.connect(self.delete_photo)
        
        toolbar.addWidget(btn_upload)
        toolbar.addWidget(btn_edit)
        toolbar.addWidget(btn_delete)
        
        layout.addLayout(toolbar)
        
        # Photo Grid Area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical { background: #f1f5f9; width: 10px; border-radius: 5px; }
            QScrollBar::handle:vertical { background: #cbd5e1; border-radius: 5px; }
        """)
        
        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background-color: #f8fafc;")
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(25)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        scroll.setWidget(self.grid_container)
        layout.addWidget(scroll)


    def load_years(self):
            # 1. දැනට තෝරාගෙන ඇති වර්ෂය මතක තබා ගන්න
            current_year = self.year_combo.currentText()
            
            # 2. Signals තාවකාලිකව නවත්වන්න (මෙමගින් auto-load වීම නවතී)
            self.year_combo.blockSignals(True)
            self.year_combo.clear()
            
            # 3. Folders ලැයිස්තුව නැවත ලබාගෙන Dropdown එකට දාන්න
            if os.path.exists(self.data_path):
                folders = sorted([d for d in os.listdir(self.data_path) if os.path.isdir(os.path.join(self.data_path, d))])
                self.year_combo.addItems(folders)
            
            # 4. Smart Logic
            
            # සිද්ධිය 1: (Create Folder) 
            # අපි කලින් හිටපු folder එක තාම තියෙනවා නම් (උදා: 2024), එයම select කරන්න.
            # නමුත් වැදගත්ම දේ: අපි මෙතනදී self.load_photos() CALL කරන්නේ නැහැ.
            # ඒ නිසා Dropdown එක විතරක් update වෙනවා, photos refresh වෙන්නේ නැහැ.
            if current_year and self.year_combo.findText(current_year) != -1:
                self.year_combo.setCurrentText(current_year)
                
            # සිද්ධිය 2: (Delete / Rename)
            # අපි හිටපු folder එක දැන් නැත්නම් (ඒක මැකුවා නම්), අනිවාර්යයෙන්ම වෙන එකක් පෙන්වන්න වෙනවා.
            # ඒ නිසා පළමු එක තෝරලා, photos load කරන්න වෙනවා.
            elif self.year_combo.count() > 0:
                self.year_combo.setCurrentIndex(0)
                self.load_photos() 
                
            # සිද්ධිය 3: (No Folders) - Folders මුකුත් නැත්නම් Grid එක හිස් කරන්න
            else:
                for i in reversed(range(self.grid_layout.count())):
                    w = self.grid_layout.itemAt(i).widget()
                    if w: w.setParent(None)

            # 5. Signals නැවත ක්‍රියාත්මක කරන්න (දැන් User අතින් මාරු කළොත් load වේවි)
            self.year_combo.blockSignals(False)

    def load_photos(self):
        # Clear existing cards
        for i in reversed(range(self.grid_layout.count())):
            w = self.grid_layout.itemAt(i).widget()
            if w: w.setParent(None)
        
        self.selected_card = None
        year = self.year_combo.currentText()
        if not year: return
        
        photo_dir = os.path.join(self.data_path, year, "photos")
        if not os.path.exists(photo_dir):
            os.makedirs(photo_dir)
            return

        photos = []
        try:
            valid_exts = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.tiff')
            for f in os.listdir(photo_dir):
                if f.lower().endswith(valid_exts):
                    photos.append(f)
        except Exception as e:
            print(f"Error listing photos: {e}")
            return

        # Sort Numerically
        def sort_key(filename):
            name = os.path.splitext(filename)[0]
            if name.isdigit():
                return int(name)
            return float('inf')
        
        photos.sort(key=sort_key)

        row, col = 0, 0
        max_cols = 5 
        
        for p_file in photos:
            student_id = os.path.splitext(p_file)[0]
            full_path = os.path.join(photo_dir, p_file)
            
            # Create Card (Loads avatar.png, not the student photo)
            card = PhotoCard(student_id, full_path)
            
            # Connect Signals
            # 1. Single Click -> Select
            card.clicked.connect(lambda p=full_path, c=card: self.on_card_clicked(c, p))
            
            # 2. Double Click -> Open Zoom Dialog
            card.double_clicked.connect(self.open_zoom_dialog)
            
            self.grid_layout.addWidget(card, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def on_card_clicked(self, card_widget, photo_path):
        # Handle Selection
        if self.selected_card:
            self.selected_card.set_selected(False)
        
        self.selected_card = card_widget
        self.selected_card.set_selected(True)

    def open_zoom_dialog(self, photo_path, student_id):
        # Handle Opening Photo
        ZoomDlg = PhotoZoomDialog(photo_path, student_id, self)
        ZoomDlg.exec()

    def filter_photos(self, text):
        text = text.lower()
        for i in range(self.grid_layout.count()):
            widget = self.grid_layout.itemAt(i).widget()
            if widget:
                visible = text in widget.student_id.lower()
                widget.setVisible(visible)

    def upload_photo(self):
        year = self.year_combo.currentText()
        if not year:
            ModernMessageDialog("Error", "Please select a class year first.", "error", self).exec()
            return
            
        dlg = PhotoUploadDialog(self)
        if dlg.exec() == QDialog.Accepted:
            s_id = dlg.id_input.text().strip()
            src_path = dlg.file_path
            
            dest_dir = os.path.join(self.data_path, year, "photos")
            if not os.path.exists(dest_dir): os.makedirs(dest_dir)
            
            # Check for conflict
            existing_file = None
            for f in os.listdir(dest_dir):
                if os.path.splitext(f)[0] == s_id:
                    existing_file = f
                    break
            
            if existing_file:
                msg_dlg = ModernMessageDialog(
                    "Conflict", 
                    f"Photo for ID {s_id} already exists. Replace it?", 
                    "question", 
                    self,
                    action_text="Replace",
                    action_color=COLOR_ACCENT_ORANGE
                )
                if msg_dlg.exec() != QDialog.Accepted:
                    return
                
                try:
                    os.remove(os.path.join(dest_dir, existing_file))
                except Exception as e:
                    ModernMessageDialog("Error", f"Failed to remove old photo: {e}", "error", self).exec()
                    return

            ext = os.path.splitext(src_path)[1]
            dest_path = os.path.join(dest_dir, f"{s_id}{ext}")
            
            try:
                shutil.copy(src_path, dest_path)
                self.load_photos()
                ModernMessageDialog("Success", "Photo uploaded successfully.", "success", self).exec()
            except Exception as e:
                ModernMessageDialog("Error", f"Failed to save photo: {e}", "error", self).exec()

    def delete_photo(self):
        if not self.selected_card:
            ModernMessageDialog("Selection Required", "Please select a photo to delete.", "error", self).exec()
            return
            
        if ModernMessageDialog("Confirm Delete", f"Delete photo for ID {self.selected_card.student_id}?", "question", self).exec() == QDialog.Accepted:
            try:
                os.remove(self.selected_card.photo_path)
                self.load_photos()
            except Exception as e:
                ModernMessageDialog("Error", f"Could not delete: {e}", "error", self).exec()

    def edit_photo(self):
        if not self.selected_card:
            ModernMessageDialog("Selection Required", "Please select a photo to edit.", "error", self).exec()
            return
            
        old_id = self.selected_card.student_id
        dlg = ModernInputDialog("Edit Student ID", "Enter new Student ID:", default_value=old_id, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_id = dlg.value
            if new_id == old_id: return
            
            year = self.year_combo.currentText()
            folder = os.path.join(self.data_path, year, "photos")
            
            conflict = False
            for f in os.listdir(folder):
                if os.path.splitext(f)[0] == new_id:
                    conflict = True
                    break
            
            if conflict:
                ModernMessageDialog("Error", f"ID {new_id} already has a photo.", "error", self).exec()
                return
                
            old_path = self.selected_card.photo_path
            ext = os.path.splitext(old_path)[1]
            new_path = os.path.join(folder, f"{new_id}{ext}")
            
            try:
                os.rename(old_path, new_path)
                self.load_photos()
                ModernMessageDialog("Success", "ID updated successfully.", "success", self).exec()
            except Exception as e:
                ModernMessageDialog("Error", f"Rename failed: {e}", "error", self).exec()
