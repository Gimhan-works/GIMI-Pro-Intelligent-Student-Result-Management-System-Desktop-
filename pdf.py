import sys
import os
import sqlite3
import calendar
from datetime import datetime
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPdfWriter, QPainter, QFont, QColor, QPen, QPageSize
from PySide6.QtCore import QRect, Qt

# =================================================================================
#  LAYOUT CONFIGURATION (UNCHANGED)
# =================================================================================

LAYOUT_CONFIG = {
    "page1": {
        "header_box_height": 350,
        "header_to_subtitle_gap": 100,
        "subtitle_to_section1_gap": 200,
        "section1_title_to_cards_gap": 100,
        "section1_cards_bottom_gap": 200,
        "section2_title_to_cards_gap": 100,
        "section2_cards_bottom_gap": 200
    },
    "page2": {
        "top_margin": 200,
        "main_title_bottom_gap": 150,
        "section1_title_to_cards_gap": 100,
        "section1_cards_bottom_gap": 200,
        "section2_title_to_cards_gap": 100,
        "section2_cards_bottom_gap": 200,
        "chart_title_bottom_gap": 100
    },
    "page3": {
        "top_margin": 200,
        "main_title_bottom_gap": 150,
        "section1_title_to_cards_gap": 100,
        "section1_cards_bottom_gap": 200,
        "section2_title_to_cards_gap": 100,
        "section2_cards_bottom_gap": 200,
        "chart_title_bottom_gap": 100
    }
}

# =================================================================================
#  HELPER FUNCTIONS
# =================================================================================

def calculate_grade(average):
    """Calculates grade based on rounded average (Standard Rounding)."""
    try:
        # අගයක් නොමැති නම් F ලෙස සලකයි
        if average is None or average == "":
            return 'F'
            
        # අගය දශම සංඛ්‍යාවක් බවට පත් කරයි
        val = float(average)
        
        # 0 නම් F
        if val == 0:
            return 'F'

        # පූර්ණ සංඛ්‍යාවට වටයයි (උදා: 74.5 -> 75, 64.4 -> 64)
        rounded_avg = int(val + 0.5)

        # Grade ලබා දීම
        if rounded_avg >= 75: return 'A'
        elif rounded_avg >= 65: return 'B'
        elif rounded_avg >= 55: return 'C'
        elif rounded_avg >= 35: return 'S'
        else: return 'F'
    except:
        return 'F'

