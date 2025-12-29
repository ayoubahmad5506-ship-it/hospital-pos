# contributors.py - Hospital POS (Suppliers + Employees)
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QDialog, QLineEdit, QDoubleSpinBox, QComboBox,
                            QMessageBox, QLabel, QDialogButtonBox, QFormLayout,
                            QGroupBox, QTextEdit, QDateEdit)
from PyQt6.QtCore import Qt, QDate

class ContributorsManager:
    def __init__(self, db):
        self.db = db
    
    def get_contributors(self, contributor_type=None):
        """Get all contributors or filter by type"""
        if contributor_type:
            query = "SELECT * FROM contributors WHERE type = ? ORDER BY name"
            params = (contributor_type,)
        else:
            query = "SELECT * FROM contributors ORDER BY type, name"
            params = ()
        
        contributors = self.db.execute_query(query, params)
        return [{
            'id': row[0],
            'name': row[1],
            'type': row[2],  # supplier or employee
            'contact': row[3],
            'balance': row[4],
            'salary': row[5],
            'last_payment_date': row[6],
            'notes': row[7]
        } for row in contributors]
    
    def add_contributor(self, name, contributor_type, contact, balance, salary, notes):
        self.db.execute_query(
            "INSERT INTO contributors (name, type, contact, balance, salary, last_payment_date, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, contributor_type, contact, balance, salary, None, notes)
        )
        return self.db.get_last_insert_id()
    
    def edit_contributor(self, contributor_id, name, contributor_type, contact, balance, salary, notes):
        self.db.execute_query(
            "UPDATE contributors SET name = ?, type = ?, contact = ?, balance = ?, salary = ?, notes = ? WHERE id = ?",
            (name, contributor_type, contact, balance, salary, notes, contributor_id)
        )
    
    def delete_contributor(self, contributor_id):
        self.db.execute_query("DELETE FROM contributors WHERE id = ?", (contributor_id,))
        return True, "تم حذف المساهم بنجاح"
    
    def pay_contributor(self, contributor_id, amount, payment_date=None):
        """Make a payment to a contributor"""
        contributors = self.db.execute_query("SELECT * FROM contributors WHERE id = ?", (contributor_id,))
        if not contributors:
            return False, "المساهم غير موجود"
        
        contributor = contributors[0]
        
        if contributor[2] == 'supplier':
            # For suppliers, deduct from balance
            if amount > contributor[4]:
                return False, "المبلغ المطلوب دفعه أكبر من الرصيد"
            
            new_balance = contributor[4] - amount
            self.db.execute_query(
                "UPDATE contributors SET balance = ?, last_payment_date = ? WHERE id = ?",
                (new_balance, payment_date or datetime.now().strftime('%Y-%m-%d'), contributor_id)
            )
            
            # Log as expense
            self.db.execute_query(
                "INSERT INTO expenses (amount, date, type, description, contributor_id) VALUES (?, ?, ?, ?, ?)",
                (-amount, payment_date or datetime.now().strftime('%Y-%m-%d'), 'supplier_payment', 
                 f"دفع مورد: {contributor[1]}", contributor_id)
            )
            
            # Auto-delete if balance is zero or negative
            if new_balance <= 0:
                self.db.execute_query("DELETE FROM contributors WHERE id = ?", (contributor_id,))
                return True, "تم الدفع بنجاح وتم حذف المورد لانتهاء الرصيد"
            
            return True, f"تم دفع ${amount:.2f} للمورد. الرصيد الجديد: ${new_balance:.2f}"
        
        elif contributor[2] == 'employee':
            # For employees, record salary payment
            self.db.execute_query(
                "UPDATE contributors SET last_payment_date = ? WHERE id = ?",
                (payment_date or datetime.now().strftime('%Y-%m-%d'), contributor_id)
            )
            
            # Log as expense
            self.db.execute_query(
                "INSERT INTO expenses (amount, date, type, description, contributor_id) VALUES (?, ?, ?, ?, ?)",
                (-amount, payment_date or datetime.now().strftime('%Y-%m-%d'), 'salary_payment', 
                 f"دفع راتب: {contributor[1]}", contributor_id)
            )
            
            return True, f"تم دفع راتب ${amount:.2f} للموظف"
        
        return False, "نوع المساهم غير معروف"
    
    def get_contributor_stats(self, contributor_type=None):
        """Get statistics for contributors"""
        if contributor_type:
            query = "SELECT COUNT(*), COALESCE(SUM(balance), 0), COALESCE(SUM(salary), 0) FROM contributors WHERE type = ?"
            params = (contributor_type,)
        else:
            query = "SELECT COUNT(*), COALESCE(SUM(balance), 0), COALESCE(SUM(salary), 0) FROM contributors"
            params = ()
        
        stats = self.db.execute_query(query, params)[0]
        return {
            'count': stats[0],
            'total_balance': stats[1],
            'total_salary': stats[2]
        }

