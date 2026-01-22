# database_manager.py

import sqlite3
import os
import json
from datetime import datetime

class DatabaseManager:
    def __init__(self, folder_path):
        self.folder_path = folder_path
        self.db_path = os.path.join(folder_path, "data.db")

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def create_tables(self):
        """Creates the required analytical tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 0. student_details
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS student_details (
                student_id INTEGER PRIMARY KEY NOT NULL,
                name TEXT NOT NULL,
                school TEXT NOT NULL,
                phone TEXT
            )
        """)

        # 1. total_result (Global Aggregate)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS total_result (
                student_id TEXT PRIMARY KEY,
                correct INTEGER DEFAULT 0,
                wrong INTEGER DEFAULT 0,
                not_answered INTEGER DEFAULT 0,
                common_total INTEGER DEFAULT 0,
                individual_total INTEGER DEFAULT 0,
                common_average REAL DEFAULT 0.0,
                individual_average REAL DEFAULT 0.0,
                rank INTEGER DEFAULT 0
            )
        """)

        # 2. total_month_result
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS total_month_result (
                student_id TEXT,
                year INTEGER,
                month INTEGER,
                correct INTEGER DEFAULT 0,
                wrong INTEGER DEFAULT 0,
                not_answered INTEGER DEFAULT 0,
                common_total INTEGER DEFAULT 0,
                individual_total INTEGER DEFAULT 0,
                common_average REAL DEFAULT 0.0,
                individual_average REAL DEFAULT 0.0,
                rank INTEGER DEFAULT 0,
                PRIMARY KEY (student_id, year, month)
            )
        """)

        # 3. mcq_month_result
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mcq_month_result (
                student_id TEXT,
                year INTEGER,
                month INTEGER,
                correct INTEGER DEFAULT 0,
                wrong INTEGER DEFAULT 0,
                not_answered INTEGER DEFAULT 0,
                common_total INTEGER DEFAULT 0,
                individual_total INTEGER DEFAULT 0,
                common_average REAL DEFAULT 0.0,
                individual_average REAL DEFAULT 0.0,
                rank INTEGER DEFAULT 0,
                PRIMARY KEY (student_id, year, month)
            )
        """)

        # 4. essay_month_result (Stores both Essay and Speed Test)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS essay_month_result (
                student_id TEXT,
                year INTEGER,
                month INTEGER,
                correct INTEGER DEFAULT 0,
                wrong INTEGER DEFAULT 0,
                not_answered INTEGER DEFAULT 0,
                common_total INTEGER DEFAULT 0,
                individual_total INTEGER DEFAULT 0,
                common_average REAL DEFAULT 0.0,
                individual_average REAL DEFAULT 0.0,
                rank INTEGER DEFAULT 0,
                PRIMARY KEY (student_id, year, month)
            )
        """)

        # 5. attendance
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                student_id TEXT PRIMARY KEY,
                drop_count INTEGER DEFAULT 0
            )
        """)
        
        conn.commit()
        conn.close()

    def update_database(self, paper_id, total_questions, upload_date_str):
        """Public method to trigger a single update (Wrapper)."""
        self.create_tables()
        conn = self._get_connection()
        try:
            self._process_single_paper(conn, paper_id, total_questions, upload_date_str)
            conn.commit()
            return True, "Database updated successfully."
        except Exception as e:
            print(f"Error in DatabaseManager: {e}")
            return False, str(e)
        finally:
            conn.close()

    def delete_paper(self, paper_id):
        """Deletes a paper and its results, then recalculates everything."""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM paper_meta WHERE paper_id = ?", (paper_id,))
            cursor.execute("DELETE FROM paper_results WHERE paper_id = ?", (paper_id,))
            conn.commit()
            self.recalculate_all(conn)
            return True, "Paper deleted and data recalculated successfully."
        except Exception as e:
            return False, f"Delete failed: {str(e)}"
        finally:
            conn.close()

    def replace_paper(self, paper_id, new_records, new_total_questions):
        """
        Replaces results for a paper and recalculates.
        FIXED: Now includes Marks, Time, Duration and Total logic.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            # 1. Update Metadata
            cursor.execute("UPDATE paper_meta SET total_questions = ? WHERE paper_id = ?", (new_total_questions, paper_id))
            
            # 2. Clear old results
            cursor.execute("DELETE FROM paper_results WHERE paper_id = ?", (paper_id,))
            
            # 3. Prepare new data with all fields
            result_data = []
            for r in new_records:
                student_id = str(r.get('Student No', '')).split('.')[0]
                correct = r.get('Correct Questions', 0)
                wrong = r.get('Wrong Questions', 0)
                
                # Get Total Attempted (fallback to Correct + Wrong if not present)
                row_total = r.get('Total Questions', 0)
                if not row_total:
                    row_total = correct + wrong
                
                marks = r.get('Marks', 0)
                # Handle conversion of marks safely
                try:
                    marks = round(float(marks), 1)
                except:
                    marks = 0
                
                # Get Time or Duration
                time_val = r.get('Time')
                if not time_val:
                    time_val = r.get('Duration')
                
                result_data.append((paper_id, student_id, correct, wrong, row_total, marks, time_val))
            
            # 4. Insert full data
            cursor.executemany("""
                INSERT INTO paper_results (paper_id, student_id, correct, wrong, total, marks, time_or_duration) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, result_data)
            
            conn.commit()
            
            # 5. Recalculate Aggregates
            self.recalculate_all(conn)
            return True, "Paper replaced and data recalculated successfully."
        except Exception as e:
            return False, f"Replace failed: {str(e)}"
        finally:
            conn.close()

    # --- AUTO DELETE LOGIC ---
    def delete_student(self, student_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            tables = ["student_details", "attendance", "paper_results"]
            for table in tables:
                try:
                    cursor.execute(f"DELETE FROM {table} WHERE student_id = ?", (student_id,))
                except:
                    pass
            conn.commit()
            self.recalculate_all(conn)
            return True
        except Exception as e:
            print(f"Error deleting student {student_id}: {e}")
            return False
        finally:
            if conn: conn.close()

    def process_auto_delete(self):
        config_path = os.path.join(os.path.dirname(self.folder_path), "settings_config.json")
        if not os.path.exists(config_path): return 0, []

        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
        except: return 0, []

        if not config.get("auto_delete_enabled", False): return 0, []
        try: threshold = int(config.get("absent_count", 0))
        except: return 0, []
        if threshold <= 0: return 0, []

        conn = self._get_connection()
        cursor = conn.cursor()
        deleted_students = []
        
        try:
            cursor.execute("SELECT student_id FROM attendance WHERE drop_count >= ?", (threshold,))
            rows = cursor.fetchall()
            conn.close()

            if not rows: return 0, []

            for row in rows:
                student_id = str(row[0])
                if self.delete_student(student_id):
                    deleted_students.append(student_id)
            return len(deleted_students), deleted_students

        except Exception as e:
            print(f"Auto delete error: {e}")
            return 0, []

    # --- RECALCULATION LOGIC ---
    def recalculate_all(self, conn=None):
        """Clears all aggregate tables and processes all papers from scratch."""
        close_conn = False
        if conn is None:
            conn = self._get_connection()
            close_conn = True
            
        cursor = conn.cursor()
        try:
            tables = ["total_result", "total_month_result", "mcq_month_result", "essay_month_result", "attendance", "student_chart"]
            for table in tables:
                cursor.execute(f"DELETE FROM {table}")
            
            cursor.execute("SELECT paper_id, total_questions, upload_date FROM paper_meta ORDER BY upload_date ASC, paper_id ASC")
            papers = cursor.fetchall()
            
            for p_id, total_q, date_str in papers:
                self._process_single_paper(conn, p_id, total_q, date_str)
            
            conn.commit()
        finally:
            if close_conn:
                conn.close()

    def _process_single_paper(self, conn, paper_id, total_questions, upload_date_str):
        """
        Core logic. 
        FIXED: Calculates 'd_not_answered' for PRESENT students too, 
        ensuring (Correct + Wrong + NotAnswered) == Total Questions for EVERYONE.
        """
        cursor = conn.cursor()
        
        # 1. Metadata
        cursor.execute("SELECT type_id FROM paper_meta WHERE paper_id = ?", (paper_id,))
        meta_row = cursor.fetchone()
        current_type_id = meta_row[0] if meta_row else 1
        
        date_obj = datetime.strptime(upload_date_str, "%Y-%m-%d")
        year = date_obj.year
        month = date_obj.month
        
        # 2. Past Sums (For new students to catch up)
        # Global
        cursor.execute("""
            SELECT SUM(total_questions) FROM paper_meta 
            WHERE (upload_date < ? OR (upload_date = ? AND paper_id < ?))
        """, (upload_date_str, upload_date_str, paper_id))
        res_all = cursor.fetchone()
        global_past_sum = res_all[0] if res_all and res_all[0] is not None else 0

        # Month (Any type)
        cursor.execute("""
            SELECT SUM(total_questions) FROM paper_meta 
            WHERE type_id IN (1, 2, 3) AND strftime('%Y', upload_date) = ? AND strftime('%m', upload_date) = ?
            AND (upload_date < ? OR (upload_date = ? AND paper_id < ?))
        """, (str(year), f"{month:02d}", upload_date_str, upload_date_str, paper_id))
        res_month = cursor.fetchone()
        month_past_sum = res_month[0] if res_month and res_month[0] is not None else 0

        # MCQ
        cursor.execute("""
            SELECT SUM(total_questions) FROM paper_meta 
            WHERE type_id = 1 AND strftime('%Y', upload_date) = ? AND strftime('%m', upload_date) = ?
            AND (upload_date < ? OR (upload_date = ? AND paper_id < ?))
        """, (str(year), f"{month:02d}", upload_date_str, upload_date_str, paper_id))
        res_mcq_month = cursor.fetchone()
        mcq_month_past_sum = res_mcq_month[0] if res_mcq_month and res_mcq_month[0] is not None else 0

        # Essay
        cursor.execute("""
            SELECT SUM(total_questions) FROM paper_meta 
            WHERE type_id IN (2, 3) AND strftime('%Y', upload_date) = ? AND strftime('%m', upload_date) = ?
            AND (upload_date < ? OR (upload_date = ? AND paper_id < ?))
        """, (str(year), f"{month:02d}", upload_date_str, upload_date_str, paper_id))
        res_essay_month = cursor.fetchone()
        essay_month_past_sum = res_essay_month[0] if res_essay_month and res_essay_month[0] is not None else 0

        # 3. Identify Students
        cursor.execute("SELECT student_id, correct, wrong FROM paper_results WHERE paper_id = ?", (paper_id,))
        present_data = cursor.fetchall()
        present_map = {str(row[0]): (row[1], row[2]) for row in present_data}
        present_ids = set(present_map.keys())

        cursor.execute("SELECT student_id FROM total_result")
        historical_ids = set(str(row[0]) for row in cursor.fetchall())

        cursor.execute("SELECT student_id FROM attendance")
        attendance_ids = set(str(row[0]) for row in cursor.fetchall())

        # --- අලුත් කොටස: student_details එකෙනුත් ගන්න ---
        cursor.execute("SELECT student_id FROM student_details")
        registered_ids = set(str(row[0]) for row in cursor.fetchall())
        
        # registered_ids එකත් එකතු කරන්න
        all_student_ids = present_ids.union(historical_ids).union(attendance_ids).union(registered_ids)

        # 4. Process Each Student
        for student_id in all_student_ids:
            is_present = student_id in present_ids
            
            # Attendance Tracking
            if is_present:
                cursor.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
            else:
                cursor.execute("SELECT drop_count FROM attendance WHERE student_id = ?", (student_id,))
                attendance_row = cursor.fetchone()
                if attendance_row:
                    new_drop_count = attendance_row[0] + 1
                    cursor.execute("UPDATE attendance SET drop_count = ? WHERE student_id = ?", (new_drop_count, student_id))
                else:
                    cursor.execute("INSERT INTO attendance (student_id, drop_count) VALUES (?, ?)", (student_id, 1))

            # --- RESULT CALCULATION LOGIC (FIXED) ---
            d_correct = 0
            d_wrong = 0
            d_not_answered = 0
            
            if is_present:
                p_correct, p_wrong = present_map[student_id]
                d_correct = p_correct
                d_wrong = p_wrong
                
                # FIX: Even if present, if (correct + wrong) < total_questions, the rest are not_answered
                answered_count = d_correct + d_wrong
                if answered_count < total_questions:
                    d_not_answered = total_questions - answered_count
                else:
                    d_not_answered = 0
            else:
                # Absent: All questions are not answered
                d_not_answered = total_questions

            # Update Global Result
            self._update_result_table(cursor, "total_result", {"student_id": student_id},
                                      d_correct, d_wrong, d_not_answered,
                                      initial_past_not_answered=global_past_sum)

            # Update Monthly Tables (if applicable)
            if current_type_id in [1, 2, 3]:
                # Total Month
                self._update_result_table(cursor, "total_month_result", 
                                          {"student_id": student_id, "year": year, "month": month},
                                          d_correct, d_wrong, d_not_answered,
                                          initial_past_not_answered=month_past_sum)
                
                # MCQ Month
                if current_type_id == 1:
                    m_c, m_w, m_u = d_correct, d_wrong, d_not_answered
                else:
                    m_c, m_w, m_u = 0, 0, 0
                self._update_result_table(cursor, "mcq_month_result", 
                                          {"student_id": student_id, "year": year, "month": month},
                                          m_c, m_w, m_u,
                                          initial_past_not_answered=mcq_month_past_sum)

                # Essay Month
                if current_type_id in [2, 3]:
                    e_c, e_w, e_u = d_correct, d_wrong, d_not_answered
                else:
                    e_c, e_w, e_u = 0, 0, 0
                self._update_result_table(cursor, "essay_month_result", 
                                          {"student_id": student_id, "year": year, "month": month},
                                          e_c, e_w, e_u,
                                          initial_past_not_answered=essay_month_past_sum)

        # 5. Ranks
        self._update_ranks(cursor, "total_result", {})
        if current_type_id in [1, 2, 3]:
            self._update_ranks(cursor, "total_month_result", {"year": year, "month": month})
            self._update_ranks(cursor, "mcq_month_result", {"year": year, "month": month})
            self._update_ranks(cursor, "essay_month_result", {"year": year, "month": month})

        # 6. Pivot
        self._rebuild_student_chart_pivot(cursor)

    def _rebuild_student_chart_pivot(self, cursor):
        cursor.execute("SELECT DISTINCT student_id FROM total_result ORDER BY CAST(student_id AS INTEGER), student_id")
        students = [str(row[0]) for row in cursor.fetchall()]

        cursor.execute("DROP TABLE IF EXISTS student_chart")
        if not students:
            cursor.execute('CREATE TABLE student_chart ("paper_id/student_id" TEXT)')
            return

        col_defs = [f'"{s}" REAL DEFAULT 0.0' for s in students]
        create_query = f'CREATE TABLE student_chart ("paper_id/student_id" TEXT, {", ".join(col_defs)})'
        cursor.execute(create_query)

        cursor.execute("SELECT paper_id, total_questions FROM paper_meta ORDER BY paper_id")
        papers = cursor.fetchall()

        col_names_quoted = [f'"{s}"' for s in students]
        placeholders = ", ".join(["?"] * len(students))
        insert_sql = f'INSERT INTO student_chart ("paper_id/student_id", {", ".join(col_names_quoted)}) VALUES (?, {placeholders})'

        for paper_id, total_questions in papers:
            if total_questions is None or total_questions <= 0: continue
            cursor.execute("SELECT student_id, correct FROM paper_results WHERE paper_id = ?", (paper_id,))
            results = cursor.fetchall()
            scores_map = {}
            for sid, correct in results:
                if correct is not None:
                    try:
                        pct = round((correct / total_questions) * 100, 1)
                        scores_map[str(sid)] = pct
                    except: pass
            
            row_values = []
            for student in students:
                row_values.append(scores_map.get(student, 0.0))
            
            cursor.execute(insert_sql, [str(paper_id)] + row_values)

    def _update_result_table(self, cursor, table_name, keys, d_correct, d_wrong, d_not_answered, initial_past_not_answered=0):
        where_clause = " AND ".join([f"{k} = ?" for k in keys.keys()])
        key_values = list(keys.values())

        query = f"SELECT correct, wrong, not_answered FROM {table_name} WHERE {where_clause}"
        cursor.execute(query, key_values)
        row = cursor.fetchone()

        if row:
            new_correct = row[0] + d_correct
            new_wrong = row[1] + d_wrong
            current_not_answered = row[2]
            new_not_answered = current_not_answered + d_not_answered
        else:
            # New student: start with past sum + current unanswered
            new_correct = d_correct
            new_wrong = d_wrong
            new_not_answered = initial_past_not_answered + d_not_answered

        common_total = new_correct + new_wrong + new_not_answered
        individual_total = new_correct + new_wrong
        
        common_average = 0.0
        if common_total > 0: 
            common_average = round((new_correct / common_total) * 100, 1)
            
        individual_average = 0.0
        if individual_total > 0: 
            individual_average = round((new_correct / individual_total) * 100, 1)

        if row:
            update_sql = f"""
                UPDATE {table_name} 
                SET correct = ?, wrong = ?, not_answered = ?, 
                    common_total = ?, individual_total = ?, 
                    common_average = ?, individual_average = ?
                WHERE {where_clause}
            """
            cursor.execute(update_sql, (new_correct, new_wrong, new_not_answered, 
                                        common_total, individual_total, 
                                        common_average, individual_average, *key_values))
        else:
            all_cols = list(keys.keys()) + ["correct", "wrong", "not_answered", "common_total", "individual_total", "common_average", "individual_average"]
            vals_placeholders = ", ".join(["?"] * len(all_cols))
            insert_sql = f"INSERT INTO {table_name} ({', '.join(all_cols)}) VALUES ({vals_placeholders})"
            cursor.execute(insert_sql, (*key_values, int(new_correct), int(new_wrong), int(new_not_answered), 
                                        int(common_total), int(individual_total), 
                                        common_average, individual_average))

    def _update_ranks(self, cursor, table_name, filter_keys):
        where_clause = ""
        values = []
        if filter_keys:
            where_clause = "WHERE " + " AND ".join([f"{k} = ?" for k in filter_keys.keys()])
            values = list(filter_keys.values())
            
        select_sql = f"SELECT student_id, common_average FROM {table_name} {where_clause} ORDER BY common_average DESC"
        cursor.execute(select_sql, values)
        results = cursor.fetchall()
        
        update_sql = f"UPDATE {table_name} SET rank = ? WHERE student_id = ? {('AND ' + ' AND '.join([f'{k} = ?' for k in filter_keys.keys()])) if filter_keys else ''}"
        
        current_rank = 1
        previous_avg = -1.0
        
        for i, (sid, avg) in enumerate(results):
            if i == 0:
                current_rank = 1
                previous_avg = avg
            else:
                if avg != previous_avg:
                    current_rank = i + 1
                    previous_avg = avg
            
            if filter_keys:
                cursor.execute(update_sql, (current_rank, sid, *values))
            else:
                cursor.execute(update_sql, (current_rank, sid))
    
    def get_dropout_students(self, threshold=15):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            query = """
                SELECT a.student_id, s.name, s.school, a.drop_count 
                FROM attendance a
                LEFT JOIN student_details s ON a.student_id = s.student_id
                WHERE a.drop_count >= ?
            """
            cursor.execute(query, (threshold,))
            rows = cursor.fetchall()
            result = []
            for row in rows:
                sid = row[0]
                name = row[1] if row[1] is not None else "Unknown"
                school = row[2] if row[2] is not None else "Unknown"
                count = row[3]
                result.append((sid, name, school, count))
            return result
        except Exception as e:
            print(f"Error fetching dropout students: {e}")
            return []
        finally:
            conn.close()
