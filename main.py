import sys
import os
import time
import requests
import subprocess
import ctypes
import json
from packaging import version
from version import CURRENT_VERSION, REPO_OWNER, REPO_NAME

# --- 1. Core Qt Imports (Load these first to show Splash) ---
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QFrame, QStackedWidget,
    QProgressBar, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, Signal, QTimer, QThread, QSize
from PySide6.QtGui import QLinearGradient, QColor, QPainter, QFont, QIcon, QPixmap

# --- Global Placeholders for Delayed Imports ---
DashboardPage = None
StudentsPage = None
AnalysisPage = None
ReportsPage = None
SettingsPage = None
ModernMessageDialog = None
PhotosPage = None
UpdatePage = None
SystemAlertDialog = None

# ---------------- Path Management (Fixed for PyInstaller) ----------------
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

def get_base_path():
    """ 
    මෙය තවමත් data folder එක සෑදීමට හෝ exe එක ඇති තැන දැනගැනීමට වැදගත් වේ.
    නමුත් assets (images/icons) සඳහා resource_path භාවිතා කරන්න.
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def get_data_path():
    base_path = get_base_path()
    data_dir = os.path.join(base_path, "data")
    if not os.path.exists(data_dir):
        try:
            os.makedirs(data_dir)
        except Exception as e:
            print(f"Error creating data directory: {e}")
    return data_dir


# =================================================================
# 🟢 මෙන්න මෙතැනට අලුත් check_for_updates function එක paste කරන්න
# =================================================================

def check_for_updates(parent_window):
    """
    GitHub එකෙන් අලුත් update එකක් තියෙනවද බලලා, 
    තියෙනවා නම් updater.exe එක run කරන function එක.
    """
    try:
        # 1. Settings check කරනවා (User auto-update OFF කරලද බලන්න)
        data_path = get_data_path()
        settings_path = os.path.join(data_path, "settings.json")
        
        if os.path.exists(settings_path):
            with open(settings_path, 'r') as f:
                settings = json.load(f)
                if not settings.get("auto_update", True):
                    print("Auto-update is disabled by user.")
                    return # User OFF කරලා නම් මෙතැනින් නවතිනවා

        # 2. GitHub API එකෙන් අලුත් විස්තර ගන්නවා
        print("Checking for updates...")
        api_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases/latest"
        response = requests.get(api_url, timeout=5)
        
        if response.status_code == 200:
            latest_data = response.json()
            latest_tag = latest_data["tag_name"] # උදා: v1.1.0
            
            # 'v' අකුර අයින් කරලා version එක සසඳනවා
            clean_latest = latest_tag.lstrip('v')
            clean_current = CURRENT_VERSION.lstrip('v')

            if version.parse(clean_latest) > version.parse(clean_current):
                # 3. අලුත් update එකක් තියෙනවා!
                download_url = ""
                # .exe ෆයිල් එකේ URL එක හොයාගන්නවා
                for asset in latest_data["assets"]:
                    if asset["name"].endswith(".exe"):
                        download_url = asset["browser_download_url"]
                        break
                
                if not download_url:
                    print("No EXE file found in release.")
                    return

                # User ගෙන් අහනවා Update කරන්නද කියලා
                from PySide6.QtWidgets import QMessageBox
                reply = QMessageBox.question(
                    parent_window, 
                    "Update Available", 
                    f"New version {latest_tag} is available!\n\nDo you want to update now?",
                    QMessageBox.Yes | QMessageBox.No
                )

                if reply == QMessageBox.Yes:
                    # 4. Updater එක Run කරනවා
                    # දැනට run වෙන exe එකේ නම
                    current_exe = sys.argv[0]
                    updater_exe = "updater.exe" # හෝ ඔබ updater build කළ නම
                    
                    # Updater එක තියෙනවද බලනවා
                    if not os.path.exists(updater_exe):
                        # Updater එක නැත්නම් download කරන්න හෝ error එකක් දෙන්න පුළුවන්
                        # Dev mode එකේදී මෙය 'python updater.py' ලෙස වෙනස් කරන්න වෙනවා
                        QMessageBox.warning(parent_window, "Error", "Updater application not found!")
                        return

                    # Updater එක run කරලා මේ App එක වහනවා
                    subprocess.Popen([updater_exe, download_url, current_exe])
                    sys.exit() # Main app එක close වෙනවා
            else:
                print("App is up to date.")
        else:
            print(f"Failed to check updates: {response.status_code}")
            
    except Exception as e:
        print(f"Error checking for updates: {e}")

        
# ---------------- Loading Worker Thread ----------------
class LoadingWorker(QThread):
    progress_changed = Signal(int)
    status_changed = Signal(str)
    finished_loading = Signal()

    def smooth_transition(self, start_val, end_val, duration_ms=400):
        steps = end_val - start_val
        if steps <= 0: return
        sleep_interval = max(0.01, (duration_ms / 1000.0) / steps)

        for i in range(start_val + 1, end_val + 1):
            self.progress_changed.emit(i)
            time.sleep(sleep_interval)

    def run(self):
        current_progress = 0

        # 1. Setup Environment
        self.status_changed.emit("Initializing environment...")
        get_data_path()
        target = 15
        self.smooth_transition(current_progress, target)
        current_progress = target
        
        # 2. Load Modules
        global DashboardPage, StudentsPage, AnalysisPage, ReportsPage
        global SettingsPage, ModernMessageDialog, PhotosPage, UpdatePage, SystemAlertDialog

        try:
            self.status_changed.emit("Loading Dashboard & Core UI...")
            from dashboard_page import DashboardPage
            target = 35
            self.smooth_transition(current_progress, target)
            current_progress = target

            self.status_changed.emit("Loading Student Management System...")
            from students_page import StudentsPage
            from photos_page import PhotosPage
            target = 60
            self.smooth_transition(current_progress, target)
            current_progress = target
            
            self.status_changed.emit("Loading Analytics & Reports Engine...")
            from analysis_page import AnalysisPage
            from reports_page import ReportsPage
            target = 80
            self.smooth_transition(current_progress, target)
            current_progress = target

            self.status_changed.emit("Finalizing Settings...")
            from settings_page import SettingsPage, ModernMessageDialog
            from update_page import UpdatePage
            from system_alert import SystemAlertDialog
            target = 90
            self.smooth_transition(current_progress, target)
            current_progress = target
            
        except ImportError as e:
            print(f"Critical Import Error: {e}")
            time.sleep(1)

        # 3. Quick Silent Update Check
        self.status_changed.emit("Checking connectivity...")
        self.check_updates_silently()
        
        # 4. Finalizing
        self.status_changed.emit("Starting GIMI Pro...")
        self.smooth_transition(current_progress, 100, duration_ms=500)
        time.sleep(0.3)
        
        self.finished_loading.emit()

    def check_updates_silently(self):
        try:
            requests.get("https://www.google.com", timeout=1) 
        except:
            pass

# ---------------- Professional Splash Screen ----------------
class SplashScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(450, 400) 
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.frame = QFrame()
        self.frame.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border-radius: 15px;
                border: none; 
            }
        """)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setXOffset(0)
        shadow.setYOffset(5)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.frame.setGraphicsEffect(shadow)

        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(20, 20, 20, 20)
        frame_layout.setAlignment(Qt.AlignCenter)

        # --- 1. Logo Area ---
        self.logo_label = QLabel()
        self.logo_label.setAlignment(Qt.AlignCenter)
        
        # FIXED: Use resource_path for the logo
        logo_path = resource_path("logo.jpeg")
        
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            scaled_pixmap = pixmap.scaled(280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.logo_label.setPixmap(scaled_pixmap)
        else:
            self.logo_label.setText("GIMI PRO")
            self.logo_label.setStyleSheet("font-size: 32px; font-weight: bold; color: #003366;")

        frame_layout.addWidget(self.logo_label)
        frame_layout.addSpacing(20)

        # --- 2. Progress Bar ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #ECEFF1;
                border-radius: 2px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, 
                                                  stop:0 #004e92, stop:1 #000428);
                border-radius: 2px;
            }
        """)
        frame_layout.addWidget(self.progress_bar)
        
        # --- 3. Status Label ---
        self.status_label = QLabel("Initializing...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            color: #78909C;
            font-family: 'Segoe UI', sans-serif;
            font-size: 10pt;
            font-weight: 500;
            margin-top: 10px;
        """)
        frame_layout.addWidget(self.status_label)

        layout.addWidget(self.frame)
        self.center_on_screen()

    def center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        size = self.geometry()
        self.move(
            (screen.width() - size.width()) // 2,
            (screen.height() - size.height()) // 2
        )

    def update_progress(self, val):
        self.progress_bar.setValue(val)

    def update_status(self, text):
        self.status_label.setText(text)

    def finish(self, main_window):
        self.close()

