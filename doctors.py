# doctors.py - Hospital POS
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QDialog, QLineEdit, QDoubleSpinBox, 
                            QMessageBox, QLabel, QDialogButtonBox, QFormLayout,
                            QSpinBox)
from PyQt6.QtCore import Qt

class DoctorsManager:
    def __init__(self, db):
        self.db = db
    
    def get_doctors(self):
        doctors = self.db.execute_query("SELECT * FROM doctors ORDER BY name")
        return [{
            'id': row[0],
            'name': row[1],
            'specialization': row[2],
            'phone': row[3],
            'consultation_fee': row[4],
            'current_cases': row[5],
            'total_cases_today': row[6],
            'last_reset_date': row[7]
        } for row in doctors]
    
    def add_doctor(self, name, specialization, phone, consultation_fee):
        current_date = datetime.now().strftime("%Y-%m-%d")
        self.db.execute_query(
            "INSERT INTO doctors (name, specialization, phone, consultation_fee, current_cases, total_cases_today, last_reset_date) VALUES (?, ?, ?, ?, 0, 0, ?)",
            (name, specialization, phone, consultation_fee, current_date)
        )
        return self.db.get_last_insert_id()
    
    def edit_doctor(self, doctor_id, name, specialization, phone, consultation_fee):
        self.db.execute_query(
            "UPDATE doctors SET name = ?, specialization = ?, phone = ?, consultation_fee = ? WHERE id = ?",
            (name, specialization, phone, consultation_fee, doctor_id)
        )
    
    def delete_doctor(self, doctor_id):
        # Check if doctor has visits
        visits = self.db.execute_query(
            "SELECT COUNT(*) FROM visits WHERE doctor_id = ?",
            (doctor_id,)
        )
        if visits[0][0] > 0:
            return False, "لا يمكن حذف الطبيب لأنه لديه زيارات مسجلة"
        
        self.db.execute_query("DELETE FROM doctors WHERE id = ?", (doctor_id,))
        return True, "تم حذف الطبيب بنجاح"
    
    def increment_doctor_cases(self, doctor_id):
        """Increment doctor's current cases and total cases for today"""
        # Check if we need to reset daily counters
        self.reset_daily_counters_if_needed()
        
        # Update current cases
        self.db.execute_query(
            "UPDATE doctors SET current_cases = current_cases + 1, total_cases_today = total_cases_today + 1 WHERE id = ?",
            (doctor_id,)
        )
    
    def decrement_doctor_cases(self, doctor_id):
        """Decrement doctor's current cases"""
        self.db.execute_query(
            "UPDATE doctors SET current_cases = GREATEST(current_cases - 1, 0) WHERE id = ?",
            (doctor_id,)
        )
    
    def reset_daily_counters_if_needed(self):
        """Reset daily counters if it's a new day"""
        today = datetime.now().strftime("%Y-%m-%d")
        doctors = self.get_doctors()
        
        for doctor in doctors:
            if doctor['last_reset_date'] != today:
                self.db.execute_query(
                    "UPDATE doctors SET current_cases = 0, total_cases_today = 0, last_reset_date = ? WHERE id = ?",
                    (today, doctor['id'])
                )
    
    def get_doctor_stats(self, doctor_id):
        """Get statistics for a specific doctor"""
        # Get today's visits
        today = datetime.now().strftime("%Y-%m-%d")
        today_visits = self.db.execute_query(
            "SELECT COUNT(*) FROM visits WHERE doctor_id = ? AND DATE(visit_date) = ?",
            (doctor_id, today)
        )
        
        # Get monthly visits
        current_month = datetime.now().strftime("%Y-%m")
        monthly_visits = self.db.execute_query(
            "SELECT COUNT(*) FROM visits WHERE doctor_id = ? AND strftime('%Y-%m', visit_date) = ?",
            (doctor_id, current_month)
        )
        
        # Get total revenue
        total_revenue = self.db.execute_query(
            "SELECT COALESCE(SUM(total_amount), 0) FROM visits WHERE doctor_id = ? AND status = 'completed'",
            (doctor_id,)
        )
        
        return {
            'today_visits': today_visits[0][0] if today_visits else 0,
            'monthly_visits': monthly_visits[0][0] if monthly_visits else 0,
            'total_revenue': total_revenue[0][0] if total_revenue else 0
        }

