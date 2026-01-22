import sys
import os
import time
import requests
from PySide6.QtWidgets import QApplication, QProgressDialog, QMessageBox
from PySide6.QtCore import Qt

def update_application(download_url, current_exe_name):
    # UI එක පෙන්වීමට App එකක් හදාගමු
    app = QApplication(sys.argv)

    # 1. ප්‍රධාන මෘදුකාංගය වැසෙන තුරු තත්පර 2ක් ඉන්නවා
    time.sleep(2)

    # Progress Bar එක පෙන්නනවා
    progress = QProgressDialog("Downloading Update...", "Cancel", 0, 100)
    progress.setWindowTitle("GIMI Pro Updater")
    progress.setWindowModality(Qt.WindowModal)
    progress.resize(400, 100)
    progress.show()

    # --- FIX START: Path එක සහ File Name එක වෙන් කරගැනීම ---
    # සම්පූර්ණ path එකෙන් folder එක සහ file name එක වෙන් කරගන්නවා
    folder_path = os.path.dirname(current_exe_name)
    file_name = os.path.basename(current_exe_name)
    
    # "new_" එකතු කරලා අලුත් path එක හදාගන්නවා
    # folder_path එක හිස් නම් (ඒ කියන්නේ එකම folder එකේ නම්) කෙලින්ම නම දානවා
    if folder_path:
        new_filename = os.path.join(folder_path, "new_" + file_name)
    else:
        new_filename = "new_" + file_name
    # --- FIX END ---

    try:
        # 2. අලුත් ෆයිල් එක Download කරනවා
        response = requests.get(download_url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        downloaded_size = 0

        with open(new_filename, 'wb') as file:
            for data in response.iter_content(chunk_size=4096):
                # Download එක නවත්තන්න කැමති නම් (Cancel බටන් එක)
                if progress.wasCanceled():
                    file.close()
                    if os.path.exists(new_filename):
                        os.remove(new_filename)
                    return

                file.write(data)
                downloaded_size += len(data)
                
                # Progress Bar එක update කරනවා
                if total_size > 0:
                    percent = int((downloaded_size / total_size) * 100)
                    progress.setValue(percent)
                
                QApplication.processEvents()

        # 3. පරණ exe එක අයින් කරලා අලුත් එකට නම මාරු කරනවා
        if os.path.exists(current_exe_name):
            os.remove(current_exe_name)  # පරණ එක මකනවා
        
        os.rename(new_filename, current_exe_name)  # අලුත් එකේ නම මාරු කරනවා

        # Update එක සාර්ථකයි කියලා මැසේජ් එකක්
        QMessageBox.information(None, "Success", "Update Completed! Application will restart.")

        # 4. අලුත් මෘදුකාංගය ආපහු open කරනවා
        os.startfile(current_exe_name)

    except Exception as e:
        QMessageBox.critical(None, "Update Failed", f"Error: {str(e)}")
        # මොකක් හරි අවුලක් උනොත් අලුත් බාගෙට ඩවුන්ලෝඩ් උන ෆයිල් එක මකලා දානවා
        if os.path.exists(new_filename):
            os.remove(new_filename)

    sys.exit()

if __name__ == "__main__":
    # මේ script එක run වෙද්දී අපි එවන link එක සහ නම ලබාගන්නවා
    # arguments: [script_name, download_url, target_exe_name]
    if len(sys.argv) > 2:
        download_url = sys.argv[1]
        target_exe = sys.argv[2]
        update_application(download_url, target_exe)
    else:
        print("Updater should be run automatically by GIMI Pro.")
