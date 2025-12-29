# patients.py - Hospital POS
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QDialog, QLineEdit, QSpinBox, QComboBox,
                            QMessageBox, QLabel, QDialogButtonBox, QFormLayout,
                            QTextEdit)
from PyQt6.QtCore import Qt

class PatientsManager:
    def __init__(self, db):
        self.db = db
    
    def get_patients(self):
        patients = self.db.execute_query("SELECT * FROM patients ORDER BY created_date DESC")
        return [{
            'id': row[0],
            'name': row[1],
            'phone': row[2],
            'age': row[3],
            'gender': row[4],
            'address': row[5],
            'created_date': row[6],
            'notes': row[7]
        } for row in patients]
    
    def add_patient(self, name, phone, age, gender, address, notes):
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query(
            "INSERT INTO patients (name, phone, age, gender, address, created_date, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, phone, age, gender, address, current_date, notes)
        )
        return self.db.get_last_insert_id()
    
    def edit_patient(self, patient_id, name, phone, age, gender, address, notes):
        self.db.execute_query(
            "UPDATE patients SET name = ?, phone = ?, age = ?, gender = ?, address = ?, notes = ? WHERE id = ?",
            (name, phone, age, gender, address, notes, patient_id)
        )
    
    def delete_patient(self, patient_id):
        # Check if patient has visits
        visits = self.db.execute_query(
            "SELECT COUNT(*) FROM visits WHERE patient_id = ?",
            (patient_id,)
        )
        if visits[0][0] > 0:
            return False, "لا يمكن حذف المريض لأنه لديه زيارات مسجلة"
        
        self.db.execute_query("DELETE FROM patients WHERE id = ?", (patient_id,))
        return True, "تم حذف المريض بنجاح"
    
    def search_patients(self, search_term):
        """Search patients by name or phone"""
        query = """
            SELECT * FROM patients 
            WHERE name LIKE ? OR phone LIKE ?
            ORDER BY created_date DESC
        """
        return self.db.execute_query(query, (f"%{search_term}%", f"%{search_term}%"))
    
    def get_patient_visits(self, patient_id):
        """Get all visits for a specific patient"""
        query = """
            SELECT v.*, d.name as doctor_name 
            FROM visits v
            LEFT JOIN doctors d ON v.doctor_id = d.id
            WHERE v.patient_id = ?
            ORDER BY v.visit_date DESC
        """
        return self.db.execute_query(query, (patient_id,))

# Dialog for adding/editing patients
class PatientDialog(QDialog):
    def __init__(self, db, patient_id=None):
        super().__init__()
        self.db = db
        self.patient_id = patient_id
        
        # Apply dark theme
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: white;
            }
            QLineEdit, QSpinBox, QComboBox, QTextEdit {
                background-color: #2d2d2d;
                color: white;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
                min-height: 40px;
            }
            QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QTextEdit:focus {
                border-color: #28a745;
                background-color: #353535;
            }
            QPushButton {
                min-height: 45px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                border: none;
                min-width: 100px;
            }
        """)
        
        self.setup_ui()
        title = "إضافة مريض جديد" if self.patient_id is None else "تعديل بيانات المريض"
        self.setWindowTitle(title)
        self.setFixedSize(500, 500)
        
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        # Name
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.name_input.setMinimumHeight(40)
        form_layout.addRow("اسم المريض:", self.name_input)
        
        # Phone
        self.phone_input = QLineEdit()
        self.phone_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.phone_input.setMinimumHeight(40)
        form_layout.addRow("رقم الهاتف:", self.phone_input)
        
        # Age and Gender in one row
        age_gender_layout = QHBoxLayout()
        
        # Age
        age_label = QLabel("العمر:")
        age_label.setFixedWidth(60)
        age_gender_layout.addWidget(age_label)
        
        self.age_input = QSpinBox()
        self.age_input.setRange(0, 120)
        self.age_input.setValue(30)
        self.age_input.setStyleSheet("""
            QSpinBox {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QSpinBox:focus {
                border-color: #28a745;
            }
        """)
        age_gender_layout.addWidget(self.age_input)
        
        age_gender_layout.addSpacing(20)
        
        # Gender
        gender_label = QLabel("الجنس:")
        gender_label.setFixedWidth(60)
        age_gender_layout.addWidget(gender_label)
        
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["ذكر", "أنثى"])
        self.gender_combo.setStyleSheet("""
            QComboBox {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 100px;
            }
            QComboBox:focus {
                border-color: #28a745;
            }
        """)
        age_gender_layout.addWidget(self.gender_combo)
        
        age_gender_layout.addStretch()
        
        form_layout.addRow(age_gender_layout)
        
        # Address
        self.address_input = QLineEdit()
        self.address_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.address_input.setMinimumHeight(40)
        form_layout.addRow("العنوان:", self.address_input)
        
        # Notes
        notes_label = QLabel("ملاحظات:")
        form_layout.addRow(notes_label)
        
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(100)
        self.notes_input.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QTextEdit:focus {
                border-color: #28a745;
            }
        """)
        form_layout.addRow(self.notes_input)
        
        layout.addLayout(form_layout)
        
        # Buttons
        buttons = QHBoxLayout()
        buttons.addStretch()
        
        ok_btn = QPushButton("حفظ")
        ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        ok_btn.clicked.connect(self.accept)
        
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        buttons.addWidget(ok_btn)
        buttons.addWidget(cancel_btn)
        
        layout.addLayout(buttons)
        
        # If editing, populate fields
        if self.patient_id is not None:
            self.load_patient_data()
    
    def load_patient_data(self):
        patients = self.db.execute_query("SELECT * FROM patients WHERE id = ?", (self.patient_id,))
        if patients:
            patient = patients[0]
            self.name_input.setText(patient[1])
            self.phone_input.setText(patient[2] if patient[2] else "")
            self.age_input.setValue(patient[3] if patient[3] else 30)
            
            gender = patient[4] if patient[4] else "ذكر"
            index = self.gender_combo.findText(gender)
            if index >= 0:
                self.gender_combo.setCurrentIndex(index)
            
            self.address_input.setText(patient[5] if patient[5] else "")
            self.notes_input.setPlainText(patient[7] if patient[7] else "")
    
    def get_data(self):
        return {
            "name": self.name_input.text(),
            "phone": self.phone_input.text(),
            "age": self.age_input.value(),
            "gender": self.gender_combo.currentText(),
            "address": self.address_input.text(),
            "notes": self.notes_input.toPlainText()
        }

