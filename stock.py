# stock.py - Hospital POS Stock Management (UPDATED)
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QDialog, QLineEdit, QSpinBox, QComboBox,
                            QMessageBox, QLabel, QDialogButtonBox, QFormLayout,
                            QGroupBox, QTextEdit)
from PyQt6.QtCore import Qt

class StockManager:
    def __init__(self, db):
        self.db = db
    
    def get_stock_items(self):
        stock = self.db.execute_query("SELECT * FROM stock ORDER BY item_name")
        return [{
            'id': row[0],
            'item_name': row[1] or '',
            'category': row[2] or '',
            'quantity': row[3] or 0,
            'unit': row[4] or '',
            'minimum_quantity': row[5] or 0,
            'last_updated': row[6] or '',
            'notes': row[7] or ''
        } for row in stock]
    
    def add_stock_item(self, item_name, category, quantity, unit, minimum_quantity, notes):
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query(
            "INSERT INTO stock (item_name, category, quantity, unit, minimum_quantity, last_updated, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (item_name, category, quantity, unit, minimum_quantity, current_date, notes)
        )
        return self.db.get_last_insert_id()
    
    def edit_stock_item(self, item_id, item_name, category, quantity, unit, minimum_quantity, notes):
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.execute_query(
            "UPDATE stock SET item_name = ?, category = ?, quantity = ?, unit = ?, minimum_quantity = ?, last_updated = ?, notes = ? WHERE id = ?",
            (item_name, category, quantity, unit, minimum_quantity, current_date, notes, item_id)
        )
    
    def delete_stock_item(self, item_id):
        # Check if item is used in visits
        visits = self.db.execute_query(
            "SELECT COUNT(*) FROM visit_items WHERE stock_item_id = ?",
            (item_id,)
        )
        if visits and visits[0][0] > 0:
            return False, "لا يمكن حذف المادة لأنها مستخدمة في زيارات سابقة"
        
        self.db.execute_query("DELETE FROM stock WHERE id = ?", (item_id,))
        return True, "تم حذف المادة بنجاح"
        
    def update_stock_quantity(self, item_id, quantity_change, reason=""):
        """Update stock quantity and record transaction"""
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            
            # Update stock quantity
            cursor.execute("""
                UPDATE stock 
                SET quantity = quantity + ?, 
                    last_updated = ?
                WHERE id = ?
            """, (quantity_change, datetime.now().strftime('%Y-%m-%d'), item_id))
            
            # Record transaction
            cursor.execute("""
                INSERT INTO stock_transactions (stock_item_id, quantity_change, reason, transaction_date) 
                VALUES (?, ?, ?, ?)
            """, (item_id, quantity_change, reason, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            
            conn.commit()
            conn.close()
            return True, "تم تحديث المخزون بنجاح"
        except Exception as e:
            return False, f"خطأ في تحديث المخزون: {str(e)}"
    
    def get_low_stock_items(self):
        """Get items with quantity below minimum"""
        query = """
            SELECT * FROM stock 
            WHERE quantity <= minimum_quantity 
            ORDER BY quantity ASC
        """
        results = self.db.execute_query(query)
        return [{
            'id': row[0],
            'item_name': row[1] or '',
            'category': row[2] or '',
            'quantity': row[3] or 0,
            'minimum_quantity': row[5] or 0,
            'unit': row[4] or ''
        } for row in results]
    
    def get_stock_transactions(self, item_id=None):
        """Get stock transaction history"""
        if item_id:
            query = """
                SELECT st.*, s.item_name 
                FROM stock_transactions st
                JOIN stock s ON st.stock_item_id = s.id
                WHERE st.stock_item_id = ?
                ORDER BY st.transaction_date DESC
            """
            params = (item_id,)
        else:
            query = """
                SELECT st.*, s.item_name 
                FROM stock_transactions st
                JOIN stock s ON st.stock_item_id = s.id
                ORDER BY st.transaction_date DESC
                LIMIT 100
            """
            params = ()
        
        results = self.db.execute_query(query, params)
        return [{
            'id': row[0],
            'stock_item_id': row[1],
            'item_name': row[6] or '',
            'quantity_change': row[2] or 0,
            'reason': row[3] or '',
            'transaction_date': row[4] or ''
        } for row in results]
    
    def return_stock_item(self, item_id, quantity, reason=""):
        """Return stock item (for refunds)"""
        return self.update_stock_quantity(item_id, quantity, reason)

# Dialog for adding/editing stock items
class StockItemDialog(QDialog):
    def __init__(self, db, item_id=None):
        super().__init__()
        self.db = db
        self.item_id = item_id
        self.setup_ui()
    
    def setup_ui(self):
        title = "إضافة مادة جديدة" if self.item_id is None else "تعديل بيانات المادة"
        self.setWindowTitle(title)
        self.setFixedSize(500, 450)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: white;
            }
            QLineEdit, QTextEdit, QSpinBox, QComboBox {
                background-color: #2d2d2d;
                color: white;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
            }
            QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus {
                border-color: #28a745;
            }
            QPushButton {
                background-color: #404040;
                color: white;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px 16px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #505050;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        
        # Item Name
        self.name_input = QLineEdit()
        self.name_input.setMinimumHeight(45)
        form_layout.addRow("اسم المادة:", self.name_input)
        
        # Category
        self.category_input = QComboBox()
        self.category_input.setEditable(True)
        self.category_input.addItems(["أدوية", "مستهلكات طبية", "أجهزة", "مواد تعقيم", "أخرى"])
        self.category_input.setMinimumHeight(45)
        form_layout.addRow("الفئة:", self.category_input)
        
        # Quantity and Unit in one row
        quantity_layout = QHBoxLayout()
        
        # Quantity
        quantity_label = QLabel("الكمية:")
        quantity_label.setFixedWidth(80)
        quantity_layout.addWidget(quantity_label)
        
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(0, 1000000)
        self.quantity_input.setValue(0)
        quantity_layout.addWidget(self.quantity_input)
        
        quantity_layout.addSpacing(20)
        
        # Unit
        unit_label = QLabel("الوحدة:")
        unit_label.setFixedWidth(80)
        quantity_layout.addWidget(unit_label)
        
        self.unit_input = QComboBox()
        self.unit_input.setEditable(True)
        self.unit_input.addItems(["قطعة", "علبة", "زوج", "لتر", "كيلو", "متر"])
        quantity_layout.addWidget(self.unit_input)
        
        quantity_layout.addStretch()
        
        form_layout.addRow(quantity_layout)
        
        # Minimum Quantity
        self.min_quantity_input = QSpinBox()
        self.min_quantity_input.setRange(0, 10000)
        self.min_quantity_input.setValue(10)
        self.min_quantity_input.setMinimumHeight(45)
        form_layout.addRow("الحد الأدنى للتنبيه:", self.min_quantity_input)
        
        # Notes
        notes_label = QLabel("ملاحظات:")
        form_layout.addRow(notes_label)
        
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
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
                font-weight: bold;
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
                font-weight: bold;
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
        if self.item_id is not None:
            self.load_item_data()
    
    def load_item_data(self):
        items = self.db.execute_query("SELECT * FROM stock WHERE id = ?", (self.item_id,))
        if items:
            item = items[0]
            self.name_input.setText(item[1] or "")
            
            category = item[2] if item[2] else "أخرى"
            index = self.category_input.findText(category)
            if index >= 0:
                self.category_input.setCurrentIndex(index)
            else:
                self.category_input.setCurrentText(category)
            
            self.quantity_input.setValue(item[3] if item[3] else 0)
            
            unit = item[4] if item[4] else "قطعة"
            unit_index = self.unit_input.findText(unit)
            if unit_index >= 0:
                self.unit_input.setCurrentIndex(unit_index)
            else:
                self.unit_input.setCurrentText(unit)
            
            self.min_quantity_input.setValue(item[5] if item[5] else 10)
            self.notes_input.setPlainText(item[7] if item[7] else "")
    
    def get_data(self):
        return {
            "item_name": self.name_input.text(),
            "category": self.category_input.currentText(),
            "quantity": self.quantity_input.value(),
            "unit": self.unit_input.currentText(),
            "minimum_quantity": self.min_quantity_input.value(),
            "notes": self.notes_input.toPlainText()
        }

# Stock Adjustment Dialog
class StockAdjustmentDialog(QDialog):
    def __init__(self, db, item_id):
        super().__init__()
        self.db = db
        self.item_id = item_id
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("تعديل كمية المخزون")
        self.setFixedSize(400, 300)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e1e;
            }
            QLabel {
                color: white;
            }
            QLineEdit, QSpinBox, QComboBox {
                background-color: #2d2d2d;
                color: white;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
            }
            QPushButton {
                background-color: #404040;
                color: white;
                border: 1px solid #505050;
                border-radius: 5px;
                padding: 8px 16px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #505050;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        
        # Get item info
        items = self.db.execute_query("SELECT * FROM stock WHERE id = ?", (self.item_id,))
        if not items:
            QMessageBox.warning(self, "خطأ", "المادة غير موجودة")
            self.reject()
            return
        
        item = items[0]
        
        # Item info
        info_label = QLabel(f"المادة: {item[1]}\nالكمية الحالية: {item[3]} {item[4]}")
        info_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 15px;
                background-color: #2d2d2d;
                border-radius: 8px;
                border: 1px solid #505050;
            }
        """)
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label)
        
        # Adjustment type
        type_layout = QHBoxLayout()
        type_label = QLabel("نوع التعديل:")
        type_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        type_layout.addWidget(type_label)
        
        self.adjustment_type = QComboBox()
        self.adjustment_type.addItems(["إضافة", "خصم"])
        type_layout.addWidget(self.adjustment_type)
        type_layout.addStretch()
        layout.addLayout(type_layout)
        
        # Quantity
        quantity_layout = QHBoxLayout()
        quantity_label = QLabel("الكمية:")
        quantity_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        quantity_label.setFixedWidth(80)
        quantity_layout.addWidget(quantity_label)
        
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(1, 10000)
        self.quantity_input.setValue(1)
        quantity_layout.addWidget(self.quantity_input)
        quantity_layout.addStretch()
        layout.addLayout(quantity_layout)
        
        # Reason
        reason_layout = QHBoxLayout()
        reason_label = QLabel("السبب:")
        reason_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        reason_label.setFixedWidth(80)
        reason_layout.addWidget(reason_label)
        
        self.reason_input = QLineEdit()
        self.reason_input.setPlaceholderText("مثال: شراء جديد، استهلاك، هالك...")
        reason_layout.addWidget(self.reason_input)
        reason_layout.addStretch()
        layout.addLayout(reason_layout)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        apply_btn = QPushButton("تطبيق")
        apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        apply_btn.clicked.connect(self.apply_adjustment)
        
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(apply_btn)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
    
    def apply_adjustment(self):
        quantity = self.quantity_input.value()
        reason = self.reason_input.text()
        adjustment_type = self.adjustment_type.currentText()
        
        if not reason:
            QMessageBox.warning(self, "تحذير", "يرجى إدخال سبب التعديل")
            return
        
        # Convert to negative if deduction
        if adjustment_type == "خصم":
            quantity = -quantity
        
        manager = StockManager(self.db)
        success, message = manager.update_stock_quantity(self.item_id, quantity, reason)
        
        if success:
            QMessageBox.information(self, "نجاح", message)
            self.accept()
        else:
            QMessageBox.warning(self, "خطأ", message)