# Dialog for adding/editing doctors
class DoctorDialog(QDialog):
    def __init__(self, db, doctor_id=None):
        super().__init__()
        self.db = db
        self.doctor_id = doctor_id
        self.setup_ui()
    
    def setup_ui(self):
        title = "إضافة طبيب جديد" if self.doctor_id is None else "تعديل بيانات الطبيب"
        self.setWindowTitle(title)
        self.setFixedSize(450, 350)
        
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        # Name
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.name_input.setMinimumHeight(45)
        form_layout.addRow("اسم الطبيب:", self.name_input)
        
        # Specialization
        self.specialization_input = QLineEdit()
        self.specialization_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.specialization_input.setMinimumHeight(45)
        form_layout.addRow("التخصص:", self.specialization_input)
        
        # Phone
        self.phone_input = QLineEdit()
        self.phone_input.setStyleSheet("""
            QLineEdit {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QLineEdit:focus {
                border-color: #28a745;
            }
        """)
        self.phone_input.setMinimumHeight(45)
        form_layout.addRow("رقم الهاتف:", self.phone_input)
        
        # Consultation Fee
        self.fee_input = QDoubleSpinBox()
        self.fee_input.setRange(0, 10000)
        self.fee_input.setValue(50.0)
        self.fee_input.setPrefix("$")
        self.fee_input.setDecimals(2)
        self.fee_input.setStyleSheet("""
            QDoubleSpinBox {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
            }
            QDoubleSpinBox:focus {
                border-color: #28a745;
            }
        """)
        self.fee_input.setMinimumHeight(45)
        form_layout.addRow("رسوم الكشف:", self.fee_input)
        
        layout.addLayout(form_layout)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        ok_btn = QPushButton("حفظ")
        ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 12px 25px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 90px;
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
                padding: 12px 25px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(ok_btn)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
        
        # If editing, populate fields
        if self.doctor_id is not None:
            self.load_doctor_data()
    
    def load_doctor_data(self):
        doctors = self.db.execute_query("SELECT * FROM doctors WHERE id = ?", (self.doctor_id,))
        if doctors:
            doctor = doctors[0]
            self.name_input.setText(doctor[1])
            self.specialization_input.setText(doctor[2] if doctor[2] else "")
            self.phone_input.setText(doctor[3] if doctor[3] else "")
            self.fee_input.setValue(doctor[4] if doctor[4] else 50.0)
    
    def get_data(self):
        return {
            "name": self.name_input.text(),
            "specialization": self.specialization_input.text(),
            "phone": self.phone_input.text(),
            "consultation_fee": self.fee_input.value()
        }

# Doctor Statistics Dialog
class DoctorStatsDialog(QDialog):
    def __init__(self, db, doctor_id):
        super().__init__()
        self.db = db
        self.doctor_id = doctor_id
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("إحصائيات الطبيب")
        self.setFixedSize(400, 300)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        
        # Get doctor info
        doctors = self.db.execute_query("SELECT * FROM doctors WHERE id = ?", (self.doctor_id,))
        if not doctors:
            QMessageBox.warning(self, "خطأ", "الطبيب غير موجود")
            self.reject()
            return
        
        doctor = doctors[0]
        
        # Doctor info
        info_group = QLabel(f"الطبيب: {doctor[1]}\nالتخصص: {doctor[2]}")
        info_group.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #333333;
                padding: 10px;
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #dee2e6;
            }
        """)
        info_group.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_group)
        
        # Get statistics
        manager = DoctorsManager(self.db)
        stats = manager.get_doctor_stats(self.doctor_id)
        
        # Statistics
        stats_layout = QVBoxLayout()
        stats_layout.setSpacing(10)
        
        today_label = QLabel(f"الزيارات اليوم: {stats['today_visits']}")
        today_label.setStyleSheet("font-size: 14px; color: #28a745; font-weight: bold;")
        stats_layout.addWidget(today_label)
        
        monthly_label = QLabel(f"الزيارات الشهرية: {stats['monthly_visits']}")
        monthly_label.setStyleSheet("font-size: 14px; color: #007bff; font-weight: bold;")
        stats_layout.addWidget(monthly_label)
        
        revenue_label = QLabel(f"إجمالي الإيرادات: ${stats['total_revenue']:.2f}")
        revenue_label.setStyleSheet("font-size: 14px; color: #17a2b8; font-weight: bold;")
        stats_layout.addWidget(revenue_label)
        
        # Current cases (from doctor table)
        current_cases = QLabel(f"الحالات الحالية في الانتظار: {doctor[5]}")
        current_cases.setStyleSheet("font-size: 14px; color: #ffc107; font-weight: bold;")
        stats_layout.addWidget(current_cases)
        
        layout.addLayout(stats_layout)
        
        # Close button
        close_btn = QPushButton("إغلاق")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                margin-top: 20px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)