# main.py - HOSPITAL POS VERSION
import sys
import os
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from auth_hospital import AuthManager
from database_hospital import Database
from ModernHospitalPOS import ModernHospitalPOS

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

class LicenseChecker:
    def __init__(self):
        self.license_file = "edward_wong_license.key"
        self.license_path = self.get_license_path()
    
    def get_license_path(self):
        """Get license path in ProgramData - WORKS ON ALL WINDOWS"""
        try:
            # Get ProgramData path
            program_data = os.environ.get('PROGRAMDATA')
            if not program_data:
                program_data = "C:\\ProgramData"
            
            # Create our application folder in ProgramData
            app_folder = os.path.join(program_data, "CowboyBebopPOS")
            os.makedirs(app_folder, exist_ok=True)
            
            # Full path to license file
            license_path = os.path.join(app_folder, self.license_file)
            print(f"🔍 License check path: {license_path}")
            return license_path
            
        except Exception as e:
            # Emergency fallback - current directory
            print(f"⚠️ Using fallback license location: {e}")
            return self.license_file
    
    def check_license(self):
        """Check if valid license exists in ProgramData"""
        print(f"🔐 Checking license at: {self.license_path}")
        
        if not os.path.exists(self.license_path):
            return False, "🚫 License not found."
        
        try:
            with open(self.license_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"📄 License content preview: {content[:100]}...")
            
            # VALIDATION CHECKS - UPDATED TO MATCH LICENSER.PY
            validation_checks = [
                ("SEE_YOU_SPACE_COWBOY", "Invalid license signature!"),
                ("Bebop Cafe", "Invalid store name in license!"),
                ("Spike Spiegel", "Invalid owner name!"),
                ("activation_date", "Invalid activation date!"),
                ("PREMIUM", "Invalid license type!")
            ]
            
            for check_text, error_msg in validation_checks:
                if check_text not in content:
                    return False, f"🚫 {error_msg}"
            
            print("✅ License validation successful!")
            return True, "✅ License validated successfully!"
            
        except Exception as e:
            return False, f"🚫 License verification failed: {e}"
    
    def show_activation_instructions(self):
        """Show instructions for activation"""
        message = f"""
🚫 نظام المستشفى غير مُفَعَّل

لتفعيل النظام، قم بتشغيل ملف licenser.exe لإنشاء الترخيص

مسار الترخيص: {self.license_path}

        """
        return message

def main():
    app = QApplication(sys.argv)
    
    # Set application icon
    icon_path = resource_path("hospital_logo.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    # 🔒 CHECK LICENSE FIRST!
    print("🔐 Starting license validation...")
    license_checker = LicenseChecker()
    license_valid, license_message = license_checker.check_license()
    
    if not license_valid:
        # Show error message and exit
        error_msg = license_message + "\n\n" + license_checker.show_activation_instructions()
        
        msg_box = QMessageBox()
        msg_box.setWindowTitle("🚫 License Required")
        msg_box.setIcon(QMessageBox.Icon.Critical)
        msg_box.setText(error_msg)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        
        # Add custom styling - DARK THEME
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #1e1e1e;
                color: #f0f0f0;
                border: 1px solid #3c3c3c;
                border-radius: 8px;
            }
            QMessageBox QLabel {
                color: white;
                font-size: 13px;
                font-weight: normal;
            }
            QMessageBox QLabel#qt_msgbox_label {
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QMessageBox QPushButton {
                background-color: #404040;
                color: #ffffff;
                padding: 10px 20px;
                border: 1px solid #505050;
                border-radius: 5px;
                font-weight: bold;
                font-size: 13px;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #505050;
                border: 1px solid #606060;
            }
            QMessageBox QPushButton:pressed {
                background-color: #303030;
            }
            QMessageBox QPushButton:focus {
                border: 1px solid #e74c3c;
                outline: none;
            }
        """)
        
        msg_box.exec()
        
        print("❌ License check failed. Exiting...")
        sys.exit(1)
    
    # ✅ License is valid, continue with normal startup
    print("✅ License validated. Starting Hospital POS system...")
    
    # Initialize database
    db = Database()
    
    # Show authentication dialog
    auth = AuthManager(db)
    if auth.exec() == auth.DialogCode.Accepted:
        user = auth.get_authenticated_user()
        
        # Create and show the main window
        window = ModernHospitalPOS(db, user)
        window.show()
        
        sys.exit(app.exec())

if __name__ == "__main__":
    main()