def fetch_chart_data(cursor, student_id, year, month, type_ids):
    """Fetches chart data based on student_chart and paper_meta tables."""
    try:
        col_name = f'"{student_id}"'
        
        cursor.execute("PRAGMA table_info(student_chart)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if student_id not in columns and f'{student_id}' not in columns and col_name not in columns:
            return []

        placeholders = ','.join(['?'] * len(type_ids))
        
        query = f"""
            SELECT sc.{col_name}
            FROM student_chart sc
            JOIN paper_meta pm ON sc."paper_id/student_id" = CAST(pm.paper_id AS TEXT)
            WHERE strftime('%Y', pm.upload_date) = ? 
              AND strftime('%m', pm.upload_date) = ?
              AND pm.type_id IN ({placeholders})
            ORDER BY pm.upload_date ASC
        """
        
        params = [str(year), f"{month:02d}"] + list(type_ids)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        data = [row[0] if row[0] is not None else 0.0 for row in rows]
        return data
    except Exception as e:
        print(f"Chart fetch error for {student_id}: {e}")
        return []

# =================================================================================
#  PDF GENERATOR CLASS
# =================================================================================

class MonthlyReportGenerator:
    def __init__(self, output_path, student_data):
        self.app = QApplication.instance()
        if not self.app:
            self.app = QApplication(sys.argv)

        self.filename = output_path
        self.data = student_data
        self.config = LAYOUT_CONFIG
        
        self.writer = QPdfWriter(self.filename)
        self.writer.setPageSize(QPageSize(QPageSize.A4))
        self.writer.setResolution(300)
        self.writer.setTitle(f"Report - {self.data['name']}")
        
        self.painter = QPainter(self.writer)
        
        self.page_width = self.writer.width()
        self.page_height = self.writer.height()
        self.margin_x = 150
        self.content_width = self.page_width - (2 * self.margin_x)
        
        self.primary_color = QColor(25, 55, 109)
        self.secondary_color = QColor(87, 108, 188)
        self.text_color = QColor(50, 50, 50)
        self.bg_light = QColor(245, 245, 245)
        self.footer_text_color = QColor("#666666")
        self.footer_line_color = QColor("#CCCCCC")

    def generate(self):
        s_id = self.data['student_id']
        name = self.data['name']
        month_name = self.data['month_name']
        
        tr = self.data['total_result']
        mcq = self.data['mcq_result']
        essay = self.data['essay_result']

        # ================= PAGE 1: ALL MONTHS =================
        p1_cfg = self.config['page1']
        
        display_name = f"{s_id} {name}"
        self.draw_header_with_subtitle_below(display_name, "All Months Results", p1_cfg['header_box_height'], p1_cfg['header_to_subtitle_gap'])
        
        self.add_spacing(p1_cfg['subtitle_to_section1_gap'])
        
        # --- Section A: Your Performance ---
        self.draw_section_title("Your Performance")
        self.add_spacing(p1_cfg['section1_title_to_cards_gap'])
        perf_data_1 = {
            "Total Questions": str(tr.get('individual_total', 0)),
            "Correct Questions": str(tr.get('correct', 0)),
            "Wrong Questions": str(tr.get('wrong', 0)),
            "Your Average": f"{tr.get('individual_average', 0)}%"
        }
        self.draw_stats_grid(perf_data_1)
        self.add_spacing(p1_cfg['section1_cards_bottom_gap'])

        # --- Section B: Compared to Class ---
        self.draw_section_title("Your Performance Compared to Class")
        self.add_spacing(p1_cfg['section2_title_to_cards_gap'])
        class_data_1 = {
            "Class Total Questions": str(tr.get('common_total', 0)),
            "Correct Questions": str(tr.get('correct', 0)),         
            "Wrong Questions": str(tr.get('wrong', 0)),             
            "Not Answered Questions": str(tr.get('not_answered', 0)), 
            "Class Average": f"{tr.get('calc_global_avg', 0)}%",
            "Your Average": f"{tr.get('db_common_average', 0)}%",
            # FIX: Used db_common_average here
            "Grade": calculate_grade(tr.get('db_common_average', 0)),
            "Rank": str(tr.get('rank', '-'))
        }
        self.draw_stats_grid(class_data_1)
        self.draw_footer(page_num=1)

        # ================= PAGE 2: MCQ =================
        self.writer.newPage()
        p2_cfg = self.config['page2']
        self.current_y = p2_cfg['top_margin']
        
        self.draw_main_title_centered(f"{month_name} Results - MCQ")
        self.add_spacing(p2_cfg['main_title_bottom_gap'])

        # --- Section A: Your Performance ---
        self.draw_section_title("Your Performance")
        self.add_spacing(p2_cfg['section1_title_to_cards_gap'])
        mcq_perf = {
            "Total Questions": str(mcq.get('individual_total', 0)),
            "Correct Questions": str(mcq.get('correct', 0)),
            "Wrong Questions": str(mcq.get('wrong', 0)),
            "Your Average": f"{mcq.get('individual_average', 0)}%"
        }
        self.draw_stats_grid(mcq_perf)
        self.add_spacing(p2_cfg['section1_cards_bottom_gap'])

        # --- Section B: Compared to Class ---
        self.draw_section_title("Your Performance Compared to Class")
        self.add_spacing(p2_cfg['section2_title_to_cards_gap'])
        mcq_class = {
            "Class Total Questions": str(mcq.get('common_total', 0)),
            "Correct Questions": str(mcq.get('correct', 0)),          
            "Wrong Questions": str(mcq.get('wrong', 0)),              
            "Not Answered Questions": str(mcq.get('not_answered', 0)), 
            "Class Average": f"{mcq.get('calc_global_avg', 0)}%",
            "Your Average": f"{mcq.get('db_common_average', 0)}%",
            # FIX: Used db_common_average here
            "Grade": calculate_grade(mcq.get('db_common_average', 0)),
            "Rank": str(mcq.get('rank', '-'))
        }
        self.draw_stats_grid(mcq_class)
        self.add_spacing(p2_cfg['section2_cards_bottom_gap'])

        self.draw_chart_title("Paper Overview")
        self.add_spacing(p2_cfg['chart_title_bottom_gap'])
        self.draw_bar_chart(self.data['mcq_chart'], color=self.secondary_color)
        self.draw_footer(page_num=2)

        # ================= PAGE 3: ESSAY =================
        self.writer.newPage()
        p3_cfg = self.config['page3']
        self.current_y = p3_cfg['top_margin']
        
        self.draw_main_title_centered(f"{month_name} Results - Essay")
        self.add_spacing(p3_cfg['main_title_bottom_gap'])

        # --- Section A: Your Performance ---
        self.draw_section_title("Your Performance")
        self.add_spacing(p3_cfg['section1_title_to_cards_gap'])
        essay_perf = {
            "Total Questions": str(essay.get('individual_total', 0)),
            "Correct Questions": str(essay.get('correct', 0)),
            "Wrong Questions": str(essay.get('wrong', 0)),
            "Your Average": f"{essay.get('individual_average', 0)}%"
        }
        self.draw_stats_grid(essay_perf)
        self.add_spacing(p3_cfg['section1_cards_bottom_gap'])

        # --- Section B: Compared to Class ---
        self.draw_section_title("Your Performance Compared to Class")
        self.add_spacing(p3_cfg['section2_title_to_cards_gap'])
        essay_class = {
            "Class Total Questions": str(essay.get('common_total', 0)),
            "Correct Questions": str(essay.get('correct', 0)),          
            "Wrong Questions": str(essay.get('wrong', 0)),              
            "Not Answered Questions": str(essay.get('not_answered', 0)), 
            "Class Average": f"{essay.get('calc_global_avg', 0)}%",
            "Your Average": f"{essay.get('db_common_average', 0)}%",
            # FIX: Used db_common_average here
            "Grade": calculate_grade(essay.get('db_common_average', 0)),
            "Rank": str(essay.get('rank', '-'))
        }
        self.draw_stats_grid(essay_class)
        self.add_spacing(p3_cfg['section2_cards_bottom_gap'])

        self.draw_chart_title("Paper Overview")
        self.add_spacing(p3_cfg['chart_title_bottom_gap'])
        self.draw_bar_chart(self.data['essay_chart'], color=self.secondary_color)
        self.draw_footer(page_num=3)
        
        self.painter.end()

    # --- Drawing Helpers (UI UNCHANGED) ---
    def draw_header_with_subtitle_below(self, main_title, sub_title, height, gap):
        self.painter.fillRect(0, 0, self.page_width, height, self.primary_color)
        self.painter.setPen(Qt.white)
        font = QFont("Arial", 26)
        font.setBold(True)
        self.painter.setFont(font)
        self.painter.drawText(QRect(0, 0, self.page_width, height), Qt.AlignmentFlag.AlignCenter, main_title)
        
        self.current_y = height + gap
        self.painter.setPen(self.primary_color)
        font.setPointSize(20) 
        self.painter.setFont(font)
        self.painter.drawText(QRect(0, self.current_y, self.page_width, 100), Qt.AlignmentFlag.AlignCenter, sub_title)
        self.current_y += 100 

    def draw_main_title_centered(self, title):
        self.painter.setPen(self.primary_color)
        font = QFont("Arial", 22)
        font.setBold(True)
        self.painter.setFont(font)
        self.painter.drawText(QRect(0, self.current_y, self.page_width, 120), Qt.AlignmentFlag.AlignCenter, title)
        self.current_y += 120

    def draw_section_title(self, title):
        self.painter.setPen(self.primary_color)
        font = QFont("Arial", 16)
        font.setBold(True)
        self.painter.setFont(font)
        self.painter.drawText(self.margin_x, self.current_y, title)
        
        line_y = self.current_y + 15
        pen = QPen(self.secondary_color)
        pen.setWidth(4)
        self.painter.setPen(pen)
        self.painter.drawLine(self.margin_x, line_y, self.margin_x + 80, line_y)
        self.current_y += 30

    def draw_stats_grid(self, data):
        grid_x = self.margin_x
        grid_y = self.current_y
        box_width = (self.content_width - 60) // 4
        box_height = 250 
        h_gap = 20
        v_gap = 60 
        
        keys = list(data.keys())
        values = list(data.values())
        
        font_label = QFont("Arial", 9) 
        font_value = QFont("Arial", 20); font_value.setBold(True) 
        
        num_items = len(keys)
        for i in range(num_items):
            row = i // 4
            col = i % 4
            x = grid_x + (col * (box_width + h_gap))
            y = grid_y + (row * (box_height + v_gap))
            
            rect = QRect(x, y, box_width, box_height)
            self.painter.setPen(Qt.NoPen)
            self.painter.setBrush(self.bg_light)
            self.painter.drawRoundedRect(rect, 15, 15)
            
            self.painter.setPen(self.text_color)
            self.painter.setFont(font_label)
            self.painter.drawText(QRect(x + 10, y + 30, box_width - 20, 60), Qt.AlignmentFlag.AlignCenter | Qt.TextWordWrap, keys[i])
            
            self.painter.setPen(self.primary_color)
            self.painter.setFont(font_value)
            self.painter.drawText(QRect(x + 10, y + 100, box_width - 20, 100), Qt.AlignmentFlag.AlignCenter, values[i])
        
        num_rows = (num_items + 3) // 4
        self.current_y += (num_rows * (box_height + v_gap)) 

    def draw_chart_title(self, title):
        self.painter.setPen(self.text_color)
        font = QFont("Arial", 12)
        font.setBold(True)
        self.painter.setFont(font)
        self.painter.drawText(self.margin_x, self.current_y, title)
        self.current_y += 40

    def draw_bar_chart(self, data, color):
        try:
            chart_height = 400
            chart_y = self.current_y
            base_line = chart_y + chart_height
            
            if not data or all(val == 0 for val in data):
                self.painter.setPen(self.text_color)
                self.painter.drawText(self.margin_x, chart_y + 50, "No Data Available")
                self.current_y += chart_height + 80
                return
            
            num_bars = len(data)
            gap = 15
            bar_width = (self.content_width - ((num_bars - 1) * gap)) / num_bars
            
            pen = QPen(Qt.black)
            pen.setWidth(2)
            self.painter.setPen(pen)
            self.painter.drawLine(self.margin_x, base_line, self.page_width - self.margin_x, base_line)
            self.painter.drawLine(self.margin_x, chart_y, self.margin_x, base_line)
            
            font_val = QFont("Arial", 7)
            self.painter.setFont(font_val)

            max_val = max(data) if data else 100
            if max_val == 0: max_val = 1
            if max_val < 100: max_val = 100

            for i, val in enumerate(data):
                bar_height = (val / max_val) * chart_height
                x = self.margin_x + (i * (bar_width + gap))
                y = base_line - bar_height
                
                self.painter.setPen(Qt.NoPen)
                self.painter.setBrush(color)
                self.painter.drawRect(int(x), int(y), int(bar_width), int(bar_height))
                
                label = f"{val:.1f}%" if val > 0 else "0%"
                self.painter.setPen(self.text_color)
                self.painter.drawText(QRect(int(x), int(y) - 25, int(bar_width), 20), Qt.AlignmentFlag.AlignCenter, label)

            self.current_y += chart_height + 80
        except Exception as e:
            print(f"Error drawing chart: {e}")

    def add_spacing(self, amount):
        self.current_y += amount

    def draw_footer(self, page_num):
        footer_y = self.page_height - 100
        text_y = footer_y + 10
        text_height = 50
        
        pen = QPen(self.footer_line_color)
        pen.setWidth(1)
        self.painter.setPen(pen)
        self.painter.drawLine(self.margin_x, footer_y, self.page_width - self.margin_x, footer_y)
        
        self.painter.setPen(self.footer_text_color)
        font = QFont("Helvetica", 8)
        self.painter.setFont(font)
        
        gen_date_time = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        left_rect = QRect(self.margin_x, text_y, self.content_width // 3, text_height)
        self.painter.drawText(left_rect, Qt.AlignLeft | Qt.AlignTop, gen_date_time)
        
        center_rect = QRect(self.margin_x, text_y, self.content_width, text_height)
        self.painter.drawText(center_rect, Qt.AlignCenter | Qt.AlignTop, "Generated by GIMI Pro System")
        
        right_rect = QRect(self.page_width - self.margin_x - (self.content_width // 3), text_y, self.content_width // 3, text_height)
        self.painter.drawText(right_rect, Qt.AlignRight | Qt.AlignTop, f"Page {page_num}")

# =================================================================================
#  MAIN BULK GENERATOR LOGIC (UPDATED WITH MISSING FIELDS)
# =================================================================================

def generate_bulk_reports(db_path, year, month, output_root, class_year_folder, progress_callback=None):
    """
    Generates PDFs including 'correct', 'wrong', 'not_answered' in 'Compared to Class' section.
    1. SQL Query updated to fetch 'not_answered'.
    2. Data dictionaries updated to include these fields.
    """
    if not os.path.exists(db_path):
        return False, "Database not found."
    
    final_output_folder = os.path.join(output_root, class_year_folder)
    if not os.path.exists(final_output_folder):
        try:
            os.makedirs(final_output_folder)
        except OSError as e:
            return False, f"Could not create folder: {e}"

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. CALCULATE CLASS AVERAGES
        # All Months
        cursor.execute("SELECT SUM(common_average), COUNT(student_id) FROM total_result")
        sum_val, count_val = cursor.fetchone()
        global_total_avg = round(sum_val / count_val, 2) if (count_val and count_val > 0) else 0.0

        # MCQ
        cursor.execute("""
            SELECT SUM(common_average), COUNT(student_id) 
            FROM mcq_month_result 
            WHERE year = ? AND month = ?
        """, (year, month))
        sum_val, count_val = cursor.fetchone()
        global_mcq_avg = round(sum_val / count_val, 2) if (count_val and count_val > 0) else 0.0

        # Essay
        cursor.execute("""
            SELECT SUM(common_average), COUNT(student_id) 
            FROM essay_month_result 
            WHERE year = ? AND month = ?
        """, (year, month))
        sum_val, count_val = cursor.fetchone()
        global_essay_avg = round(sum_val / count_val, 2) if (count_val and count_val > 0) else 0.0

        print(f"Calculated Averages -> All: {global_total_avg}, MCQ: {global_mcq_avg}, Essay: {global_essay_avg}")

        # 2. FETCH STUDENTS
        cursor.execute("""
            SELECT DISTINCT student_id FROM total_month_result 
            WHERE year = ? AND month = ?
        """, (year, month))
        student_rows = cursor.fetchall()
        
        total_students = len(student_rows)
        if total_students == 0:
            conn.close()
            return False, "No students found for this month."
            
        print(f"Found {total_students} students.")
        
        for i, (student_id,) in enumerate(student_rows):
            student_id = str(student_id)
            
            # Get Name
            cursor.execute("SELECT name FROM student_details WHERE student_id = ?", (student_id,))
            name_row = cursor.fetchone()
            student_name = name_row[0] if name_row else "Unknown"
            
            # =========================================================================
            # PAGE 1: ALL MONTHS
            # Updated Query: Included 'not_answered'
            # =========================================================================
            cursor.execute("""
                SELECT individual_total, correct, wrong, not_answered, individual_average, 
                       common_total, common_average, rank
                FROM total_result 
                WHERE student_id = ?
            """, (student_id,))
            row_tr = cursor.fetchone()
            if not row_tr: row_tr = (0,0,0,0,0,0,0,0)
            
            total_res_dict = {
                'individual_total': row_tr[0], 'correct': row_tr[1], 'wrong': row_tr[2],
                'not_answered': row_tr[3], # Added
                'individual_average': row_tr[4], 
                'common_total': row_tr[5], 
                'rank': row_tr[7],
                'calc_global_avg': global_total_avg,
                'db_common_average': row_tr[6]
            }

            # =========================================================================
            # PAGE 2: MCQ
            # Updated Query: Included 'not_answered'
            # =========================================================================
            cursor.execute("""
                SELECT individual_total, correct, wrong, not_answered, individual_average, 
                       common_total, common_average, rank
                FROM mcq_month_result 
                WHERE student_id = ? AND year = ? AND month = ?
            """, (student_id, year, month))
            row_mcq = cursor.fetchone()
            if not row_mcq: row_mcq = (0,0,0,0,0,0,0,0)

            mcq_res_dict = {
                'individual_total': row_mcq[0], 'correct': row_mcq[1], 'wrong': row_mcq[2],
                'not_answered': row_mcq[3], # Added
                'individual_average': row_mcq[4], 
                'common_total': row_mcq[5], 
                'rank': row_mcq[7],
                'calc_global_avg': global_mcq_avg,
                'db_common_average': row_mcq[6]
            }

            # =========================================================================
            # PAGE 3: ESSAY
            # Updated Query: Included 'not_answered'
            # =========================================================================
            cursor.execute("""
                SELECT individual_total, correct, wrong, not_answered, individual_average, 
                       common_total, common_average, rank
                FROM essay_month_result 
                WHERE student_id = ? AND year = ? AND month = ?
            """, (student_id, year, month))
            row_essay = cursor.fetchone()
            if not row_essay: row_essay = (0,0,0,0,0,0,0,0)

            essay_res_dict = {
                'individual_total': row_essay[0], 'correct': row_essay[1], 'wrong': row_essay[2],
                'not_answered': row_essay[3], # Added
                'individual_average': row_essay[4], 
                'common_total': row_essay[5], 
                'rank': row_essay[7],
                'calc_global_avg': global_essay_avg,
                'db_common_average': row_essay[6]
            }

            # --- CHARTS ---
            mcq_chart_data = fetch_chart_data(cursor, student_id, year, month, (1,))
            essay_chart_data = fetch_chart_data(cursor, student_id, year, month, (2, 3))

            # --- GENERATE PDF ---
            month_name = f"{year} {calendar.month_name[month]}"
            student_data = {
                'student_id': student_id,
                'name': student_name,
                'month_name': month_name,
                'total_result': total_res_dict,
                'mcq_result': mcq_res_dict,
                'essay_result': essay_res_dict,
                'mcq_chart': mcq_chart_data,
                'essay_chart': essay_chart_data
            }
            
            safe_name = "".join([c for c in student_name if c.isalnum() or c in (' ', '_')]).strip()
            filename_str = f"{student_id}_{safe_name}.pdf"
            pdf_filename = os.path.join(final_output_folder, filename_str)
            
            gen = MonthlyReportGenerator(pdf_filename, student_data)
            gen.generate()
            
            if progress_callback:
                progress_callback(int(((i + 1) / total_students) * 100))
            
            QApplication.processEvents()

        conn.close()
        return True, f"Successfully generated {total_students} reports in '{class_year_folder}'."

    except Exception as e:
        import traceback
        traceback.print_exc()
        if 'conn' in locals(): conn.close()
        return False, f"Error: {str(e)}"
