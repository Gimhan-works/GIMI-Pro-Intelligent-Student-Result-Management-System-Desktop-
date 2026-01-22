import sqlite3
import os
import pandas as pd
from supabase import create_client, Client

# ==========================================
# ⚙️ SETTINGS: SUPABASE CREDENTIALS
# ==========================================
SUPABASE_URL = "httpsse.co" 
SUPABASE_KEY = "sb_I" 

class CloudManager:
    def __init__(self):
        try:
            self.supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
            self.connected = True
        except Exception as e:
            print(f"Cloud Connection Error: {e}")
            self.connected = False

    def get_db_connection(self, db_path):
        """Creates a connection to the local SQLite database."""
        return sqlite3.connect(db_path)

    def sync_folder_data(self, folder_path, class_year, clean_first=False):
        """
        Main function to sync local data to the cloud based on instructions.
        """
        if not self.connected:
            return False, "Cloud connection failed. Please check your Internet, URL, and API Key."

        db_path = os.path.join(folder_path, "data.db")
        if not os.path.exists(db_path):
            return False, "data.db not found in the selected folder."

        mode_str = "Full Replace" if clean_first else "Update Only"
        print(f"🔄 Starting Sync for {class_year} (Mode: {mode_str})...")

        try:
            if clean_first:
                # 1. Full Replace Mode: Delete everything first
                print("🧹 Clearing old cloud data...")
                success, msg = self.delete_class_data(class_year)
                if not success:
                    return False, f"Failed to clear old data: {msg}"
            else:
                # 2. Update Mode: Check for deleted students FIRST
                # (Local එකේ නැති, Cloud එකේ ඉන්න සිසුන්ව Cloud එකෙන් අයින් කරයි)
                print("🔍 Checking for locally deleted students...")
                self._remove_deleted_students(db_path, class_year)
            
            # 3. Upload new/updated data
            print("⬆ Uploading Student Details...")
            self._sync_students(db_path, class_year)
            
            print("⬆ Uploading Paper Metadata...")
            self._sync_paper_meta(db_path, class_year)
            
            print("⬆ Uploading Month Results...")
            self._sync_month_results(db_path, class_year)
            
            print("⬆ Uploading Total Results...")
            self._sync_total_results(db_path, class_year)
            
            print("⬆ Uploading Charts...")
            self._sync_student_chart(db_path, class_year)

            action = "Replaced" if clean_first else "Updated"
            return True, f"Successfully {action} all data for {class_year}!"

        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, f"Sync Error: {str(e)}"

    def delete_class_data(self, class_year):
        """Deletes ALL data associated with the given class_year from Supabase."""
        if not self.connected: return False, "Not connected."
        tables = ["student_chart", "total_result", "month_result", "paper_meta", "student_details"]
        try:
            for table in tables:
                self.supabase.table(table).delete().eq("class_year", class_year).execute()
            return True, f"All cloud data for {class_year} has been deleted."
        except Exception as e:
            return False, f"Delete failed: {str(e)}"

    # ==========================================
    # 🆕 NEW: REMOVE DELETED STUDENTS LOGIC
    # ==========================================
    def _remove_deleted_students(self, db_path, class_year):
        """
        Compares Local DB vs Cloud DB.
        If a student exists in Cloud but NOT in Local, delete them from Cloud.
        """
        conn = self.get_db_connection(db_path)
        try:
            # 1. Get Local Student IDs
            local_df = pd.read_sql_query("SELECT student_id FROM total_result", conn)
            local_ids = set(str(sid) for sid in local_df['student_id'].tolist())
        except:
            local_ids = set()
        finally:
            conn.close()

        try:
            # 2. Get Cloud Student IDs (Only fetching ID column to save data)
            response = self.supabase.table("total_result")\
                .select("student_id")\
                .eq("class_year", class_year)\
                .execute()
            
            if not response.data:
                return # No students in cloud, nothing to delete

            cloud_ids = set(str(item['student_id']) for item in response.data)
            
            # 3. Find IDs to Remove (Cloud - Local)
            ids_to_remove = list(cloud_ids - local_ids)
            
            if not ids_to_remove:
                return # No extra students in cloud

            print(f"🗑️ Found {len(ids_to_remove)} deleted students. Removing from Cloud...")

            # 4. Remove from all tables in batches
            # (student_id column තියෙන tables වලින් අයින් කරනවා)
            target_tables = ["student_details", "total_result", "month_result", "student_chart"]
            
            # Batch process to prevent URL length errors (e.g. 100 IDs at a time)
            chunk_size = 100
            for i in range(0, len(ids_to_remove), chunk_size):
                chunk = ids_to_remove[i:i+chunk_size]
                
                for table in target_tables:
                    try:
                        self.supabase.table(table)\
                            .delete()\
                            .eq("class_year", class_year)\
                            .in_("student_id", chunk)\
                            .execute()
                    except Exception as e:
                        print(f"Error deleting from {table}: {e}")
                        
            print("✅ Deleted students removed successfully.")

        except Exception as e:
            print(f"Error in cleanup process: {e}")

    # ==========================================
    # 🔒 INTERNAL SYNC FUNCTIONS (Existing)
    # ==========================================

    def _sync_students(self, db_path, class_year):
        conn = self.get_db_connection(db_path)
        try: df = pd.read_sql_query("SELECT * FROM student_details", conn)
        except: conn.close(); return
        conn.close()
        if df.empty: return

        records = []
        for _, row in df.iterrows():
            s_id = row.get('student_id') or row.get('student_no')
            records.append({
                "class_year": class_year,
                "student_id": str(s_id),
                "name": row.get('name', '')
            })
        self.supabase.table("student_details").upsert(records, on_conflict="class_year, student_id").execute()

    def _sync_paper_meta(self, db_path, class_year):
        conn = self.get_db_connection(db_path)
        try: df = pd.read_sql_query("SELECT * FROM paper_meta", conn)
        except: conn.close(); return
        conn.close()
        if df.empty: return

        records = []
        for _, row in df.iterrows():
            records.append({
                "class_year": class_year,
                "paper_id": int(row['paper_id']),
                "paper_name": str(row['paper_name']),
                "type_id": int(row['type_id']),
                "upload_date": str(row['upload_date'])
            })
        self.supabase.table("paper_meta").upsert(records, on_conflict="class_year, paper_id").execute()

    def _sync_month_results(self, db_path, class_year):
        conn = self.get_db_connection(db_path)
        try: df_mcq = pd.read_sql_query("SELECT * FROM mcq_month_result", conn)
        except: df_mcq = pd.DataFrame()
        try: df_essay = pd.read_sql_query("SELECT * FROM essay_month_result", conn)
        except: df_essay = pd.DataFrame()
        try:
            df_total_m = pd.read_sql_query("SELECT student_id, year, month, rank, common_average FROM total_month_result", conn)
            df_total_m.rename(columns={'rank': 'total_rank', 'common_average': 'total_average'}, inplace=True)
        except: df_total_m = pd.DataFrame()
        conn.close()

        mcq_rename = {
            'correct': 'mcq_correct', 'wrong': 'mcq_wrong', 'unanswerd': 'mcq_unanswered', 'not_answered': 'mcq_not_answered',
            'common_total': 'mcq_common_total', 'individual_total': 'mcq_individual_total',
            'common_average': 'mcq_common_average', 'individual_average': 'mcq_individual_average', 'rank': 'mcq_rank'
        }
        essay_rename = {
            'correct': 'essay_correct', 'wrong': 'essay_wrong', 'unanswerd': 'essay_unanswered', 'not_answered': 'essay_not_answered',
            'common_total': 'essay_common_total', 'individual_total': 'essay_individual_total',
            'common_average': 'essay_common_average', 'individual_average': 'essay_individual_average', 'rank': 'essay_rank'
        }

        if not df_mcq.empty: df_mcq.rename(columns=mcq_rename, inplace=True)
        if not df_essay.empty: df_essay.rename(columns=essay_rename, inplace=True)

        merge_keys = ['student_id', 'year', 'month']
        if df_mcq.empty and df_essay.empty: df_merged = df_total_m
        elif df_mcq.empty: df_merged = df_essay
        elif df_essay.empty: df_merged = df_mcq
        else: df_merged = pd.merge(df_mcq, df_essay, on=merge_keys, how='outer')

        if not df_total_m.empty and not df_merged.empty:
            df_merged = pd.merge(df_merged, df_total_m, on=merge_keys, how='left')
        elif df_merged.empty and not df_total_m.empty: df_merged = df_total_m

        df_merged.fillna(0, inplace=True)
        records = []
        for _, row in df_merged.iterrows():
            def get_val(r, key, type_func=int):
                try: return type_func(r.get(key, 0))
                except: return 0
            
            # Handle both 'unanswered' and 'not_answered' column names
            mcq_na = get_val(row, 'mcq_not_answered') if 'mcq_not_answered' in row else get_val(row, 'mcq_unanswered')
            essay_na = get_val(row, 'essay_not_answered') if 'essay_not_answered' in row else get_val(row, 'essay_unanswered')

            records.append({
                "class_year": class_year,
                "student_id": str(row['student_id']),
                "year": int(row['year']),
                "month": int(row['month']),
                
                "mcq_correct": get_val(row, 'mcq_correct'),
                "mcq_wrong": get_val(row, 'mcq_wrong'),
                "mcq_not_answered": mcq_na,
                "mcq_common_total": get_val(row, 'mcq_common_total'),
                "mcq_individual_total": get_val(row, 'mcq_individual_total'),
                "mcq_common_average": get_val(row, 'mcq_common_average', float),
                "mcq_individual_average": get_val(row, 'mcq_individual_average', float),
                "mcq_rank": get_val(row, 'mcq_rank'),
                
                "essay_correct": get_val(row, 'essay_correct'),
                "essay_wrong": get_val(row, 'essay_wrong'),
                "essay_not_answered": essay_na,
                "essay_common_total": get_val(row, 'essay_common_total'),
                "essay_individual_total": get_val(row, 'essay_individual_total'),
                "essay_common_average": get_val(row, 'essay_common_average', float),
                "essay_individual_average": get_val(row, 'essay_individual_average', float),
                "essay_rank": get_val(row, 'essay_rank'),

                "total_rank": get_val(row, 'total_rank'),
                "total_average": get_val(row, 'total_average', float)
            })

        batch_size = 500
        for i in range(0, len(records), batch_size):
            self.supabase.table("month_result").upsert(records[i:i+batch_size], on_conflict="class_year, student_id, year, month").execute()

    def _sync_total_results(self, db_path, class_year):
        conn = self.get_db_connection(db_path)
        try: df = pd.read_sql_query("SELECT * FROM total_result", conn)
        except: conn.close(); return
        conn.close()
        if df.empty: return

        records = []
        for _, row in df.iterrows():
            na = row.get('not_answered') if 'not_answered' in row else row.get('unanswerd', 0)
            records.append({
                "class_year": class_year,
                "student_id": str(row['student_id']),
                "correct": int(row['correct']),
                "wrong": int(row['wrong']),
                "not_answered": int(na), 
                "common_total": int(row['common_total']),
                "individual_total": int(row['individual_total']),
                "common_average": float(row['common_average']),
                "individual_average": float(row['individual_average']),
                "rank": int(row['rank'])
            })
        self.supabase.table("total_result").upsert(records, on_conflict="class_year, student_id").execute()

    def _sync_student_chart(self, db_path, class_year):
        conn = self.get_db_connection(db_path)
        try: df = pd.read_sql_query("SELECT * FROM student_chart", conn)
        except: conn.close(); return
        conn.close()
        if df.empty: return

        first_col_name = df.columns[0]
        df_melted = df.melt(id_vars=[first_col_name], var_name="student_id", value_name="percentage")
        records = []
        for _, row in df_melted.iterrows():
            percentage = row['percentage']
            if percentage is None or pd.isna(percentage): percentage = 0.0
            try: p_id = int(row[first_col_name])
            except: continue
            s_id = str(row['student_id']).strip().replace('"', '').replace("'", "")

            records.append({
                "class_year": class_year,
                "paper_id": p_id,
                "student_id": s_id,
                "percentage": float(percentage)
            })

        batch_size = 1000
        for i in range(0, len(records), batch_size):
            self.supabase.table("student_chart").upsert(records[i:i+batch_size], on_conflict="class_year, student_id, paper_id").execute()
