# upload_manager.py

import pandas as pd
import os
import sqlite3
from typing import Dict, List, Tuple, Optional, Any, Union
import re
from PySide6.QtWidgets import QFileDialog, QDialog
from PySide6.QtCore import Qt, QDate
import shutil
from datetime import datetime

class UploadManager:
    """
    Manages file upload validation, column identification, and database operations.
    """
    
    # Expected columns for each paper type
    EXPECTED_COLUMNS = {
        "Mcq": {
            "required": ["Student No", "Time", "Correct Questions", "Wrong Questions", "Total Questions"],
            "optional": [],
            "sheet_name": "MCQ Result"
        },
        "Essay": {
            "required": ["Student No", "Duration", "Correct Questions", "Wrong Questions", "Total Questions"],
            "optional": [],
            "sheet_name": "Essay Result"
        },
        "Speed Test": {
            "required": ["Student Name", "Marks", "Rank", "Student No", 
                        "Correct Questions", "Wrong Questions", "Total Questions"],
            "optional": ["School"],
            "sheet_name": "Speed Test"
        }
    }
    
    @staticmethod
    def create_database_in_folder(folder_path):
        """Create SQLite database with required tables in the folder based on instructions."""
        db_path = os.path.join(folder_path, "data.db")
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 1. Update paper_meta table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS paper_meta (
                    paper_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paper_name TEXT NOT NULL,
                    type_id INTEGER NOT NULL,
                    average REAL DEFAULT 0,
                    total_questions INTEGER DEFAULT 0,
                    upload_date DATE NOT NULL
                )
            """)

            # 2. Update paper_results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS paper_results (
                    paper_id INTEGER NOT NULL,
                    student_id TEXT NOT NULL,
                    correct INTEGER DEFAULT 0,
                    wrong INTEGER DEFAULT 0,
                    total INTEGER DEFAULT 0,
                    marks REAL DEFAULT 0,
                    time_or_duration TEXT,
                    PRIMARY KEY (paper_id, student_id),
                    FOREIGN KEY (paper_id) REFERENCES paper_meta(paper_id) ON DELETE CASCADE
                )
            """)
            
            # 3. Update question_meta table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS question_meta (
                    year INTEGER NOT NULL,
                    month INTEGER NOT NULL,
                    mcq INTEGER DEFAULT 0,
                    essay INTEGER DEFAULT 0,
                    PRIMARY KEY (year, month)
                )
            """)
            
            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_paper_results_paper_id ON paper_results(paper_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_paper_results_student_id ON paper_results(student_id)")
            
            conn.commit()
            conn.close()
            
            # Initialize the advanced tables managed by DatabaseManager
            from database_manager import DatabaseManager
            db_mgr = DatabaseManager(folder_path)
            db_mgr.create_tables()
            
            return True
        except Exception as e:
            print(f"Error creating database: {e}")
            return False
    
    @staticmethod
    def _parse_paper_name(name: str) -> Tuple[int, int]:
        """
        Parses paper name into (main_number, part_number).
        Format examples: "4" -> (4, 0), "4 Part 1" -> (4, 1)
        """
        name = " ".join(name.split())
        part_match = re.search(r'(\d+)\s+Part\s+(\d+)', name, re.IGNORECASE)
        if part_match:
            return int(part_match.group(1)), int(part_match.group(2))
        num_match = re.match(r'^(\d+)$', name)
        if num_match:
            return int(num_match.group(1)), 0
        return 0, 0

    @staticmethod
    def _validate_upload_rules(cursor, new_paper_name: str, new_upload_date_str: str) -> Tuple[bool, str]:
        """Validates upload against database rules."""
        cursor.execute("SELECT paper_name, upload_date FROM paper_meta ORDER BY paper_id DESC LIMIT 1")
        last_entry = cursor.fetchone()
        
        if not last_entry:
            return True, ""
            
        last_paper_name, last_upload_date_str = last_entry
        
        try:
            new_date = datetime.strptime(new_upload_date_str, "%Y-%m-%d").date()
            last_date_clean = last_upload_date_str.split(" ")[0]
            last_date = datetime.strptime(last_date_clean, "%Y-%m-%d").date()
            if new_date < last_date:
                return False, f"Date Error: Cannot upload file with date ({new_upload_date_str}) earlier than last upload ({last_date_clean})."
        except ValueError:
            pass

        cursor.execute("SELECT 1 FROM paper_meta WHERE paper_name = ?", (new_paper_name,))
        if cursor.fetchone():
            return False, f"Duplicate Error: Paper '{new_paper_name}' already exists."

        new_main, new_part = UploadManager._parse_paper_name(new_paper_name)
        last_main, last_part = UploadManager._parse_paper_name(last_paper_name)
        
        if new_main < last_main:
            return False, f"Sequence Error: Cannot upload Paper {new_main} after Paper {last_main}."
        if new_main == last_main:
            if new_part < last_part:
                part_str = f"Part {last_part}" if last_part > 0 else "Main"
                new_part_str = f"Part {new_part}" if new_part > 0 else "Main"
                return False, f"Sequence Error: Cannot upload {new_paper_name} ({new_part_str}) after {last_paper_name} ({part_str})."
                
        return True, ""

    @staticmethod
    def save_paper_to_db(folder_path: str, upload_data: Dict, processed_records: List[Dict], total_questions: int) -> Tuple[bool, str]:
        """
        Saves the processed paper data and triggers DatabaseManager to update stats.
        """
        db_path = os.path.join(folder_path, "data.db")
        
        paper_no = upload_data['paper_no']
        part = upload_data.get('part', '').strip()
        paper_name = f"{paper_no} {part}".strip()
        
        paper_type_str = upload_data['type']
        
        if paper_type_str == "Mcq":
            type_id = 1
        elif paper_type_str == "Essay":
            type_id = 2
        elif paper_type_str == "Speed Test":
            type_id = 3
        else:
            type_id = 2 
            
        upload_date = upload_data['date']
        
        total_correct_sum = sum(record.get('Correct Questions', 0) for record in processed_records)
        student_count = len(processed_records)
        
        average = 0.0
        if student_count > 0 and total_questions > 0:
            average = round((total_correct_sum / (student_count * total_questions)) * 100, 1)
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Validation
            is_valid, error_msg = UploadManager._validate_upload_rules(cursor, paper_name, upload_date)
            if not is_valid:
                conn.close()
                return False, error_msg
            
            # Insert into paper_meta
            cursor.execute("""
                INSERT INTO paper_meta (paper_name, type_id, average, total_questions, upload_date)
                VALUES (?, ?, ?, ?, ?)
            """, (paper_name, type_id, average, total_questions, upload_date))
            
            paper_id = cursor.lastrowid
            
            # Insert into paper_results
            for record in processed_records:
                student_id = str(record.get("Student No", "")).split('.')[0]
                correct = record.get("Correct Questions", 0)
                wrong = record.get("Wrong Questions", 0)
                row_total = record.get("Total Questions", 0) 
                marks = record.get("Marks", 0)
                if pd.isna(marks) or marks == "": 
                    marks = 0
                else:
                    try:
                        marks = round(float(marks), 1)
                    except:
                        pass
                
                time_val = None
                if paper_type_str == "Mcq": time_val = record.get("Time")
                elif paper_type_str == "Essay": time_val = record.get("Duration")
                
                cursor.execute("""
                    INSERT INTO paper_results (paper_id, student_id, correct, wrong, total, marks, time_or_duration)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (paper_id, student_id, correct, wrong, row_total, marks, time_val))
                
            # Update question_meta
            date_obj = datetime.strptime(upload_date, "%Y-%m-%d")
            year, month = date_obj.year, date_obj.month
            
            cursor.execute("SELECT mcq, essay FROM question_meta WHERE year = ? AND month = ?", (year, month))
            row = cursor.fetchone()
            
            new_mcq_val = 0
            new_essay_val = 0
            if row:
                new_mcq_val, new_essay_val = row
            
            if type_id == 1: 
                new_mcq_val += total_questions
            else: 
                new_essay_val += total_questions
                
            if row:
                cursor.execute("UPDATE question_meta SET mcq = ?, essay = ? WHERE year = ? AND month = ?", (new_mcq_val, new_essay_val, year, month))
            else:
                cursor.execute("INSERT INTO question_meta (year, month, mcq, essay) VALUES (?, ?, ?, ?)", (year, month, new_mcq_val, new_essay_val))
            
            conn.commit()
            conn.close()

            # --- TRIGGER DATABASE MANAGER UPDATE ---
            from database_manager import DatabaseManager
            db_mgr = DatabaseManager(folder_path)
            stat_success, stat_msg = db_mgr.update_database(paper_id, total_questions, upload_date)
            
            if not stat_success:
                return False, f"Paper saved, but stats update failed: {stat_msg}"

            # --- AUTO DELETE CHECK ---
            del_count, del_ids = db_mgr.process_auto_delete()
            if del_count > 0:
                stat_msg += f"\n\nAuto-Deleted {del_count} students (Threshold reached)."

            return True, f"Successfully saved '{paper_name}' and updated all statistics.\n{stat_msg}"
            
        except sqlite3.Error as e:
            return False, f"Database Error: {e}"
        except Exception as e:
            return False, f"System Error: {e}"

    @staticmethod
    def validate_excel_file(file_path: str, paper_type: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Validate an Excel file based on paper type."""
        if not os.path.exists(file_path): return False, "File does not exist", {}
        if not file_path.lower().endswith(('.xlsx', '.xls')): return False, "Only Excel files (.xlsx, .xls) are allowed", {}
        
        try:
            with pd.ExcelFile(file_path) as excel_file:
                expected_sheet = UploadManager.EXPECTED_COLUMNS[paper_type]["sheet_name"]
                actual_sheet = None
                for sheet in excel_file.sheet_names:
                    if sheet.lower().replace(" ", "") == expected_sheet.lower().replace(" ", ""):
                        actual_sheet = sheet
                        break
                
                if not actual_sheet:
                    return False, f"Sheet '{expected_sheet}' not found. Available: {', '.join(excel_file.sheet_names)}", {}
                
                df = pd.read_excel(excel_file, sheet_name=actual_sheet)
            
            df.columns = [str(col).strip() for col in df.columns]
            validation_data = UploadManager._validate_columns(df, paper_type)
            
            if validation_data["missing_required"]:
                return False, f"Missing required columns: {', '.join(validation_data['missing_required'])}", validation_data
            
            return True, f"File validated successfully for {paper_type}", validation_data
            
        except Exception as e:
            return False, f"Error reading Excel file: {str(e)}", {}
    
    @staticmethod
    def _validate_columns(df: pd.DataFrame, paper_type: str) -> Dict[str, Any]:
        expected_config = UploadManager.EXPECTED_COLUMNS[paper_type]
        required_columns = expected_config["required"]
        df_columns_lower = [str(col).lower().replace(" ", "") for col in df.columns]
        required_lower = [col.lower().replace(" ", "") for col in required_columns]
        actual_matched = {}
        missing_required = []
        for req, req_low in zip(required_columns, required_lower):
            found = False
            for col, col_low in zip(df.columns, df_columns_lower):
                if req_low == col_low:
                    actual_matched[req] = col
                    found = True
                    break
            if not found: missing_required.append(req)
        return {"is_valid": len(missing_required) == 0, "missing_required": missing_required, "matched_columns": actual_matched}

    @staticmethod
    def _validate_student_no_content(df: pd.DataFrame) -> Tuple[bool, str]:
        if "Student No" not in df.columns: return True, ""
        
        error_details = [] # වැරදි සියල්ල එකතු කිරීමට list එකක්
        
        for index, row in df.iterrows():
            val = row["Student No"]
            row_num = index + 2  # Excel row number (Header එක නිසා +2)
            
            # 1. හිස් (Empty) දැයි පරීක්ෂා කිරීම
            if pd.isna(val) or str(val).strip() == "":
                error_details.append(f"Row {row_num}: Empty value")
                continue
            
            # අගය Text බවට පත් කර ගැනීම (To remove .0 from floats)
            s_val = str(val).strip()
            if isinstance(val, float) and val.is_integer(): 
                s_val = str(int(val))
            
            reason = ""

            # 2. ඉලක්කම් පමණක් දැයි බැලීම (Numeric Check)
            if not s_val.isdigit():
                reason = "Non-numeric character found"
            
            # 3. ඉලක්කම් 4 ට වඩා වැඩිදැයි බැලීම (Length > 4)
            elif len(s_val) > 4:
                reason = "Exceeds 4 digits"
            
            # 4. මුලට බිංදුවක් තිබේදැයි බැලීම (Leading Zero)
            elif s_val.startswith('0'):
                reason = "Starts with '0'"
                
            # දෝෂයක් හමු වුවහොත් එය list එකට දාන්න
            if reason:
                error_details.append(f"Row {row_num}: '{val}' ({reason})")
        
        # දෝෂ තිබේ නම් සියල්ල පෙන්වන්න
        if error_details:
            # දෝෂ ගණන සහ ලැයිස්තුව වෙන වෙනම පේළි වල පෙන්වයි (\n මගින්)
            msg_header = f"Found {len(error_details)} invalid Student Nos:\n"
            full_msg = msg_header + "\n".join(error_details)
            return False, full_msg
            
        return True, ""

    @staticmethod
    def identify_paper_type(file_path: str) -> Tuple[Optional[str], str, Dict[str, Any]]:
        if not os.path.exists(file_path): return None, "File not found", {}
        try:
            with pd.ExcelFile(file_path) as excel_file:
                for sheet in excel_file.sheet_names:
                    for p_type, config in UploadManager.EXPECTED_COLUMNS.items():
                        if sheet.lower().replace(" ", "") == config["sheet_name"].lower().replace(" ", ""):
                            return p_type, f"Identified as {p_type}", {"sheet_name": sheet}
            return None, "Could not identify paper type.", {}
        except Exception as e: return None, f"Error: {e}", {}

    @staticmethod
    def process_uploaded_file(file_path: str, paper_type: str) -> Dict[str, Any]:
        is_valid, msg, val_data = UploadManager.validate_excel_file(file_path, paper_type)
        if not is_valid: return {"success": False, "message": msg}
        try:
            with pd.ExcelFile(file_path) as excel_file:
                expected_sheet = UploadManager.EXPECTED_COLUMNS[paper_type]["sheet_name"]
                actual_sheet = [s for s in excel_file.sheet_names if s.lower().replace(" ", "") == expected_sheet.lower().replace(" ", "")][0]
                df = pd.read_excel(excel_file, sheet_name=actual_sheet)
            mapping = val_data["matched_columns"]
            reverse_map = {v: k for k, v in mapping.items()}
            df = df.rename(columns=reverse_map)
            expected_cols = UploadManager.EXPECTED_COLUMNS[paper_type]["required"] + UploadManager.EXPECTED_COLUMNS[paper_type]["optional"]
            for col in expected_cols:
                if col not in df.columns: df[col] = None
            df = df[expected_cols].dropna(how='all')
            valid_content, content_msg = UploadManager._validate_student_no_content(df)
            if not valid_content: return {"success": False, "message": content_msg}
            total_questions = 0
            if "Total Questions" in df.columns:
                try: total_questions = int(df["Total Questions"].max())
                except: total_questions = 0
            return {"success": True, "records": df.to_dict('records'), "total_questions": total_questions}
        except Exception as e: return {"success": False, "message": f"Processing Error: {e}"}

    @staticmethod
    def handle_upload_complete(parent_widget, folder_path: str, upload_data: Dict) -> None:
        from dashboard_page import ModernMessageDialog
        from system_alert import SystemAlertDialog
        
        result = UploadManager.process_uploaded_file(upload_data['file_path'], upload_data['type'])
        if not result["success"]:
            ModernMessageDialog("Processing Failed", result["message"], "error", parent_widget).exec()
            return
        records = result["records"]
        total_questions = result["total_questions"]
        success, message = UploadManager.save_paper_to_db(folder_path, upload_data, records, total_questions)
        if success:
            ModernMessageDialog("Success", message, "success", parent_widget).exec()
            # This will now check ONLY the uploaded folder because 'folder_path' is specific
            SystemAlertDialog.check_and_show(folder_path, parent_widget)
        else:
            ModernMessageDialog("Save Failed", message, "error", parent_widget).exec()