# ---------------- Application Logic (Classes) ----------------
class NavigationButton(QPushButton):
    def __init__(self, text, icon="", parent=None):
        super().__init__(parent)
        self.setText(f"{icon}  {text}")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.default_style = """
        QPushButton {
            background-color: transparent; color: rgba(255, 255, 255, 0.85);
            text-align: left; padding: 14px 24px; margin: 4px 16px;
            border-radius: 8px; font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt; border: none; outline: none;
        } QPushButton:focus { outline: none; }
        """
        self.hover_style = """
        QPushButton {
            background-color: rgba(255, 255, 255, 0.12); color: white;
            text-align: left; padding: 14px 24px; margin: 4px 16px;
            border-radius: 8px; font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt; border: none; outline: none;
        }
        """
        self.active_style = """
        QPushButton {
            background-color: rgba(255, 255, 255, 0.28); color: white;
            text-align: left; padding: 14px 24px; margin: 4px 16px;
            border-radius: 8px; font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12pt; font-weight: 600; border: none; outline: none;
        }
        """
        self.setStyleSheet(self.default_style)
        self.active = False
    def setActive(self, active):
        self.active = active
        self.setStyleSheet(self.active_style if active else self.default_style)
    def enterEvent(self, event):
        if not self.active: self.setStyleSheet(self.hover_style)
    def leaveEvent(self, event):
        if not self.active: self.setStyleSheet(self.default_style)