# Dialog for adding/editing contributors
class ContributorDialog(QDialog):
    def __init__(self, db, contributor_id=None):
        super().__init__()
        self.db = db
        self.contributor_id = contributor_id
        self.setup_ui()
    
    def setup_ui(self):
        title = "إضافة مساهم جديد" if self.contributor_id is None else "تعديل بيانات المساهم"
        self.setWindowTitle(title)
        self.setFixedSize(500, 450)
        
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        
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
        form_layout.addRow("الاسم:", self.name_input)
        
        # Type
        self.type_combo = QComboBox()
        self.type_combo.addItems(["supplier", "employee"])
        self.type_combo.setStyleSheet("""
            QComboBox {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #28a745;
            }
            QComboBox::item {
                padding: 5px;
            }
        """)
        self.type_combo.currentTextChanged.connect(self.on_type_changed)
        form_layout.addRow("النوع:", self.type_combo)
        
        # Contact
        self.contact_input = QLineEdit()
        self.contact_input.setStyleSheet("""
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
        self.contact_input.setMinimumHeight(45)
        form_layout.addRow("معلومات التواصل:", self.contact_input)
        
        # Balance and Salary in one row
        balance_salary_layout = QHBoxLayout()
        
        # Balance (for suppliers)
        balance_label = QLabel("الرصيد:")
        balance_label.setFixedWidth(80)
        balance_salary_layout.addWidget(balance_label)
        
        self.balance_input = QDoubleSpinBox()
        self.balance_input.setRange(0, 1000000)
        self.balance_input.setValue(0)
        self.balance_input.setPrefix("$")
        self.balance_input.setDecimals(2)
        self.balance_input.setStyleSheet("""
            QDoubleSpinBox {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 120px;
            }
            QDoubleSpinBox:focus {
                border-color: #28a745;
            }
        """)
        balance_salary_layout.addWidget(self.balance_input)
        
        balance_salary_layout.addSpacing(20)
        
        # Salary (for employees)
        salary_label = QLabel("الراتب:")
        salary_label.setFixedWidth(80)
        balance_salary_layout.addWidget(salary_label)
        
        self.salary_input = QDoubleSpinBox()
        self.salary_input.setRange(0, 100000)
        self.salary_input.setValue(0)
        self.salary_input.setPrefix("$")
        self.salary_input.setDecimals(2)
        self.salary_input.setStyleSheet("""
            QDoubleSpinBox {
                font-size: 14px;
                padding: 10px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 120px;
            }
            QDoubleSpinBox:focus {
                border-color: #28a745;
            }
        """)
        balance_salary_layout.addWidget(self.salary_input)
        
        balance_salary_layout.addStretch()
        
        form_layout.addRow(balance_salary_layout)
        
        # Notes
        notes_label = QLabel("ملاحظات:")
        form_layout.addRow(notes_label)
        
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
        self.notes_input.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                padding: 10px;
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
        if self.contributor_id is not None:
            self.load_contributor_data()
    
    def on_type_changed(self, contributor_type):
        """Enable/disable fields based on contributor type"""
        if contributor_type == 'supplier':
            self.balance_input.setEnabled(True)
            self.salary_input.setEnabled(False)
            self.salary_input.setValue(0)
        elif contributor_type == 'employee':
            self.balance_input.setEnabled(False)
            self.balance_input.setValue(0)
            self.salary_input.setEnabled(True)
    
    def load_contributor_data(self):
        contributors = self.db.execute_query("SELECT * FROM contributors WHERE id = ?", (self.contributor_id,))
        if contributors:
            contributor = contributors[0]
            self.name_input.setText(contributor[1])
            
            contributor_type = contributor[2] if contributor[2] else "supplier"
            index = self.type_combo.findText(contributor_type)
            if index >= 0:
                self.type_combo.setCurrentIndex(index)
            
            self.contact_input.setText(contributor[3] if contributor[3] else "")
            self.balance_input.setValue(contributor[4] if contributor[4] else 0)
            self.salary_input.setValue(contributor[5] if contributor[5] else 0)
            self.notes_input.setPlainText(contributor[7] if contributor[7] else "")
            
            # Trigger type change to enable/disable fields
            self.on_type_changed(contributor_type)
    
    def get_data(self):
        return {
            "name": self.name_input.text(),
            "type": self.type_combo.currentText(),
            "contact": self.contact_input.text(),
            "balance": self.balance_input.value(),
            "salary": self.salary_input.value(),
            "notes": self.notes_input.toPlainText()
        }

# Payment Dialog
class PaymentDialog(QDialog):
    def __init__(self, db, contributor_id):
        super().__init__()
        self.db = db
        self.contributor_id = contributor_id
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("دفع مساهم")
        self.setFixedSize(400, 350)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        
        # Get contributor info
        contributors = self.db.execute_query("SELECT * FROM contributors WHERE id = ?", (self.contributor_id,))
        if not contributors:
            QMessageBox.warning(self, "خطأ", "المساهم غير موجود")
            self.reject()
            return
        
        contributor = contributors[0]
        
        # Contributor info
        info_text = f"{contributor[1]}\nالنوع: {contributor[2]}"
        info_label = QLabel(info_text)
        info_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #333333;
                padding: 15px;
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #dee2e6;
            }
        """)
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label)
        
        # Payment details based on type
        if contributor[2] == 'supplier':
            amount_label = QLabel(f"الرصيد الحالي: ${contributor[4]:.2f}")
            self.max_amount = contributor[4]
        else:  # employee
            amount_label = QLabel(f"الراتب الشهري: ${contributor[5]:.2f}")
            self.max_amount = contributor[5]
        
        amount_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #28a745;")
        amount_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(amount_label)
        
        # Amount
        amount_layout = QHBoxLayout()
        amount_title = QLabel("المبلغ:")
        amount_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        amount_title.setFixedWidth(80)
        amount_layout.addWidget(amount_title)
        
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, self.max_amount)
        self.amount_input.setValue(self.max_amount)
        self.amount_input.setPrefix("$")
        self.amount_input.setDecimals(2)
        self.amount_input.setStyleSheet("""
            QDoubleSpinBox {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 120px;
            }
            QDoubleSpinBox:focus {
                border-color: #28a745;
            }
        """)
        amount_layout.addWidget(self.amount_input)
        amount_layout.addStretch()
        layout.addLayout(amount_layout)
        
        # Payment date
        date_layout = QHBoxLayout()
        date_label = QLabel("تاريخ الدفع:")
        date_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        date_label.setFixedWidth(80)
        date_layout.addWidget(date_label)
        
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setStyleSheet("""
            QDateEdit {
                font-size: 14px;
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                min-width: 120px;
            }
            QDateEdit:focus {
                border-color: #28a745;
            }
        """)
        date_layout.addWidget(self.date_input)
        date_layout.addStretch()
        layout.addLayout(date_layout)
        
        # Notes
        notes_layout = QHBoxLayout()
        notes_label = QLabel("ملاحظات:")
        notes_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        notes_label.setFixedWidth(80)
        notes_layout.addWidget(notes_label)
        
        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("ملاحظات إضافية عن الدفع...")
        self.notes_input.setStyleSheet("""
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
        notes_layout.addWidget(self.notes_input)
        notes_layout.addStretch()
        layout.addLayout(notes_layout)
        
        # Warning for supplier auto-delete
        if contributor[2] == 'supplier' and self.amount_input.value() >= contributor[4]:
            warning_label = QLabel("⚠️ سيتم حذف المورد بعد الدفع الكامل!")
            warning_label.setStyleSheet("color: red; font-weight: bold;")
            warning_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(warning_label)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        pay_btn = QPushButton("دفع")
        pay_btn.setStyleSheet("""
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
        pay_btn.clicked.connect(self.process_payment)
        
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
        
        buttons_layout.addWidget(pay_btn)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
    
    def process_payment(self):
        amount = self.amount_input.value()
        payment_date = self.date_input.date().toString("yyyy-MM-dd")
        notes = self.notes_input.text()
        
        if amount <= 0:
            QMessageBox.warning(self, "تحذير", "يرجى إدخال مبلغ صحيح")
            return
        
        manager = ContributorsManager(self.db)
        success, message = manager.pay_contributor(self.contributor_id, amount, payment_date)
        
        if success:
            QMessageBox.information(self, "نجاح", message)
            self.accept()
        else:
            QMessageBox.warning(self, "خطأ", message)