# Patient Search Dialog
class PatientSearchDialog(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.selected_patient = None
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("بحث عن مريض")
        self.setFixedSize(800, 500)
        
        layout = QVBoxLayout(self)
        
        # Search bar
        search_layout = QHBoxLayout()
        search_label = QLabel("بحث:")
        search_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        search_layout.addWidget(search_label)
        
        self.search_input = QLineEdit()
        self.search_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.search_input.setMinimumHeight(40)
        self.search_input.textChanged.connect(self.search_patients)
        search_layout.addWidget(self.search_input)
        
        layout.addLayout(search_layout)
        
        # Patients table
        self.patients_table = QTableWidget()
        self.patients_table.setColumnCount(6)
        self.patients_table.setHorizontalHeaderLabels(["ID", "الاسم", "الهاتف", "العمر", "الجنس", "تاريخ التسجيل"])
        self.patients_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.patients_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.patients_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.patients_table.doubleClicked.connect(self.select_patient)
        layout.addWidget(self.patients_table)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        select_btn = QPushButton("اختيار")
        select_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        select_btn.clicked.connect(self.select_current_patient)
        
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(select_btn)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
        
        # Load all patients initially
        self.load_all_patients()
    
    def load_all_patients(self):
        patients_manager = PatientsManager(self.db)
        patients = patients_manager.get_patients()
        self.display_patients(patients)
    
    def search_patients(self):
        search_term = self.search_input.text()
        patients_manager = PatientsManager(self.db)
        
        if search_term:
            results = patients_manager.search_patients(search_term)
            patients = [{
                'id': row[0],
                'name': row[1],
                'phone': row[2],
                'age': row[3],
                'gender': row[4],
                'created_date': row[6]
            } for row in results]
        else:
            patients = patients_manager.get_patients()
        
        self.display_patients(patients)
    
    def display_patients(self, patients):
        self.patients_table.setRowCount(len(patients))
        
        for i, patient in enumerate(patients):
            self.patients_table.setItem(i, 0, QTableWidgetItem(str(patient['id'])))
            self.patients_table.setItem(i, 1, QTableWidgetItem(patient['name']))
            self.patients_table.setItem(i, 2, QTableWidgetItem(patient.get('phone', '')))
            self.patients_table.setItem(i, 3, QTableWidgetItem(str(patient.get('age', ''))))
            self.patients_table.setItem(i, 4, QTableWidgetItem(patient.get('gender', '')))
            self.patients_table.setItem(i, 5, QTableWidgetItem(patient.get('created_date', '')))
    
    def select_current_patient(self):
        selected_row = self.patients_table.currentRow()
        if selected_row >= 0:
            patient_id = int(self.patients_table.item(selected_row, 0).text())
            patient_name = self.patients_table.item(selected_row, 1).text()
            self.selected_patient = {'id': patient_id, 'name': patient_name}
            self.accept()
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض من القائمة")
    
    def select_patient(self, index):
        patient_id = int(self.patients_table.item(index.row(), 0).text())
        patient_name = self.patients_table.item(index.row(), 1).text()
        self.selected_patient = {'id': patient_id, 'name': patient_name}
        self.accept()
    
    def get_selected_patient(self):
        return self.selected_patient