class GradientFrame(QFrame):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#001733"))
        gradient.setColorAt(1, QColor("#003366"))
        painter.fillRect(self.rect(), gradient)

class NavigationPanel(QWidget):
    navigation_changed = Signal(str, str)
    def __init__(self):
        super().__init__()
        self.buttons = []
        self.current_index = 0
        self.setFocusPolicy(Qt.StrongFocus)
        self.initUI()
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 32, 0, 20)
        layout.setSpacing(8)
        nav_items = [
            ("📊", "Dashboard", "dashboard"), ("👨‍🎓", "Students", "students"),
            ("📈", "Analysis", "analysis"), ("📋", "Reports", "reports"),
            ("🖼️", "Photos", "photos"), ("🔄", "Update", "update"),
            ("⚙️", "Settings", "settings")
        ]
        for icon, text, btn_id in nav_items:
            btn = NavigationButton(text, icon)
            btn.setProperty("btn_id", btn_id)
            btn.setProperty("btn_text", text)
            btn.clicked.connect(lambda _, b=btn_id, t=text: self.activate_by_id(b, t))
            layout.addWidget(btn)
            self.buttons.append(btn)
        layout.addStretch()
        version_lbl = QLabel(f"v{CURRENT_VERSION}")
        version_lbl.setAlignment(Qt.AlignCenter)
        version_lbl.setStyleSheet("""QLabel { color: rgba(255,255,255,0.4); font-size: 9pt; padding: 12px 24px; }""")
        layout.addWidget(version_lbl)
        self.activate_index(0)
    def activate_index(self, index):
        self.current_index = index
        for btn in self.buttons: btn.setActive(False)
        btn = self.buttons[index]
        btn.setActive(True)
        self.navigation_changed.emit(btn.property("btn_id"), btn.property("btn_text"))
    def activate_by_id(self, btn_id, btn_text):
        for i, btn in enumerate(self.buttons):
            if btn.property("btn_id") == btn_id:
                self.activate_index(i)
                break
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Down: self.activate_index((self.current_index + 1) % len(self.buttons))
        elif event.key() == Qt.Key_Up: self.activate_index((self.current_index - 1) % len(self.buttons))
        else: super().keyPressEvent(event)

