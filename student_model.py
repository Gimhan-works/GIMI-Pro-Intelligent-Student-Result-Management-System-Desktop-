# student_model.py
from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtGui import QColor
import sqlite3
import os  # Added import

class StudentTableModel(QAbstractTableModel):
    def __init__(self, data_path, year_folder):
        super().__init__()
        self.data_path = data_path
        self.year_folder = year_folder
        self.headers = ["Student No", "Student Name", "School", "Phone Number"]
        self.student_data = []
        self.load_data()
    
    def load_data(self):
        """Load data from database"""
        self.beginResetModel()
        self.student_data = []
        
        if not self.year_folder:
            self.endResetModel()
            return
        
        try:
            db_path = f"{self.data_path}/{self.year_folder}/data.db"
            if not os.path.exists(db_path):
                self.endResetModel()
                return
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='student_details'")
            if not cursor.fetchone():
                conn.close()
                self.endResetModel()
                return
            
            # Fetch data - Note: removed 'year' column from SELECT
            cursor.execute("SELECT student_no, name, school, phone FROM student_details ORDER BY CAST(student_no AS INTEGER)")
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
                return QColor("#FFFFFF")
            else:
                return QColor("#F8FAFC")
        
        return None
    
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if section < len(self.headers):
                return self.headers[section]
        
        if orientation == Qt.Horizontal and role == Qt.BackgroundRole:
            return QColor("#37474F")
        
        if orientation == Qt.Horizontal and role == Qt.ForegroundRole:
            return QColor("#FFFFFF")
        
        return None
    
    def add_student(self, student_data):
        """Add new student to model and database"""
        try:
            db_path = f"{self.data_path}/{self.year_folder}/data.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Insert into database - removed 'year' field
            cursor.execute("""
                INSERT INTO student_details (student_no, name, school, phone)
                VALUES (?, ?, ?, ?)
            """, student_data)
            
            conn.commit()
            conn.close()
            
            # Reload data
            self.load_data()
            return True
        except Exception as e:
            print(f"Error adding student: {e}")
            return False
    
    def update_student(self, old_no, new_data):
        """Update student in model and database"""
        try:
            db_path = f"{self.data_path}/{self.year_folder}/data.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE student_details 
                SET student_no = ?, name = ?, school = ?, phone = ?
                WHERE student_no = ?
            """, (*new_data, old_no))
            
            conn.commit()
            conn.close()
            
            self.load_data()
            return True
        except Exception as e:
            print(f"Error updating student: {e}")
            return False
    
    def delete_student(self, student_no):
        """Delete student from model and database"""
        try:
            db_path = f"{self.data_path}/{self.year_folder}/data.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM student_details WHERE student_no = ?", (student_no,))
            
            conn.commit()
            conn.close()
            
            self.load_data()
            return True
        except Exception as e:
            print(f"Error deleting student: {e}")
            return False
    
    def search_students(self, search_text):
        """Filter model data based on search text"""
        if not search_text:
            self.load_data()
            return
        
        self.beginResetModel()
        
        try:
            db_path = f"{self.data_path}/{self.year_folder}/data.db"
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            search_term = f"%{search_text}%"
            cursor.execute("""
                SELECT student_no, name, school, phone 
                FROM student_details 
                WHERE student_no LIKE ? OR name LIKE ? OR school LIKE ? OR phone LIKE ?
                ORDER BY CAST(student_no AS INTEGER)
            """, (search_term, search_term, search_term, search_term))
            
            self.student_data = cursor.fetchall()
            conn.close()
        except Exception as e:
            print(f"Error searching: {e}")
            self.student_data = []
        
        self.endResetModel()
    
    def get_student_at_row(self, row):
        """Get student data at specific row"""
        if 0 <= row < len(self.student_data):
            return self.student_data[row]
        return None
