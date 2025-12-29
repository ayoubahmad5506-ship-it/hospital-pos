# auth_hospital.py - Refined for Hospital POS
import sys
import os
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox, QComboBox)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

class AuthManager(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.authenticated_user = None
        
        # Apply dark theme
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: white;
            }
            QLineEdit {
                background-color: 30, 30, 30;
                color: 30, 30, 30;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 10px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #28a745;
                background-color: #353535;
            }
            QLineEdit::placeholder {
                color: #1e1e1e;
            }
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 12px;
                font-size: 16px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
        """)
        
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("تسجيل الدخول - نظام المستشفى")
        self.setFixedSize(500, 500)

        # Use resource_path for icon
        icon_path = resource_path("QIST logo.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)

        # Welcome text
        welcome_text = QLabel("نظام إدارة المستشفى")
        welcome_text.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 24px;
                font-weight: bold;
                text-align: center;
                padding: 15px;
                background-color: #1e1e1e;
                border-radius: 10px;
                border: 2px solid #C5E1A5;
                margin-bottom: 20px;
                border-color: #28a745
            }
        """)
        welcome_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(welcome_text)
        
        layout.addSpacing(10)

        # Username field
        username_layout = QHBoxLayout()
        username_label = QLabel("اسم المستخدم")
        username_label.setStyleSheet("font-size: 18px; font-weight: bold; color: white;")
        username_label.setFixedWidth(100)
        username_layout.addWidget(username_label)
        
        self.username_input = QLineEdit()
        self.username_input.setStyleSheet("""
            QLineEdit {
                font-size: 16px;
                padding: 12px;
                border: 2px solid #ccc;
                border-radius: 8px;
                background-color: #1e1e1e;
                color: white;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
            QLineEdit::placeholder {
                color: white;
            }
        """)
        self.username_input.setMinimumHeight(45)
        self.username_input.setPlaceholderText("أدخل اسم المستخدم")
        username_layout.addWidget(self.username_input)
        layout.addLayout(username_layout)
        
        layout.addSpacing(10)

        # Password field
        password_layout = QHBoxLayout()
        password_label = QLabel("كلمة المرور")
        password_label.setStyleSheet("font-size: 18px; font-weight: bold; color: white;")
        password_label.setFixedWidth(100)
        password_layout.addWidget(password_label)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setStyleSheet("""
            QLineEdit {
                font-size: 16px;
                padding: 12px;
                border: 2px solid #ccc;
                border-radius: 8px;
                background-color: #1e1e1e;
                color: white;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
            QLineEdit::placeholder {
                color: white;
            }
        """)
        self.password_input.setMinimumHeight(45)
        self.password_input.setPlaceholderText("أدخل كلمة المرور")
        password_layout.addWidget(self.password_input)
        layout.addLayout(password_layout)
        
        layout.addSpacing(25)
        
        # Login button
        login_btn = QPushButton("تسجيل الدخول")
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 15px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        login_btn.setMinimumHeight(60)
        login_btn.clicked.connect(self.authenticate)
        layout.addWidget(login_btn)
        
        layout.addSpacing(15)
        
        # Error message
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: red; font-size: 14px; text-align: center;")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)
        
        # Footer
        footer_label = QLabel("نظام إدارة المستشفى - الإصدار 3.0")
        footer_label.setStyleSheet("color: #666666; font-size: 12px; text-align: center; margin-top: 10px;")
        footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer_label)
        
        # Set focus to username field
        self.username_input.setFocus()
    
    def authenticate(self):
        username = self.username_input.text()
        password = self.password_input.text()
        
        if not username or not password:
            self.error_label.setText("يرجى إدخال اسم المستخدم وكلمة المرور")
            return
        
        # Get users from database
        users = self.db.execute_query("SELECT * FROM users")
        user = None
        
        for u in users:
            if u[1] == username and u[2] == password:
                user = {
                    'id': u[0],
                    'username': u[1],
                    'password': u[2],
                    'name': u[3] if len(u) > 3 else u[1],
                    'role': u[4] if len(u) > 4 else 'receptionist'
                }
                break
        
        if user:
            self.authenticated_user = user
            self.accept()
        else:
            self.error_label.setText("اسم المستخدم أو كلمة المرور غير صحيحة")
    
    def get_authenticated_user(self):
        return self.authenticated_user