class WorkspaceArea(QWidget):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.current_page = None
        self.stack = QStackedWidget()
        self.dashboard_page = DashboardPage(data_path) 
        self.pages = {
            "dashboard": self.dashboard_page, "students": None, "analysis": None,
            "reports": None, "photos": None, "update": None, "settings": None
        }
        self.stack.addWidget(self.dashboard_page)
        self.initUI()
        self.create_other_pages()
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)
    def create_other_pages(self):
        self.students_page = StudentsPage(self.data_path, self.dashboard_page)
        self.pages["students"] = self.students_page
        self.pages["analysis"] = AnalysisPage(self.data_path)
        self.pages["reports"] = ReportsPage(self.data_path)
        self.pages["photos"] = PhotosPage(self.data_path)
        self.pages["update"] = UpdatePage(self.data_path)
        self.pages["settings"] = SettingsPage(self.data_path)
        self.stack.addWidget(self.students_page)
        self.stack.addWidget(self.pages["analysis"])
        self.stack.addWidget(self.pages["reports"])
        self.stack.addWidget(self.pages["photos"])
        self.stack.addWidget(self.pages["update"])
        self.stack.addWidget(self.pages["settings"])

    def switch_page(self, page_id, page_title):
            if page_id in self.pages and self.pages[page_id] is not None:
                self.stack.setCurrentWidget(self.pages[page_id])
                self.current_page = page_id
                
                # Students Page එක update කිරීම (දැනටමත් තිබෙන කොටස)
                if page_id == "students" and self.students_page:
                    self.students_page.load_year_options()
                
                # --- මෙම කොටස අලුතින් එකතු කරන්න (Add this part) ---
                if page_id == "photos" and self.pages["photos"]:
                    self.pages["photos"].load_years()


class MainWindow(QMainWindow):
    def __init__(self, data_path):
        super().__init__()
        self.data_path = data_path
        self.setWindowTitle(f"GIMI Pro")
        
        # FIXED: Use resource_path for the window icon
        icon_path = resource_path("icon.ico")
        if os.path.exists(icon_path): 
            self.setWindowIcon(QIcon(icon_path))
            
        screen = QApplication.primaryScreen()
        screen_geometry = screen.availableGeometry()
        self.setWindowFlags(Qt.Window | Qt.CustomizeWindowHint | Qt.WindowTitleHint | 
            Qt.WindowMinimizeButtonHint | Qt.WindowCloseButtonHint | Qt.WindowSystemMenuHint)
        self.initUI()
        self.setFixedSize(screen_geometry.width(), screen_geometry.height())
        self.showMaximized()
        if SystemAlertDialog:
             QTimer.singleShot(1000, lambda: SystemAlertDialog.check_and_show(self.data_path, self))
        QTimer.singleShot(3000, lambda: check_for_updates(self))

    def initUI(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        nav_bg = GradientFrame()
        nav_bg.setFixedWidth(260)
        nav_layout = QVBoxLayout(nav_bg)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        self.nav = NavigationPanel()
        self.nav.navigation_changed.connect(self.on_navigation_changed)
        nav_layout.addWidget(self.nav)
        self.workspace = WorkspaceArea(self.data_path)
        layout.addWidget(nav_bg)
        layout.addWidget(self.workspace, 1)
    def on_navigation_changed(self, tab_id, tab_name):
        self.workspace.switch_page(tab_id, tab_name)

# ---------------- Main Execution ----------------
def main():
    try:
        myappid = f'gimipro.student.system.{CURRENT_VERSION}' 
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception as e:
        print(f"Could not set AppUserModelID: {e}")

    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))

    # FIXED: Use resource_path for the taskbar icon
    icon_path = resource_path("icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # --- Step 1: Show Splash Screen ---
    splash = SplashScreen()
    splash.show()

    # --- Step 2: Start Loading Worker ---
    worker = LoadingWorker()
    worker.progress_changed.connect(splash.update_progress)
    worker.status_changed.connect(splash.update_status)
    
    main_window = None

    def start_main_application():
        nonlocal main_window
        data_folder = get_data_path()
        main_window = MainWindow(data_folder)
        main_window.show()
        splash.finish(main_window)

    worker.finished_loading.connect(start_main_application)
    worker.start()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
