# ModernHospitalPOS.py - HOSPITAL POS MAIN WINDOW (DARK THEME UPDATED)
import sys, os, json, csv
from PyQt6.QtWidgets import *
from PyQt6.QtGui import QIcon, QPixmap, QColor, QFont
from PyQt6.QtCore import Qt, QDate, QSize
from datetime import datetime, timedelta
from patients import PatientsManager, PatientDialog, PatientSearchDialog
from doctors import DoctorsManager, DoctorDialog, DoctorStatsDialog
from stock import StockManager, StockItemDialog, StockAdjustmentDialog
from contributors import ContributorsManager, ContributorDialog, PaymentDialog
from telegram_hospital import TelegramExporter
from reports import ReportsManager

#==========================ICONS==========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
magnifying_glass = os.path.join(BASE_DIR, "magnifying-glass.png")
trash_can = os.path.join(BASE_DIR, "trash-can.png")
telegram = os.path.join(BASE_DIR, "telegram.png")
credit_card = os.path.join(BASE_DIR, "credit-card.png")
money = os.path.join(BASE_DIR, "money.png")
doctor = os.path.join(BASE_DIR, "doctor.png")
cancel = os.path.join(BASE_DIR, "cancel.png")
#=========================================================

def resource_path(relative_path):
    try: base_path = sys._MEIPASS
    except: base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class ModernHospitalPOS(QMainWindow):
    def __init__(self, db, user):
        super().__init__()
        self.db, self.user = db, user
        self.patients_manager = PatientsManager(db)
        self.doctors_manager = DoctorsManager(db)
        self.stock_manager = StockManager(db)
        self.contributors_manager = ContributorsManager(db)
        self.reports_manager = ReportsManager(db)
        self.telegram = TelegramExporter(db)
        self.current_patient = self.current_doctor = None
        self.current_visit_items = []
        self.setup_ui()
        self.load_data()
        self.check_user_permissions()

    def setup_ui(self):
        self.setWindowTitle("نظام إدارة المستشفى")
        self.setGeometry(100, 100, 1400, 800)
        icon_path = resource_path("hospital_logo.ico")
        if os.path.exists(icon_path): self.setWindowIcon(QIcon(icon_path))
        
        # Apply dark theme with compact CSS
        self.setStyleSheet("""
            QMainWindow{background-color:#1e1e1e} QWidget{background-color:#1e1e1e;color:white} QLabel{color:white}
            QLineEdit{background-color:#2d2d2d;color:white;border:1px solid #505050;border-radius:5px;padding:8px;font-size:14px}
            QLineEdit:focus{border-color:#28a745;background-color:#353535} QLineEdit:read-only{background-color:#353535;color:#cccccc}
            QLineEdit::placeholder{color:#999999} QPushButton{background-color:#404040;color:white;border:1px solid #505050;border-radius:5px;padding:8px 16px;font-size:14px}
            QPushButton:hover{background-color:#505050;border-color:#666666} QPushButton:pressed{background-color:#606060}
            QComboBox{background-color:#2d2d2d;color:white;border:1px solid #505050;border-radius:5px;padding:8px;font-size:14px}
            QComboBox:hover{background-color:#353535} QComboBox:focus{border-color:#28a745}
            QComboBox QAbstractItemView{background-color:#2d2d2d;color:white;selection-background-color:#28a745;selection-color:white;border:1px solid #505050}
            QGroupBox{color:white;font-weight:bold;border:1px solid #505050;border-radius:5px;margin-top:10px}
            QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 5px;color:#28a745}
            QTableWidget{background-color:#2d2d2d;alternate-background-color:#252525;color:white;gridline-color:#505050;border:1px solid #505050;border-radius:5px;selection-background-color:#28a745;selection-color:white}
            QHeaderView::section{background-color:#404040;color:white;padding:8px;border:1px solid #505050;font-weight:bold}
            QTableWidget::item{padding:8px} QDoubleSpinBox, QSpinBox{background-color:#2d2d2d;color:white;border:1px solid #505050;border-radius:5px;padding:8px;font-size:14px}
            QDoubleSpinBox:focus, QSpinBox:focus{border-color:#28a745} QTabWidget::pane{border:1px solid #505050;background-color:#2d2d2d;border-radius:5px}
            QTabBar::tab{background-color:#404040;color:#cccccc;padding:10px 20px;margin:2px;border:1px solid #505050;border-bottom:none;border-top-left-radius:5px;border-top-right-radius:5px;font-weight:bold;font-size:13px;min-height:30px}
            QTabBar::tab:selected{background-color:#28a745;color:white;border-color:#28a745} QTabBar::tab:hover:!selected{background-color:#505050}
            QTextEdit{background-color:#2d2d2d;color:white;border:1px solid #505050;border-radius:5px;padding:10px;font-size:14px}
            QScrollBar:vertical{background-color:#2d2d2d;width:12px;border-radius:6px} QScrollBar::handle:vertical{background-color:#505050;border-radius:6px;min-height:20px}
            QScrollBar::handle:vertical:hover{background-color:#606060} QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical{border:none;background:none}
            QStatusBar{background-color:#2d2d2d;color:white;border-top:1px solid #505050;padding:5px}
        """)
        
        # CENTRAL WIDGET
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # LEFT PANEL - VISIT ENTRY
        left_panel = QWidget()
        left_panel.setFixedWidth(420)
        left_panel.setStyleSheet("background-color:#2d2d2d;border-radius:5px;border:1px solid #505050")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(10)
        left_layout.setContentsMargins(15, 15, 15, 15)
        
        # PATIENT SECTION
        patient_group = QGroupBox("بيانات المريض")
        patient_layout = QVBoxLayout(patient_group)
        patient_layout.setSpacing(8)
        patient_row = QHBoxLayout()
        patient_row.setSpacing(5)
        search_btn = QToolButton()
        search_btn.setIcon(QIcon(magnifying_glass))
        search_btn.setIconSize(QSize(20,20))
        search_btn.setToolTip("بحث عن مريض")
        search_btn.setFixedSize(40,40)
        search_btn.clicked.connect(self.search_patient)
        patient_row.addWidget(search_btn)
        self.patient_name_input = QLineEdit()
        self.patient_name_input.setReadOnly(True)
        self.patient_name_input.setMinimumHeight(40)
        self.patient_name_input.setPlaceholderText("اختر مريضاً...")
        patient_row.addWidget(self.patient_name_input)
        self.patient_phone_input = QLineEdit()
        self.patient_phone_input.setReadOnly(True)
        self.patient_phone_input.setFixedWidth(150)
        self.patient_phone_input.setMinimumHeight(40)
        self.patient_phone_input.setPlaceholderText("الهاتف...")
        patient_row.addWidget(self.patient_phone_input)
        patient_layout.addLayout(patient_row)
        left_layout.addWidget(patient_group)
        
        # DOCTOR SECTION
        doctor_group = QGroupBox("الطبيب المعالج")
        doctor_layout = QVBoxLayout(doctor_group)
        doctor_layout.setSpacing(8)
        doctor_row = QHBoxLayout()
        doctor_row.setSpacing(5)
        doctor_search_btn = QToolButton()
        doctor_search_btn.setIcon(QIcon(doctor))
        doctor_search_btn.setIconSize(QSize(20,20))
        doctor_search_btn.setToolTip("اختر طبيباً")
        doctor_search_btn.setFixedSize(40,40)
        doctor_search_btn.clicked.connect(self.select_doctor)
        doctor_row.addWidget(doctor_search_btn)
        self.doctor_combo = QComboBox()
        self.doctor_combo.setMinimumHeight(40)
        self.doctor_combo.currentIndexChanged.connect(self.on_doctor_changed)
        doctor_row.addWidget(self.doctor_combo)
        cases_label = QLabel("الحالات:")
        cases_label.setFixedWidth(50)
        self.current_cases_label = QLabel("0")
        self.current_cases_label.setFixedWidth(60)
        self.current_cases_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        doctor_row.addWidget(cases_label)
        doctor_row.addWidget(self.current_cases_label)
        doctor_layout.addLayout(doctor_row)
        left_layout.addWidget(doctor_group)
        
        # CASE DETAILS
        case_group = QGroupBox("تفاصيل الزيارة")
        case_layout = QVBoxLayout(case_group)
        case_layout.setSpacing(8)
        case_row = QHBoxLayout()
        case_row.setSpacing(5)
        case_label = QLabel("الحالة:")
        case_label.setFixedWidth(60)
        case_row.addWidget(case_label)
        self.case_input = QLineEdit()
        self.case_input.setMinimumHeight(40)
        self.case_input.setPlaceholderText("وصف الحالة...")
        case_row.addWidget(self.case_input)
        case_layout.addLayout(case_row)
        price_material_row = QHBoxLayout()
        price_material_row.setSpacing(10)
        price_layout = QVBoxLayout()
        price_label = QLabel("المبلغ:")
        price_layout.addWidget(price_label)
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(-10000, 10000)
        self.price_input.setValue(50.0)
        self.price_input.setPrefix("$")
        self.price_input.setDecimals(2)
        self.price_input.setMinimumHeight(40)
        price_layout.addWidget(self.price_input)
        price_material_row.addLayout(price_layout)
        material_layout = QVBoxLayout()
        material_label = QLabel("المواد:")
        material_layout.addWidget(material_label)
        self.material_combo = QComboBox()
        self.material_combo.addItem("لا شيء")
        self.material_combo.setMinimumHeight(40)
        material_layout.addWidget(self.material_combo)
        price_material_row.addLayout(material_layout)
        case_layout.addLayout(price_material_row)
        add_btn = QPushButton("إضافة للزيارة")
        add_btn.setMinimumHeight(45)
        add_btn.clicked.connect(self.add_to_visit)
        case_layout.addWidget(add_btn)
        left_layout.addWidget(case_group)
        
        # CURRENT VISIT ITEMS
        items_group = QGroupBox("عناصر الزيارة الحالية")
        items_layout = QVBoxLayout(items_group)
        items_layout.setSpacing(8)
        self.visit_items_table = QTableWidget()
        self.visit_items_table.setColumnCount(5)
        self.visit_items_table.setHorizontalHeaderLabels(["النوع", "الوصف", "المواد", "المبلغ", "إجراء"])
        self.visit_items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        items_layout.addWidget(self.visit_items_table)
        self.visit_total_label = QLabel("المجموع: $0.00")
        self.visit_total_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        items_layout.addWidget(self.visit_total_label)
        left_layout.addWidget(items_group)
        
        # PAYMENT OPTIONS
        payment_group = QGroupBox("خيارات الدفع")
        payment_layout = QVBoxLayout(payment_group)
        payment_layout.setSpacing(10)
        payment_method_layout = QVBoxLayout()
        payment_method_label = QLabel("طريقة الدفع:")
        payment_method_layout.addWidget(payment_method_label)
        self.payment_method_group = QButtonGroup()
        self.payment_method_group.setExclusive(True)
        payment_methods = ["نقدي", "بطاقة", "استرجاع"]
        payment_buttons_layout = QHBoxLayout()
        for i, method in enumerate(payment_methods):
            toggle_btn = QPushButton(method)
            toggle_btn.setCheckable(True)
            toggle_btn.setStyleSheet("QPushButton{font-size:14px;color:white;padding:12px 8px;background-color:#404040;border:2px solid #505050;border-radius:6px;margin:2px;font-weight:normal} QPushButton:checked{background-color:#28a745;border:2px solid #28a745;color:white;font-weight:bold} QPushButton:hover{background-color:#505050;border:2px solid #666666} QPushButton:checked:hover{background-color:#34ce57;border:2px solid #34ce57;color:white}")
            toggle_btn.setMinimumSize(80, 40)
            self.payment_method_group.addButton(toggle_btn, i)
            payment_buttons_layout.addWidget(toggle_btn)
        if self.payment_method_group.buttons(): self.payment_method_group.buttons()[0].setChecked(True)
        payment_method_layout.addLayout(payment_buttons_layout)
        payment_layout.addLayout(payment_method_layout)
        paid_row = QHBoxLayout()
        paid_label = QLabel("المبلغ المدفوع:")
        paid_label.setFixedWidth(120)
        paid_row.addWidget(paid_label)
        self.paid_input = QDoubleSpinBox()
        self.paid_input.setRange(-10000, 10000)
        self.paid_input.setValue(0.0)
        self.paid_input.setPrefix("$")
        self.paid_input.setDecimals(2)
        self.paid_input.setMinimumHeight(40)
        self.paid_input.valueChanged.connect(self.update_payment_summary)
        paid_row.addWidget(self.paid_input)
        payment_layout.addLayout(paid_row)
        self.payment_summary_label = QLabel("المتبقي: $0.00")
        self.payment_summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        payment_layout.addWidget(self.payment_summary_label)
        complete_btn = QPushButton("إتمام الزيارة")
        complete_btn.setMinimumHeight(50)
        complete_btn.clicked.connect(self.complete_visit)
        payment_layout.addWidget(complete_btn)
        left_layout.addWidget(payment_group)
        main_layout.addWidget(left_panel)
        
        # RIGHT PANEL - TABS
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_dashboard_tab(), "لوحة التحكم")
        self.tabs.addTab(self.create_patients_tab(), "المرضى")
        self.tabs.addTab(self.create_doctors_tab(), "الأطباء")
        self.tabs.addTab(self.create_visits_tab(), "الزيارات")
        self.tabs.addTab(self.create_stock_tab(), "المخزون")
        self.tabs.addTab(self.create_contributors_tab(), "المساهمين")
        self.tabs.addTab(self.create_reports_tab(), "التقارير")
        self.tabs.addTab(self.create_settings_tab(), "الإعدادات")
        main_layout.addWidget(self.tabs)
        self.statusBar().showMessage(f"مرحباً {self.user['name']} - نظام إدارة المستشفى")

    # TAB CREATION METHODS
    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.today_visits_label = QLabel("0")
        self.today_revenue_label = QLabel("$0.00")
        self.new_patients_label = QLabel("0")
        self.pending_visits_label = QLabel("0")
        self.low_stock_label = QLabel("0")
        stat_cards = [("الزيارات اليوم", self.today_visits_label, "#28a745"), ("الإيرادات اليوم", self.today_revenue_label, "#007bff"), ("مرضى جدد", self.new_patients_label, "#17a2b8"), ("في الانتظار", self.pending_visits_label, "#ffc107"), ("تحذيرات المخزون", self.low_stock_label, "#dc3545")]
        for title, label, color in stat_cards:
            card = QGroupBox(title)
            card.setStyleSheet(f"QGroupBox{{color:white;font-weight:bold;border:2px solid {color};border-radius:8px;margin-top:10px;background-color:#2d2d2d}} QGroupBox::title{{subcontrol-origin:margin;left:10px;padding:0 5px;color:{color}}}")
            card_layout = QVBoxLayout(card)
            card_layout.setSpacing(5)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet(f"QLabel{{font-size:28px;font-weight:bold;color:{color};padding:10px}}")
            title_label = QLabel(title)
            title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            title_label.setStyleSheet("QLabel{font-size:14px;color:#cccccc;padding:5px}")
            card_layout.addWidget(label)
            card_layout.addWidget(title_label)
            stats.addWidget(card)
        layout.addLayout(stats)
        activity_group = QGroupBox("النشاط الأخير")
        activity_layout = QVBoxLayout(activity_group)
        self.recent_activity_table = QTableWidget()
        self.recent_activity_table.setColumnCount(5)
        self.recent_activity_table.setHorizontalHeaderLabels(["الوقت", "المريض", "الطبيب", "المبلغ", "الحالة"])
        self.recent_activity_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        activity_layout.addWidget(self.recent_activity_table)
        layout.addWidget(activity_group)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        export_btn = QPushButton("تصدير التقرير اليومي")
        if os.path.exists(telegram): export_btn.setIcon(QIcon(telegram))
        export_btn.setIconSize(QSize(20,20))
        export_btn.setMinimumHeight(45)
        export_btn.clicked.connect(self.export_daily_report)
        actions.addWidget(export_btn)
        view_btn = QPushButton("عرض جميع الزيارات")
        view_btn.setMinimumHeight(45)
        view_btn.clicked.connect(lambda: self.tabs.setCurrentIndex(3))
        actions.addWidget(view_btn)
        layout.addLayout(actions)
        return tab

    def create_patients_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        search_row = QHBoxLayout()
        search_label = QLabel("بحث:")
        search_row.addWidget(search_label)
        self.patient_search_input = QLineEdit()
        self.patient_search_input.setPlaceholderText("بحث بالاسم أو الهاتف...")
        self.patient_search_input.textChanged.connect(self.search_patients)
        search_row.addWidget(self.patient_search_input)
        search_row.addStretch()
        add_btn = QPushButton("إضافة مريض جديد")
        add_btn.clicked.connect(self.add_patient)
        search_row.addWidget(add_btn)
        layout.addLayout(search_row)
        self.patients_table = QTableWidget()
        self.patients_table.setColumnCount(7)
        self.patients_table.setHorizontalHeaderLabels(["ID", "الاسم", "الهاتف", "العمر", "الجنس", "تاريخ التسجيل", "الإجراءات"])
        self.patients_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.patients_table)
        actions = QHBoxLayout()
        actions.addStretch()
        view_visits_btn = QPushButton("عرض زيارات المريض")
        view_visits_btn.clicked.connect(self.view_patient_visits)
        actions.addWidget(view_visits_btn)
        edit_btn = QPushButton("تعديل")
        edit_btn.clicked.connect(self.edit_patient)
        actions.addWidget(edit_btn)
        delete_btn = QPushButton("حذف")
        if os.path.exists(trash_can): delete_btn.setIcon(QIcon(trash_can))
        delete_btn.clicked.connect(self.delete_patient)
        actions.addWidget(delete_btn)
        export_btn = QPushButton("تصدير تقرير المريض")
        export_btn.clicked.connect(self.export_patient_report)
        actions.addWidget(export_btn)
        layout.addLayout(actions)
        return tab

    def create_doctors_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        self.doctors_table = QTableWidget()
        self.doctors_table.setColumnCount(8)
        self.doctors_table.setHorizontalHeaderLabels(["ID", "الاسم", "التخصص", "الهاتف", "رسوم الكشف", "الحالات الحالية", "إجمالي اليوم", "الإجراءات"])
        self.doctors_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.doctors_table)
        actions = QHBoxLayout()
        actions.addStretch()
        add_btn = QPushButton("إضافة طبيب")
        add_btn.clicked.connect(self.add_doctor)
        actions.addWidget(add_btn)
        stats_btn = QPushButton("عرض الإحصائيات")
        stats_btn.clicked.connect(self.view_doctor_stats)
        actions.addWidget(stats_btn)
        edit_btn = QPushButton("تعديل")
        edit_btn.clicked.connect(self.edit_doctor)
        actions.addWidget(edit_btn)
        delete_btn = QPushButton("حذف")
        delete_btn.clicked.connect(self.delete_doctor)
        actions.addWidget(delete_btn)
        export_btn = QPushButton("تصدير تقرير الطبيب")
        export_btn.clicked.connect(self.export_doctor_report)
        actions.addWidget(export_btn)
        layout.addLayout(actions)
        return tab

    def create_visits_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        filter_row = QHBoxLayout()
        date_layout = QHBoxLayout()
        date_label = QLabel("التاريخ:")
        date_layout.addWidget(date_label)
        self.visit_date_filter = QDateEdit()
        self.visit_date_filter.setDate(QDate.currentDate())
        self.visit_date_filter.setCalendarPopup(True)
        date_layout.addWidget(self.visit_date_filter)
        filter_btn = QPushButton("تصفية")
        filter_btn.clicked.connect(self.filter_visits)
        date_layout.addWidget(filter_btn)
        filter_row.addLayout(date_layout)
        status_layout = QHBoxLayout()
        status_label = QLabel("الحالة:")
        status_layout.addWidget(status_label)
        self.visit_status_filter = QComboBox()
        self.visit_status_filter.addItems(["الكل", "مكتمل", "في الانتظار", "ملغي"])
        status_layout.addWidget(self.visit_status_filter)
        filter_row.addLayout(status_layout)
        filter_row.addStretch()
        refresh_btn = QPushButton("تحديث")
        refresh_btn.clicked.connect(self.load_visits)
        filter_row.addWidget(refresh_btn)
        layout.addLayout(filter_row)
        self.visits_table = QTableWidget()
        self.visits_table.setColumnCount(8)
        self.visits_table.setHorizontalHeaderLabels(["رقم الزيارة", "التاريخ", "المريض", "الطبيب", "المبلغ", "المدفوع", "المتبقي", "الحالة"])
        self.visits_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.visits_table.doubleClicked.connect(self.view_visit_details)
        layout.addWidget(self.visits_table)
        actions = QHBoxLayout()
        actions.addStretch()
        details_btn = QPushButton("عرض التفاصيل")
        details_btn.clicked.connect(self.view_visit_details)
        actions.addWidget(details_btn)
        status_btn = QPushButton("تحديث الحالة")
        status_btn.clicked.connect(self.update_visit_status)
        actions.addWidget(status_btn)
        payment_btn = QPushButton("إضافة دفعة")
        payment_btn.clicked.connect(self.add_payment_to_visit)
        actions.addWidget(payment_btn)
        print_btn = QPushButton("طباعة الإيصال")
        print_btn.clicked.connect(self.print_visit_receipt)
        actions.addWidget(print_btn)
        layout.addLayout(actions)
        return tab

    def create_stock_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        self.stock_table = QTableWidget()
        self.stock_table.setColumnCount(8)
        self.stock_table.setHorizontalHeaderLabels(["ID", "اسم المادة", "الفئة", "الكمية", "الوحدة", "الحد الأدنى", "آخر تحديث", "الإجراءات"])
        self.stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.stock_table)
        actions = QHBoxLayout()
        actions.addStretch()
        add_btn = QPushButton("إضافة مادة")
        add_btn.clicked.connect(self.add_stock_item)
        actions.addWidget(add_btn)
        adjust_btn = QPushButton("تعديل الكمية")
        adjust_btn.clicked.connect(self.adjust_stock)
        actions.addWidget(adjust_btn)
        edit_btn = QPushButton("تعديل")
        edit_btn.clicked.connect(self.edit_stock_item)
        actions.addWidget(edit_btn)
        delete_btn = QPushButton("حذف")
        delete_btn.clicked.connect(self.delete_stock_item)
        actions.addWidget(delete_btn)
        export_btn = QPushButton("تصدير تقرير المخزون")
        export_btn.clicked.connect(self.export_stock_report)
        actions.addWidget(export_btn)
        layout.addLayout(actions)
        return tab

    def create_contributors_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        filter_row = QHBoxLayout()
        type_label = QLabel("النوع:")
        filter_row.addWidget(type_label)
        self.contributor_type_filter = QComboBox()
        self.contributor_type_filter.addItems(["الكل", "مورد", "موظف"])
        self.contributor_type_filter.currentTextChanged.connect(self.filter_contributors)
        filter_row.addWidget(self.contributor_type_filter)
        filter_row.addStretch()
        layout.addLayout(filter_row)
        self.contributors_table = QTableWidget()
        self.contributors_table.setColumnCount(8)
        self.contributors_table.setHorizontalHeaderLabels(["ID", "الاسم", "النوع", "التواصل", "الرصيد", "الراتب", "آخر دفعة", "الإجراءات"])
        self.contributors_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.contributors_table)
        actions = QHBoxLayout()
        actions.addStretch()
        add_btn = QPushButton("إضافة مساهم")
        add_btn.clicked.connect(self.add_contributor)
        actions.addWidget(add_btn)
        pay_btn = QPushButton("دفع")
        pay_btn.clicked.connect(self.pay_contributor)
        actions.addWidget(pay_btn)
        edit_btn = QPushButton("تعديل")
        edit_btn.clicked.connect(self.edit_contributor)
        actions.addWidget(edit_btn)
        delete_btn = QPushButton("حذف")
        delete_btn.clicked.connect(self.delete_contributor)
        actions.addWidget(delete_btn)
        layout.addLayout(actions)
        return tab

    def create_reports_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        type_row = QHBoxLayout()
        type_label = QLabel("نوع التقرير:")
        type_row.addWidget(type_label)
        self.report_type_combo = QComboBox()
        self.report_type_combo.addItems(["تقرير يومي", "تقرير شهري", "تقرير مالي", "تقرير المرضى", "تقرير الأطباء", "تقرير المخزون", "تقرير شامل"])
        type_row.addWidget(self.report_type_combo)
        date_range = QHBoxLayout()
        from_label = QLabel("من:")
        date_range.addWidget(from_label)
        self.report_from_date = QDateEdit()
        self.report_from_date.setDate(QDate.currentDate().addDays(-7))
        self.report_from_date.setCalendarPopup(True)
        date_range.addWidget(self.report_from_date)
        to_label = QLabel("إلى:")
        date_range.addWidget(to_label)
        self.report_to_date = QDateEdit()
        self.report_to_date.setDate(QDate.currentDate())
        self.report_to_date.setCalendarPopup(True)
        date_range.addWidget(self.report_to_date)
        type_row.addLayout(date_range)
        type_row.addStretch()
        layout.addLayout(type_row)
        generate_row = QHBoxLayout()
        generate_row.addStretch()
        generate_btn = QPushButton("إنشاء التقرير")
        generate_btn.clicked.connect(self.generate_report)
        generate_row.addWidget(generate_btn)
        layout.addLayout(generate_row)
        self.report_text = QTextEdit()
        self.report_text.setReadOnly(True)
        layout.addWidget(self.report_text)
        actions = QHBoxLayout()
        actions.addStretch()
        print_btn = QPushButton("طباعة التقرير")
        print_btn.clicked.connect(self.print_report)
        actions.addWidget(print_btn)
        telegram_btn = QPushButton("تصدير عبر Telegram")
        telegram_btn.clicked.connect(self.export_report)
        actions.addWidget(telegram_btn)
        file_btn = QPushButton("تصدير إلى ملف")
        file_btn.clicked.connect(self.export_report_to_file)
        actions.addWidget(file_btn)
        layout.addLayout(actions)
        return tab

    def create_settings_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        settings_tabs = QTabWidget()
        general_tab = QWidget()
        general_layout = QVBoxLayout(general_tab)
        general_layout.setSpacing(15)
        general_layout.setContentsMargins(15, 15, 15, 15)
        hospital_group = QGroupBox("إعدادات المستشفى")
        hospital_form = QFormLayout(hospital_group)
        self.hospital_name_input = QLineEdit()
        hospital_form.addRow("اسم المستشفى:", self.hospital_name_input)
        self.default_fee_input = QDoubleSpinBox()
        self.default_fee_input.setRange(0, 1000)
        self.default_fee_input.setValue(50.0)
        self.default_fee_input.setPrefix("$")
        hospital_form.addRow("رسوم الكشف الافتراضية:", self.default_fee_input)
        general_layout.addWidget(hospital_group)
        settings_tabs.addTab(general_tab, "عام")
        telegram_tab = QWidget()
        telegram_layout = QVBoxLayout(telegram_tab)
        telegram_layout.setSpacing(15)
        telegram_layout.setContentsMargins(15, 15, 15, 15)
        telegram_group = QGroupBox("إعدادات Telegram")
        telegram_form = QFormLayout(telegram_group)
        self.telegram_bot_token = QLineEdit()
        self.telegram_bot_token.setEchoMode(QLineEdit.EchoMode.Password)
        telegram_form.addRow("رمز البوت:", self.telegram_bot_token)
        self.telegram_chat_id = QLineEdit()
        telegram_form.addRow("معرف الدردشة:", self.telegram_chat_id)
        telegram_buttons = QHBoxLayout()
        test_btn = QPushButton("اختبار الاتصال")
        test_btn.clicked.connect(self.test_telegram_connection)
        telegram_buttons.addWidget(test_btn)
        help_btn = QPushButton("مساعدة الإعداد")
        help_btn.clicked.connect(self.show_telegram_guide)
        telegram_buttons.addWidget(help_btn)
        telegram_form.addRow(telegram_buttons)
        telegram_layout.addWidget(telegram_group)
        settings_tabs.addTab(telegram_tab, "Telegram")
        layout.addWidget(settings_tabs)
        save_row = QHBoxLayout()
        save_row.addStretch()
        save_btn = QPushButton("حفظ جميع الإعدادات")
        save_btn.clicked.connect(self.save_settings)
        save_row.addWidget(save_btn)
        layout.addLayout(save_row)
        info_group = QGroupBox("معلومات النظام")
        info_layout = QVBoxLayout(info_group)
        info_text = QTextEdit()
        info_text.setPlainText(f"""نظام إدارة المستشفى - الإصدار 1.0.0

نظام متكامل لإدارة المرضى والأطباء والزيارات والمخزون
صمم خصيصاً لمتطلبات العيادات والمستشفيات

المستخدم الحالي: {self.user['name']}
الدور: {self.user.get('role', 'غير محدد')}

تم التطوير بواسطة: فريق التطوير
نظام متكامل لإدارة الرعاية الصحية

© 2024 جميع الحقوق محفوظة""")
        info_text.setReadOnly(True)
        info_text.setMaximumHeight(150)
        info_layout.addWidget(info_text)
        layout.addWidget(info_group)
        return tab

    # CORE FUNCTIONALITY METHODS
    def load_data(self):
        self.load_dashboard()
        self.load_patients()
        self.load_doctors()
        self.load_visits()
        self.load_stock()
        self.load_contributors()
        self.load_users()
        self.load_settings_ui()
        self.load_doctors_combo()
        self.load_stock_combo()

    def load_dashboard(self):
        today = datetime.now().strftime("%Y-%m-%d")
        today_visits = self.db.execute_query("SELECT COUNT(*) FROM visits WHERE DATE(visit_date) = ?", (today,))
        self.today_visits_label.setText(str(today_visits[0][0] if today_visits else 0))
        today_revenue = self.db.execute_query("SELECT COALESCE(SUM(total_amount), 0) FROM visits WHERE DATE(visit_date) = ? AND status = 'completed'", (today,))
        revenue = today_revenue[0][0] if today_revenue else 0
        self.today_revenue_label.setText(f"${revenue:.2f}")
        new_patients = self.db.execute_query("SELECT COUNT(*) FROM patients WHERE DATE(created_date) = ?", (today,))
        self.new_patients_label.setText(str(new_patients[0][0] if new_patients else 0))
        pending_visits = self.db.execute_query("SELECT COUNT(*) FROM visits WHERE status = 'pending'")
        self.pending_visits_label.setText(str(pending_visits[0][0] if pending_visits else 0))
        low_stock = self.db.execute_query("SELECT COUNT(*) FROM stock WHERE quantity <= minimum_quantity")
        self.low_stock_label.setText(str(low_stock[0][0] if low_stock else 0))
        recent_activity = self.db.execute_query("""
            SELECT v.visit_date, p.name, d.name, v.total_amount, v.status 
            FROM visits v 
            LEFT JOIN patients p ON v.patient_id = p.id 
            LEFT JOIN doctors d ON v.doctor_id = d.id 
            ORDER BY v.visit_date DESC 
            LIMIT 20
        """)
        self.recent_activity_table.setRowCount(len(recent_activity))
        for i, activity in enumerate(recent_activity):
            self.recent_activity_table.setItem(i, 0, QTableWidgetItem(activity[0]))
            self.recent_activity_table.setItem(i, 1, QTableWidgetItem(activity[1] or "غير معروف"))
            self.recent_activity_table.setItem(i, 2, QTableWidgetItem(activity[2] or "غير معروف"))
            self.recent_activity_table.setItem(i, 3, QTableWidgetItem(f"${activity[3]:.2f}" if activity[3] else "$0.00"))
            status_item = QTableWidgetItem(activity[4] or "غير معروف")
            if activity[4] == 'completed': status_item.setForeground(QColor(40, 167, 69))
            elif activity[4] == 'pending': status_item.setForeground(QColor(255, 193, 7))
            elif activity[4] == 'cancelled': status_item.setForeground(QColor(220, 53, 69))
            self.recent_activity_table.setItem(i, 4, status_item)

    def load_patients(self):
        patients = self.patients_manager.get_patients()
        self.patients_table.setRowCount(len(patients))
        for i, patient in enumerate(patients):
            self.patients_table.setItem(i, 0, QTableWidgetItem(str(patient['id'])))
            self.patients_table.setItem(i, 1, QTableWidgetItem(patient['name']))
            self.patients_table.setItem(i, 2, QTableWidgetItem(patient.get('phone', '')))
            self.patients_table.setItem(i, 3, QTableWidgetItem(str(patient.get('age', ''))))
            self.patients_table.setItem(i, 4, QTableWidgetItem(patient.get('gender', '')))
            self.patients_table.setItem(i, 5, QTableWidgetItem(patient.get('created_date', '')))
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            select_btn = QPushButton("اختيار")
            select_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:60px} QPushButton:hover{background-color:#218838}")
            select_btn.setProperty('patient_id', patient['id'])
            select_btn.clicked.connect(lambda checked, pid=patient['id']: self.select_patient_from_table(pid))
            actions_layout.addWidget(select_btn)
            actions_layout.addStretch()
            self.patients_table.setCellWidget(i, 6, actions_widget)

    def load_doctors(self):
        doctors = self.doctors_manager.get_doctors()
        self.doctors_table.setRowCount(len(doctors))
        for i, doctor in enumerate(doctors):
            self.doctors_table.setItem(i, 0, QTableWidgetItem(str(doctor['id'])))
            self.doctors_table.setItem(i, 1, QTableWidgetItem(doctor['name']))
            self.doctors_table.setItem(i, 2, QTableWidgetItem(doctor.get('specialization', '')))
            self.doctors_table.setItem(i, 3, QTableWidgetItem(doctor.get('phone', '')))
            self.doctors_table.setItem(i, 4, QTableWidgetItem(f"${doctor.get('consultation_fee', 0):.2f}"))
            self.doctors_table.setItem(i, 5, QTableWidgetItem(str(doctor.get('current_cases', 0))))
            self.doctors_table.setItem(i, 6, QTableWidgetItem(str(doctor.get('total_cases_today', 0))))
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            select_btn = QPushButton("اختيار")
            select_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:60px} QPushButton:hover{background-color:#218838}")
            select_btn.setProperty('doctor_id', doctor['id'])
            select_btn.clicked.connect(lambda checked, did=doctor['id']: self.select_doctor_from_table(did))
            actions_layout.addWidget(select_btn)
            actions_layout.addStretch()
            self.doctors_table.setCellWidget(i, 7, actions_widget)

    def load_doctors_combo(self):
        doctors = self.doctors_manager.get_doctors()
        self.doctor_combo.clear()
        for doctor in doctors:
            self.doctor_combo.addItem(doctor['name'], doctor['id'])

    def load_stock_combo(self):
        stock_items = self.stock_manager.get_stock_items()
        self.material_combo.clear()
        self.material_combo.addItem("لا شيء")
        for item in stock_items:
            if item['quantity'] > 0:
                display_text = f"{item['item_name']} ({item['quantity']} {item.get('unit', '')})"
                self.material_combo.addItem(display_text, item['id'])

    # VISIT ENTRY METHODS with refund material return
    def add_to_visit(self):
        if not self.current_patient:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض أولاً")
            return
        if not self.current_doctor:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب أولاً")
            return
        case_description = self.case_input.text()
        if not case_description:
            QMessageBox.warning(self, "تحذير", "يرجى إدخال وصف الحالة")
            return
        price = self.price_input.value()
        material_text = self.material_combo.currentText()
        material_id = self.material_combo.currentData()
        material_used = None
        is_refund = self.payment_method_group.checkedButton() and self.payment_method_group.checkedButton().text() == "استرجاع"
        if material_text != "لا شيء" and material_id:
            stock_items = self.db.execute_query("SELECT quantity, item_name FROM stock WHERE id = ?", (material_id,))
            if stock_items and stock_items[0][0] > 0:
                material_used = {'id': material_id, 'name': stock_items[0][1], 'quantity': 1}
            else:
                QMessageBox.warning(self, "تحذير", "هذه المادة غير متوفرة في المخزون")
                return
        item_type = 'refund' if is_refund else 'consultation'
        if is_refund and price > 0: price = -price
        visit_item = {'type': item_type, 'description': case_description, 'price': price, 'material': material_used, 'is_refund': is_refund}
        self.current_visit_items.append(visit_item)
        self.update_visit_items_table()
        self.case_input.clear()
        self.price_input.setValue(abs(self.price_input.value()) if self.price_input.value() != 0 else 50.0)
        self.material_combo.setCurrentIndex(0)

    def update_visit_items_table(self):
        self.visit_items_table.setRowCount(len(self.current_visit_items))
        total = 0
        for i, item in enumerate(self.current_visit_items):
            self.visit_items_table.setItem(i, 0, QTableWidgetItem(item['type']))
            self.visit_items_table.setItem(i, 1, QTableWidgetItem(item['description']))
            material_text = item['material']['name'] if item['material'] else "لا شيء"
            self.visit_items_table.setItem(i, 2, QTableWidgetItem(material_text))
            price_text = f"${item['price']:.2f}"
            price_item = QTableWidgetItem(price_text)
            if item['is_refund'] or item['price'] < 0: price_item.setForeground(QColor(220, 53, 69))
            else: price_item.setForeground(QColor(40, 167, 69))
            self.visit_items_table.setItem(i, 3, price_item)
            remove_btn = QPushButton()
            if os.path.exists(trash_can): remove_btn.setIcon(QIcon(trash_can))
            remove_btn.setIconSize(QSize(15,15))
            remove_btn.setFixedSize(40, 30)
            remove_btn.setStyleSheet("QPushButton{background-color:#dc3545;color:white;border:none;border-radius:3px;font-size:12px} QPushButton:hover{background-color:#c82333} QPushButton:pressed{background-color:#bd2130}")
            remove_btn.clicked.connect(lambda checked, idx=i: self.remove_visit_item(idx))
            self.visit_items_table.setCellWidget(i, 4, remove_btn)
            total += item['price']
        self.visit_total_label.setText(f"المجموع: ${total:.2f}")
        if total < 0: self.visit_total_label.setStyleSheet("QLabel{font-size:16px;font-weight:bold;color:#dc3545;padding:10px;background-color:#252525;border-radius:5px;border:1px solid #505050}")
        else: self.visit_total_label.setStyleSheet("QLabel{font-size:16px;font-weight:bold;color:#28a745;padding:10px;background-color:#252525;border-radius:5px;border:1px solid #505050}")
        self.paid_input.setMaximum(abs(total) * 2)
        self.update_payment_summary()

    def remove_visit_item(self, index):
        if 0 <= index < len(self.current_visit_items):
            self.current_visit_items.pop(index)
            self.update_visit_items_table()

    def update_payment_summary(self):
        total = sum(item['price'] for item in self.current_visit_items)
        paid = self.paid_input.value()
        remaining = total - paid
        if remaining > 0:
            self.payment_summary_label.setText(f"المتبقي: ${remaining:.2f}")
            self.payment_summary_label.setStyleSheet("QLabel{font-size:14px;font-weight:bold;color:#dc3545;padding:8px;background-color:#252525;border-radius:5px;border:1px solid #505050}")
        else:
            self.payment_summary_label.setText("مدفوع بالكامل")
            self.payment_summary_label.setStyleSheet("QLabel{font-size:14px;font-weight:bold;color:#28a745;padding:8px;background-color:#252525;border-radius:5px;border:1px solid #505050}")

    def complete_visit(self):
        if not self.current_patient:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض أولاً")
            return
        if not self.current_doctor:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب أولاً")
            return
        if not self.current_visit_items:
            QMessageBox.warning(self, "تحذير", "لا توجد عناصر في الزيارة")
            return
        total = sum(item['price'] for item in self.current_visit_items)
        paid = self.paid_input.value()
        remaining = total - paid
        if paid < 0:
            QMessageBox.warning(self, "تحذير", "المبلغ المدفوع غير صالح")
            return
        payment_button = self.payment_method_group.checkedButton()
        payment_method = payment_button.text() if payment_button else "نقدي"
        visit_date = datetime.now()
        visit_number = f"V{visit_date.strftime('%Y%m%d')}{len(self.current_visit_items):03d}"
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("BEGIN TRANSACTION")
            cursor.execute("""
                INSERT INTO visits (patient_id, doctor_id, visit_date, case_description, total_amount, 
                payment_method, paid_amount, remaining_amount, status, visit_number) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.current_patient['id'],
                self.current_doctor['id'],
                visit_date.strftime('%Y-%m-%d %H:%M:%S'),
                self.current_visit_items[0]['description'],
                total,
                payment_method,
                paid,
                remaining,
                'completed' if remaining <= 0 else 'pending',
                visit_number
            ))
            visit_id = cursor.lastrowid
            for item in self.current_visit_items:
                cursor.execute("""
                    INSERT INTO visit_items (visit_id, item_type, item_name, quantity, unit_price, total, stock_item_id) 
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    visit_id,
                    item['type'],
                    item['description'],
                    1,
                    item['price'],
                    item['price'],
                    item['material']['id'] if item['material'] else None
                ))
                if item.get('material'):
                    if item['is_refund']:
                        reason = f"استرجاع - زيارة #{visit_number}"
                        cursor.execute("""
                            UPDATE stock 
                            SET quantity = quantity + ?, 
                                last_updated = ?
                            WHERE id = ?
                        """, (1, datetime.now().strftime('%Y-%m-%d'), item['material']['id']))
                        cursor.execute("""
                            INSERT INTO stock_transactions (stock_item_id, quantity_change, reason, transaction_date) 
                            VALUES (?, ?, ?, ?)
                        """, (item['material']['id'], 1, reason, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                    else:
                        reason = f"استخدام في زيارة #{visit_number}"
                        cursor.execute("""
                            UPDATE stock 
                            SET quantity = quantity - ?, 
                                last_updated = ?
                            WHERE id = ?
                        """, (1, datetime.now().strftime('%Y-%m-%d'), item['material']['id']))
                        cursor.execute("""
                            INSERT INTO stock_transactions (stock_item_id, quantity_change, reason, transaction_date) 
                            VALUES (?, ?, ?, ?)
                        """, (item['material']['id'], -1, reason, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            cursor.execute("""
                UPDATE doctors 
                SET current_cases = current_cases + 1,
                    total_cases_today = total_cases_today + 1
                WHERE id = ?
            """, (self.current_doctor['id'],))
            cursor.execute("SELECT last_reset_date FROM doctors WHERE id = ?", (self.current_doctor['id'],))
            last_reset = cursor.fetchone()
            today = datetime.now().strftime('%Y-%m-%d')
            if not last_reset or last_reset[0] != today:
                cursor.execute("""
                    UPDATE doctors 
                    SET last_reset_date = ?,
                        total_cases_today = 1
                    WHERE id = ?
                """, (today, self.current_doctor['id']))
            conn.commit()
            QMessageBox.information(self, "نجاح", f"تم إتمام الزيارة بنجاح\nرقم الزيارة: {visit_number}\nالمجموع: ${total:.2f}")
            self.reset_visit_form()
            self.load_data()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل في حفظ الزيارة: {str(e)}")
        finally:
            conn.close()

    def reset_visit_form(self):
        self.current_patient = None
        self.current_doctor = None
        self.current_visit_items = []
        self.patient_name_input.clear()
        self.patient_phone_input.clear()
        self.doctor_combo.setCurrentIndex(0)
        self.current_cases_label.setText("0")
        self.case_input.clear()
        self.price_input.setValue(50.0)
        self.material_combo.setCurrentIndex(0)
        self.visit_items_table.setRowCount(0)
        self.visit_total_label.setText("المجموع: $0.00")
        self.paid_input.setValue(0.0)
        self.payment_summary_label.setText("المتبقي: $0.00")
        if self.payment_method_group.buttons(): self.payment_method_group.buttons()[0].setChecked(True)

    # PATIENT MANAGEMENT METHODS - FIXED
    def add_patient(self):
        try:
            dialog = PatientDialog(self.db)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المريض")
                    return
                self.patients_manager.add_patient(
                    data['name'], 
                    data.get('phone', ''), 
                    data.get('age', 0), 
                    data.get('gender', ''), 
                    data.get('address', ''), 
                    data.get('notes', '')
                )
                self.load_patients()
                QMessageBox.information(self, "نجاح", "تم إضافة المريض بنجاح")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة المريض: {str(e)}")

    def edit_patient(self):
        selected_row = self.patients_table.currentRow()
        if selected_row >= 0:
            patient_id = int(self.patients_table.item(selected_row, 0).text())
            dialog = PatientDialog(self.db, patient_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المريض")
                    return
                self.patients_manager.edit_patient(
                    patient_id, 
                    data['name'], 
                    data.get('phone', ''), 
                    data.get('age', 0), 
                    data.get('gender', ''), 
                    data.get('address', ''), 
                    data.get('notes', '')
                )
                self.load_patients()
                QMessageBox.information(self, "نجاح", "تم تعديل بيانات المريض بنجاح")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض لتعديله")

    def delete_patient(self):
        selected_row = self.patients_table.currentRow()
        if selected_row >= 0:
            patient_id = int(self.patients_table.item(selected_row, 0).text())
            patient_name = self.patients_table.item(selected_row, 1).text()
            reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف المريض '{patient_name}'؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                success, message = self.patients_manager.delete_patient(patient_id)
                if success:
                    QMessageBox.information(self, "نجاح", message)
                    self.load_patients()
                else:
                    QMessageBox.warning(self, "خطأ", message)
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض لحذفه")

    def search_patients(self):
        search_term = self.patient_search_input.text()
        if search_term:
            patients = self.patients_manager.search_patients(search_term)
            self.patients_table.setRowCount(len(patients))
            for i, patient in enumerate(patients):
                self.patients_table.setItem(i, 0, QTableWidgetItem(str(patient['id'])))
                self.patients_table.setItem(i, 1, QTableWidgetItem(patient['name']))
                self.patients_table.setItem(i, 2, QTableWidgetItem(patient.get('phone', '')))
                self.patients_table.setItem(i, 3, QTableWidgetItem(str(patient.get('age', ''))))
                self.patients_table.setItem(i, 4, QTableWidgetItem(patient.get('gender', '')))
                self.patients_table.setItem(i, 5, QTableWidgetItem(patient.get('created_date', '')))
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                select_btn = QPushButton("اختيار")
                select_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:60px} QPushButton:hover{background-color:#218838}")
                select_btn.setProperty('patient_id', patient['id'])
                select_btn.clicked.connect(lambda checked, pid=patient['id']: self.select_patient_from_table(pid))
                actions_layout.addWidget(select_btn)
                actions_layout.addStretch()
                self.patients_table.setCellWidget(i, 6, actions_widget)
        else:
            self.load_patients()

    def view_patient_visits(self):
        selected_row = self.patients_table.currentRow()
        if selected_row >= 0:
            patient_id = int(self.patients_table.item(selected_row, 0).text())
            patient_name = self.patients_table.item(selected_row, 1).text()
            visits = self.db.execute_query("""
                SELECT v.visit_number, v.visit_date, d.name, v.total_amount, v.paid_amount, v.status 
                FROM visits v 
                LEFT JOIN doctors d ON v.doctor_id = d.id 
                WHERE v.patient_id = ? 
                ORDER BY v.visit_date DESC 
                LIMIT 50
            """, (patient_id,))
            if visits:
                visits_text = f"زيارات المريض: {patient_name}\n\n"
                visits_text += "رقم الزيارة | التاريخ | الطبيب | المبلغ | المدفوع | الحالة\n"
                visits_text += "-" * 80 + "\n"
                for visit in visits:
                    visits_text += f"{visit[0]} | {visit[1]} | {visit[2] or 'غير معروف'} | ${visit[3]:.2f} | ${visit[4]:.2f} | {visit[5]}\n"
                QMessageBox.information(self, "زيارات المريض", visits_text)
            else:
                QMessageBox.information(self, "زيارات المريض", f"لا توجد زيارات للمريض: {patient_name}")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض لعرض زياراته")

    def export_patient_report(self):
        selected_row = self.patients_table.currentRow()
        if selected_row >= 0:
            patient_id = int(self.patients_table.item(selected_row, 0).text())
            try:
                success, message = self.telegram.export_patient_report(patient_id)
                if success:
                    QMessageBox.information(self, "نجاح", "تم إرسال تقرير المريض بنجاح")
                else:
                    QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {message}")
            except Exception as e:
                QMessageBox.warning(self, "خطأ", f"فشل في تصدير التقرير: {str(e)}")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض لتصدير تقريره")

    # DOCTOR MANAGEMENT METHODS
    def add_doctor(self):
        try:
            dialog = DoctorDialog(self.db)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم الطبيب")
                    return
                self.doctors_manager.add_doctor(
                    data['name'], 
                    data.get('specialization', ''), 
                    data.get('phone', ''), 
                    data.get('consultation_fee', 50.0)
                )
                self.load_doctors()
                self.load_doctors_combo()
                QMessageBox.information(self, "نجاح", "تم إضافة الطبيب بنجاح")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة الطبيب: {str(e)}")

    def edit_doctor(self):
        selected_row = self.doctors_table.currentRow()
        if selected_row >= 0:
            doctor_id = int(self.doctors_table.item(selected_row, 0).text())
            dialog = DoctorDialog(self.db, doctor_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم الطبيب")
                    return
                self.doctors_manager.edit_doctor(
                    doctor_id, 
                    data['name'], 
                    data.get('specialization', ''), 
                    data.get('phone', ''), 
                    data.get('consultation_fee', 50.0)
                )
                self.load_doctors()
                self.load_doctors_combo()
                QMessageBox.information(self, "نجاح", "تم تعديل بيانات الطبيب بنجاح")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب لتعديله")

    def delete_doctor(self):
        selected_row = self.doctors_table.currentRow()
        if selected_row >= 0:
            doctor_id = int(self.doctors_table.item(selected_row, 0).text())
            doctor_name = self.doctors_table.item(selected_row, 1).text()
            reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف الطبيب '{doctor_name}'؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                success, message = self.doctors_manager.delete_doctor(doctor_id)
                if success:
                    QMessageBox.information(self, "نجاح", message)
                    self.load_doctors()
                    self.load_doctors_combo()
                else:
                    QMessageBox.warning(self, "خطأ", message)
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب لحذفه")

    def view_doctor_stats(self):
        selected_row = self.doctors_table.currentRow()
        if selected_row >= 0:
            doctor_id = int(self.doctors_table.item(selected_row, 0).text())
            dialog = DoctorStatsDialog(self.db, doctor_id)
            dialog.exec()
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب لعرض إحصائياته")

    def export_doctor_report(self):
        selected_row = self.doctors_table.currentRow()
        if selected_row >= 0:
            doctor_id = int(self.doctors_table.item(selected_row, 0).text())
            try:
                success, message = self.telegram.export_doctor_report(doctor_id)
                if success:
                    QMessageBox.information(self, "نجاح", "تم إرسال تقرير الطبيب بنجاح")
                else:
                    QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {message}")
            except Exception as e:
                QMessageBox.warning(self, "خطأ", f"فشل في تصدير التقرير: {str(e)}")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب لتصدير تقريره")

    # STOCK MANAGEMENT METHODS
    def add_stock_item(self):
        try:
            dialog = StockItemDialog(self.db)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('item_name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المادة")
                    return
                self.stock_manager.add_stock_item(
                    data['item_name'], 
                    data.get('category', ''), 
                    data.get('quantity', 0), 
                    data.get('unit', ''), 
                    data.get('minimum_quantity', 0), 
                    data.get('notes', '')
                )
                self.load_stock()
                self.load_stock_combo()
                QMessageBox.information(self, "نجاح", "تم إضافة المادة بنجاح")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة المادة: {str(e)}")

    def edit_stock_item(self):
        selected_row = self.stock_table.currentRow()
        if selected_row >= 0:
            item_id = int(self.stock_table.item(selected_row, 0).text())
            dialog = StockItemDialog(self.db, item_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('item_name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المادة")
                    return
                self.stock_manager.edit_stock_item(
                    item_id, 
                    data['item_name'], 
                    data.get('category', ''), 
                    data.get('quantity', 0), 
                    data.get('unit', ''), 
                    data.get('minimum_quantity', 0), 
                    data.get('notes', '')
                )
                self.load_stock()
                self.load_stock_combo()
                QMessageBox.information(self, "نجاح", "تم تعديل بيانات المادة بنجاح")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مادة لتعديلها")

    def delete_stock_item(self):
        selected_row = self.stock_table.currentRow()
        if selected_row >= 0:
            item_id = int(self.stock_table.item(selected_row, 0).text())
            item_name = self.stock_table.item(selected_row, 1).text()
            reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف المادة '{item_name}'؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                success, message = self.stock_manager.delete_stock_item(item_id)
                if success:
                    QMessageBox.information(self, "نجاح", message)
                    self.load_stock()
                    self.load_stock_combo()
                else:
                    QMessageBox.warning(self, "خطأ", message)
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مادة لحذفها")

    def adjust_stock(self):
        selected_row = self.stock_table.currentRow()
        if selected_row >= 0:
            item_id = int(self.stock_table.item(selected_row, 0).text())
            dialog = StockAdjustmentDialog(self.db, item_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.load_stock()
                self.load_stock_combo()
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مادة لتعديل كمية المخزون")

    def export_stock_report(self):
        try:
            success, message = self.telegram.export_stock_report()
            if success:
                QMessageBox.information(self, "نجاح", "تم إرسال تقرير المخزون بنجاح")
            else:
                QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {message}")
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"فشل في تصدير التقرير: {str(e)}")

    # CONTRIBUTOR MANAGEMENT METHODS
    def add_contributor(self):
        try:
            dialog = ContributorDialog(self.db)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المساهم")
                    return
                self.contributors_manager.add_contributor(
                    data['name'], 
                    data.get('type', 'موظف'), 
                    data.get('contact', ''), 
                    data.get('balance', 0.0), 
                    data.get('salary', 0.0), 
                    data.get('notes', '')
                )
                self.load_contributors()
                QMessageBox.information(self, "نجاح", "تم إضافة المساهم بنجاح")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في إضافة المساهم: {str(e)}")

    def edit_contributor(self):
        selected_row = self.contributors_table.currentRow()
        if selected_row >= 0:
            contributor_id = int(self.contributors_table.item(selected_row, 0).text())
            dialog = ContributorDialog(self.db, contributor_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                data = dialog.get_data()
                if not data.get('name'):
                    QMessageBox.warning(self, "تحذير", "يرجى إدخال اسم المساهم")
                    return
                self.contributors_manager.edit_contributor(
                    contributor_id, 
                    data['name'], 
                    data.get('type', 'موظف'), 
                    data.get('contact', ''), 
                    data.get('balance', 0.0), 
                    data.get('salary', 0.0), 
                    data.get('notes', '')
                )
                self.load_contributors()
                QMessageBox.information(self, "نجاح", "تم تعديل بيانات المساهم بنجاح")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مساهم لتعديله")

    def delete_contributor(self):
        selected_row = self.contributors_table.currentRow()
        if selected_row >= 0:
            contributor_id = int(self.contributors_table.item(selected_row, 0).text())
            contributor_name = self.contributors_table.item(selected_row, 1).text()
            reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف المساهم '{contributor_name}'؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                success, message = self.contributors_manager.delete_contributor(contributor_id)
                if success:
                    QMessageBox.information(self, "نجاح", message)
                    self.load_contributors()
                else:
                    QMessageBox.warning(self, "خطأ", message)
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مساهم لحذفه")

    def pay_contributor(self):
        selected_row = self.contributors_table.currentRow()
        if selected_row >= 0:
            contributor_id = int(self.contributors_table.item(selected_row, 0).text())
            dialog = PaymentDialog(self.db, contributor_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.load_contributors()
                self.load_dashboard()
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار مساهم للدفع له")

    def filter_contributors(self, text):
        contributors = self.contributors_manager.get_contributors()
        if text != "الكل":
            filtered = [c for c in contributors if c['type'] == text]
        else:
            filtered = contributors
        self.contributors_table.setRowCount(len(filtered))
        for i, contributor in enumerate(filtered):
            self.contributors_table.setItem(i, 0, QTableWidgetItem(str(contributor['id'])))
            self.contributors_table.setItem(i, 1, QTableWidgetItem(contributor['name']))
            self.contributors_table.setItem(i, 2, QTableWidgetItem(contributor['type']))
            self.contributors_table.setItem(i, 3, QTableWidgetItem(contributor.get('contact', '')))
            self.contributors_table.setItem(i, 4, QTableWidgetItem(f"${contributor.get('balance', 0):.2f}"))
            self.contributors_table.setItem(i, 5, QTableWidgetItem(f"${contributor.get('salary', 0):.2f}"))
            self.contributors_table.setItem(i, 6, QTableWidgetItem(contributor.get('last_payment_date', '') or ""))
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            pay_btn = QPushButton("دفع")
            pay_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:40px} QPushButton:hover{background-color:#218838}")
            pay_btn.setProperty('contributor_id', contributor['id'])
            pay_btn.clicked.connect(lambda checked, cid=contributor['id']: self.pay_contributor_direct(cid))
            actions_layout.addWidget(pay_btn)
            actions_layout.addStretch()
            self.contributors_table.setCellWidget(i, 7, actions_widget)

    # REPORT METHODS - FIXED
    def generate_report(self):
        report_type = self.report_type_combo.currentText()
        start_date = self.report_from_date.date().toString("yyyy-MM-dd")
        end_date = self.report_to_date.date().toString("yyyy-MM-dd")
        report_text = ""
        try:
            if report_type == "تقرير يومي":
                report = self.reports_manager.generate_daily_report(start_date)
                if report:
                    report_text = f"""تقرير يومي - {start_date}

إجمالي الزيارات: {report['summary'].get('total_visits', 0)}
الإيرادات: ${report['summary'].get('total_revenue', 0):.2f}
المحصل: ${report['summary'].get('collected', 0):.2f}
المتبقي: ${report['summary'].get('pending_amount', 0):.2f}
مرضى جدد: {report['summary'].get('new_patients', 0)}

تفاصيل الزيارات:
"""
                    for i, visit in enumerate(report.get('visits', []), 1):
                        report_text += f"{i}. {visit.get('patient', '')} - {visit.get('case', '')} - ${visit.get('total', 0):.2f}\n"
            elif report_type == "تقرير شهري":
                month_str = start_date[:7]
                report = self.reports_manager.generate_monthly_report(month_str)
                if report:
                    report_text = f"""تقرير شهري - {month_str}

إجمالي الزيارات: {report['summary'].get('total_visits', 0)}
الإيرادات: ${report['summary'].get('total_revenue', 0):.2f}
المحصل: ${report['summary'].get('collected', 0):.2f}
متوسط الزيارة: ${report['summary'].get('avg_visit_amount', 0):.2f}
مرضى جدد: {report['summary'].get('new_patients', 0)}

أفضل الأطباء:
"""
                    for i, doctor in enumerate(report.get('top_doctors', []), 1):
                        report_text += f"{i}. {doctor.get('name', '')} - {doctor.get('visits', 0)} زيارة - ${doctor.get('revenue', 0):.2f}\n"
            elif report_type == "تقرير مالي":
                report = self.reports_manager.generate_financial_report(start_date, end_date)
                if report:
                    report_text = f"""تقرير مالي - من {start_date} إلى {end_date}

إجمالي الإيرادات: ${report['summary'].get('total_revenue', 0):.2f}
المحصل: ${report['summary'].get('total_collected', 0):.2f}
المصروفات: ${report['summary'].get('total_expenses', 0):.2f}
صافي الدخل: ${report['summary'].get('net_income', 0):.2f}
هامش الربح: {report['summary'].get('profit_margin', 0):.1f}%

طريقة الدفع:
"""
                    for method, data in report.get('revenue', {}).get('by_payment_method', {}).items():
                        report_text += f"- {method}: ${data.get('total', 0):.2f}\n"
            elif report_type == "تقرير المرضى":
                selected_row = self.patients_table.currentRow()
                if selected_row >= 0:
                    patient_id = int(self.patients_table.item(selected_row, 0).text())
                    patient_name = self.patients_table.item(selected_row, 1).text()
                    report = self.reports_manager.generate_patient_report(patient_id)
                    if report:
                        report_text = f"""تقرير المريض - {patient_name}

إجمالي الزيارات: {report['summary'].get('total_visits', 0)}
إجمالي المدفوع: ${report['summary'].get('total_paid', 0):.2f}
المتبقي: ${report['summary'].get('total_remaining', 0):.2f}
آخر زيارة: {report['summary'].get('last_visit_date', 'غير معروف')}

الزيارات:
"""
                        for i, visit in enumerate(report.get('visits', []), 1):
                            report_text += f"{i}. {visit.get('date', '')} - {visit.get('case', '')} - ${visit.get('total', 0):.2f}\n"
                    else:
                        report_text = f"لا توجد بيانات للمريض: {patient_name}"
                else:
                    QMessageBox.information(self, "تقرير المرضى", "يرجى اختيار مريض من صفحة المرضى لتوليد تقريره")
                    return
            elif report_type == "تقرير الأطباء":
                selected_row = self.doctors_table.currentRow()
                if selected_row >= 0:
                    doctor_id = int(self.doctors_table.item(selected_row, 0).text())
                    doctor_name = self.doctors_table.item(selected_row, 1).text()
                    report = self.reports_manager.generate_doctor_report(doctor_id)
                    if report:
                        report_text = f"""تقرير الطبيب - {doctor_name}

إجمالي الزيارات: {report['summary'].get('total_visits', 0)}
إجمالي الإيرادات: ${report['summary'].get('total_revenue', 0):.2f}
متوسط المبلغ: ${report['summary'].get('average_amount', 0):.2f}
الحالات الحالية: {report['summary'].get('current_cases', 0)}

الزيارات الأخيرة:
"""
                        for i, visit in enumerate(report.get('recent_visits', []), 1):
                            report_text += f"{i}. {visit.get('date', '')} - {visit.get('patient', '')} - ${visit.get('amount', 0):.2f}\n"
                    else:
                        report_text = f"لا توجد بيانات للطبيب: {doctor_name}"
                else:
                    QMessageBox.information(self, "تقرير الأطباء", "يرجى اختيار طبيب من صفحة الأطباء لتوليد تقريره")
                    return
            elif report_type == "تقرير المخزون":
                report = self.reports_manager.generate_stock_report()
                if report:
                    report_text = f"""تقرير المخزون

إجمالي المواد: {report['summary'].get('total_items', 0)}
القيمة التقديرية: ${report['summary'].get('total_value', 0):.2f}
مواد تحت الحد الأدنى: {report['summary'].get('low_stock_count', 0)}

المواد التي تحت الحد الأدنى:
"""
                    for item in report.get('low_stock', []):
                        report_text += f"- {item.get('name', '')}: {item.get('quantity', 0)}/{item.get('minimum', 0)} {item.get('unit', '')}\n"
            elif report_type == "تقرير شامل":
                report = self.reports_manager.generate_comprehensive_report()
                if report:
                    report_text = f"""تقرير شامل - {report['timestamp']}

إجمالي المرضى: {report['system_summary'].get('total_patients', 0)}
إجمالي الأطباء: {report['system_summary'].get('total_doctors', 0)}
إجمالي الزيارات: {report['system_summary'].get('total_visits', 0)}
الزيارات النشطة: {report['system_summary'].get('active_visits', 0)}

التنبيهات:
"""
                    for alert in report.get('alerts', []):
                        if alert['type'] == 'low_stock':
                            report_text += f"- مخزون منخفض: {alert['item']} ({alert['current']}/{alert['minimum']})\n"
                        elif alert['type'] == 'pending_payments':
                            report_text += f"- مدفوعات معلقة: {alert['count']} دفعة (${alert['amount']:.2f})\n"
            else:
                report_text = f"""تقرير: {report_type}

الفترة: من {start_date} إلى {end_date}

(هذا النوع من التقارير قيد التطوير)"""
        except Exception as e:
            report_text = f"""خطأ في توليد التقرير:

نوع التقرير: {report_type}
الفترة: {start_date} إلى {end_date}

الخطأ: {str(e)}

يرجى التحقق من البيانات والمحاولة مرة أخرى."""
        self.report_text.setPlainText(report_text)


    def export_report(self):
        report_type = self.report_type_combo.currentText()
        start_date = self.report_from_date.date().toString("yyyy-MM-dd")
        end_date = self.report_to_date.date().toString("yyyy-MM-dd")
        
        try:
            if report_type == "تقرير يومي":
                success, message = self.telegram.export_daily_report()
            elif report_type == "تقرير مالي":
                success, message = self.telegram.export_financial_report(start_date, end_date)
            elif report_type == "تقرير المخزون":
                success, message = self.telegram.export_stock_report()
            elif report_type == "تقرير المرضى":
                # Get selected patient
                selected_row = self.patients_table.currentRow()
                if selected_row >= 0:
                    patient_id = int(self.patients_table.item(selected_row, 0).text())
                    success, message = self.telegram.export_patient_report(patient_id)
                else:
                    QMessageBox.warning(self, "تحذير", "يرجى اختيار مريض من جدول المرضى أولاً")
                    return
            elif report_type == "تقرير الأطباء":
                # Get selected doctor
                selected_row = self.doctors_table.currentRow()
                if selected_row >= 0:
                    doctor_id = int(self.doctors_table.item(selected_row, 0).text())
                    success, message = self.telegram.export_doctor_report(doctor_id)
                else:
                    QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب من جدول الأطباء أولاً")
                    return
            else:
                message = "هذا النوع من التقارير غير مدعوم للتصدير عبر Telegram"
                QMessageBox.information(self, "معلومة", message)
                return
            
            if success:
                QMessageBox.information(self, "نجاح", "تم إرسال التقرير بنجاح عبر Telegram")
            else:
                QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {message}")
        
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {str(e)}")

    def export_report_to_file(self):
        report_text = self.report_text.toPlainText()
        if not report_text.strip():
            QMessageBox.warning(self, "تحذير", "لا يوجد تقرير لحفظه")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, 
            "حفظ التقرير", 
            "", 
            "Text Files (*.txt);;CSV Files (*.csv)"
        )
        
        if file_path:
            try:
                if file_path.endswith('.csv'):
                    with open(file_path, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        for line in report_text.split('\n'):
                            writer.writerow([line])
                else:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(report_text)
                QMessageBox.information(self, "نجاح", f"تم حفظ التقرير في: {file_path}")
            except Exception as e:
                QMessageBox.warning(self, "خطأ", f"فشل في حفظ الملف: {str(e)}")

    def export_daily_report(self):
        success, message = self.telegram.export_daily_report()
        if success:
            QMessageBox.information(self, "نجاح", "تم إرسال التقرير اليومي بنجاح")
        else:
            QMessageBox.warning(self, "خطأ", f"فشل في إرسال التقرير: {message}")

    # SETTINGS METHODS
    def save_settings(self):
        try:
            hospital_name = self.hospital_name_input.text()
            default_fee = self.default_fee_input.value()
            bot_token = self.telegram_bot_token.text()
            chat_id = self.telegram_chat_id.text()
            self.db.execute_query("""
                UPDATE settings SET hospital_name = ?, telegram_bot_token = ?, 
                telegram_chat_id = ?, consultation_fee_default = ? WHERE id = 1
            """, (hospital_name, bot_token, chat_id, default_fee))
            QMessageBox.information(self, "نجاح", "تم حفظ الإعدادات بنجاح")
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"فشل في حفظ الإعدادات: {str(e)}")

    def test_telegram_connection(self):
        success, message = self.telegram.test_connection()
        if success:
            QMessageBox.information(self, "نجاح", "تم اختبار الاتصال بنجاح!\nالبوت يعمل بشكل صحيح.")
        else:
            QMessageBox.warning(self, "خطأ", f"فشل اختبار الاتصال:\n{message}")

    def show_telegram_guide(self):
        guide = """🔧 إعداد بوت Telegram:
1. ابحث عن @BotFather في Telegram
2. أرسل /newbot لإنشاء بوت جديد
3. اتبع التعليمات لاختيار اسم ومعرف للبوت
4. احفظ رمز البوت (Token) الذي سيعطيه لك BotFather
5. أرسل رسالة إلى البوت الذي أنشأته
6. احصل على معرف الدردشة (Chat ID) عن طريق:
- زيارة: https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
- ابحث عن "chat":{"id":123456789 في النتيجة

📝 ملاحظات:
- تأكد من إرسال رسالة للبوت أولاً (/start)
- تأكد من أن البوت لديه صلاحية إرسال الرسائل"""
        QMessageBox.information(self, "دليل إعداد Telegram", guide)

    def load_settings_ui(self):
        try:
            settings = self.db.execute_query("SELECT * FROM settings WHERE id = 1")
            if settings:
                setting = settings[0]
                self.hospital_name_input.setText(setting[1] if setting[1] else "")
                self.default_fee_input.setValue(float(setting[4]) if setting[4] else 50.0)
                self.telegram_bot_token.setText(setting[2] if setting[2] else "")
                self.telegram_chat_id.setText(setting[3] if setting[3] else "")
        except Exception as e:
            print(f"Error loading settings: {e}")

    # VISIT MANAGEMENT METHODS - FIXED
    def load_visits(self):
        visits = self.db.execute_query("""
            SELECT v.id, v.visit_number, v.visit_date, p.name, d.name, 
                   v.total_amount, v.paid_amount, v.remaining_amount, v.status
            FROM visits v
            LEFT JOIN patients p ON v.patient_id = p.id
            LEFT JOIN doctors d ON v.doctor_id = d.id
            ORDER BY v.visit_date DESC
            LIMIT 100
        """)
        self.visits_table.setRowCount(len(visits))
        for i, visit in enumerate(visits):
            self.visits_table.setItem(i, 0, QTableWidgetItem(visit[1]))
            self.visits_table.setItem(i, 1, QTableWidgetItem(visit[2]))
            self.visits_table.setItem(i, 2, QTableWidgetItem(visit[3] or "غير معروف"))
            self.visits_table.setItem(i, 3, QTableWidgetItem(visit[4] or "غير معروف"))
            self.visits_table.setItem(i, 4, QTableWidgetItem(f"${visit[5]:.2f}" if visit[5] else "$0.00"))
            self.visits_table.setItem(i, 5, QTableWidgetItem(f"${visit[6]:.2f}" if visit[6] else "$0.00"))
            self.visits_table.setItem(i, 6, QTableWidgetItem(f"${visit[7]:.2f}" if visit[7] else "$0.00"))
            status_item = QTableWidgetItem(visit[8] or "غير معروف")
            if visit[8] == 'completed': status_item.setForeground(QColor(40, 167, 69))
            elif visit[8] == 'pending': status_item.setForeground(QColor(255, 193, 7))
            elif visit[8] == 'cancelled': status_item.setForeground(QColor(220, 53, 69))
            self.visits_table.setItem(i, 7, status_item)
            
    def print_visit_receipt(self):
            """
            FIXED: This method was missing, causing the AttributeError.
            This is a placeholder for the logic from your old project.
            """
            selected_row = self.visits_table.currentRow()
            if selected_row < 0:
                QMessageBox.warning(self, "تحذير", "يرجى اختيار زيارة من القائمة أولاً")
                return
                
            # Assuming Visit ID is in the first column (index 0)
            visit_id_item = self.visits_table.item(selected_row, 0)
            if visit_id_item:
                visit_no = visit_id_item.text()
                QMessageBox.information(self, "طباعة", f"جاري تحضير الطباعة للزيارة رقم: {visit_no}\n(انتظار كود الطابعة الخاص بك)")

    def on_doctor_changed(self):
        """
        FIXED: Missing method connected to self.doctor_combo.currentIndexChanged.
        Prevents crash on tab initialization.
        """
        pass
    def filter_visits(self):
        date = self.visit_date_filter.date().toString("yyyy-MM-dd")
        status = self.visit_status_filter.currentText()
        query = """
            SELECT v.id, v.visit_number, v.visit_date, p.name, d.name, 
                   v.total_amount, v.paid_amount, v.remaining_amount, v.status
            FROM visits v
            LEFT JOIN patients p ON v.patient_id = p.id
            LEFT JOIN doctors d ON v.doctor_id = d.id
            WHERE DATE(v.visit_date) = ?
        """
        params = [date]
        if status != "الكل":
            query += " AND v.status = ?"
            params.append(status.lower())
        query += " ORDER BY v.visit_date DESC"
        visits = self.db.execute_query(query, tuple(params))
        self.visits_table.setRowCount(len(visits))
        for i, visit in enumerate(visits):
            self.visits_table.setItem(i, 0, QTableWidgetItem(visit[1]))
            self.visits_table.setItem(i, 1, QTableWidgetItem(visit[2]))
            self.visits_table.setItem(i, 2, QTableWidgetItem(visit[3] or "غير معروف"))
            self.visits_table.setItem(i, 3, QTableWidgetItem(visit[4] or "غير معروف"))
            self.visits_table.setItem(i, 4, QTableWidgetItem(f"${visit[5]:.2f}" if visit[5] else "$0.00"))
            self.visits_table.setItem(i, 5, QTableWidgetItem(f"${visit[6]:.2f}" if visit[6] else "$0.00"))
            self.visits_table.setItem(i, 6, QTableWidgetItem(f"${visit[7]:.2f}" if visit[7] else "$0.00"))
            status_item = QTableWidgetItem(visit[8] or "غير معروف")
            if visit[8] == 'completed': status_item.setForeground(QColor(40, 167, 69))
            elif visit[8] == 'pending': status_item.setForeground(QColor(255, 193, 7))
            elif visit[8] == 'cancelled': status_item.setForeground(QColor(220, 53, 69))
            self.visits_table.setItem(i, 7, status_item)

    def view_visit_details(self):
        selected_row = self.visits_table.currentRow()
        if selected_row >= 0:
            visit_id = self.visits_table.item(selected_row, 0).text()
            visit_data = self.db.execute_query("""
                SELECT v.*, p.name as patient_name, d.name as doctor_name 
                FROM visits v 
                LEFT JOIN patients p ON v.patient_id = p.id 
                LEFT JOIN doctors d ON v.doctor_id = d.id 
                WHERE v.visit_number = ?
            """, (visit_id,))
            if visit_data:
                visit = visit_data[0]
                details = f"""تفاصيل الزيارة رقم: {visit_id}

المريض: {visit[15] or 'غير معروف'}
الطبيب: {visit[16] or 'غير معروف'}
التاريخ: {visit[3]}
وصف الحالة: {visit[4]}
المبلغ الإجمالي: ${visit[5]:.2f}
طريقة الدفع: {visit[6]}
المبلغ المدفوع: ${visit[7]:.2f}
المبلغ المتبقي: ${visit[8]:.2f}
الحالة: {visit[9]}"""
                QMessageBox.information(self, "تفاصيل الزيارة", details)
            else:
                QMessageBox.warning(self, "تحذير", "لم يتم العثور على بيانات الزيارة")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار زيارة لعرض تفاصيلها")

    def update_visit_status(self):
        selected_row = self.visits_table.currentRow()
        if selected_row >= 0:
            visit_id = self.visits_table.item(selected_row, 0).text()
            statuses = ["مكتمل", "في الانتظار", "ملغي"]
            status, ok = QInputDialog.getItem(self, "تحديث حالة الزيارة", "اختر الحالة الجديدة:", statuses, 0, False)
            if ok and status:
                new_status = 'completed' if status == "مكتمل" else 'pending' if status == "في الانتظار" else 'cancelled'
                try:
                    self.db.execute_query("UPDATE visits SET status = ? WHERE visit_number = ?", (new_status, visit_id))
                    QMessageBox.information(self, "نجاح", f"تم تحديث حالة الزيارة {visit_id} إلى {status}")
                    self.load_visits()
                except Exception as e:
                    QMessageBox.warning(self, "خطأ", f"فشل في تحديث الحالة: {str(e)}")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار زيارة لتحديث حالتها")

    def add_payment_to_visit(self):
        selected_row = self.visits_table.currentRow()
        if selected_row >= 0:
            visit_id = self.visits_table.item(selected_row, 0).text()
            current_remaining = float(self.visits_table.item(selected_row, 6).text().replace('$', ''))
            if current_remaining <= 0:
                QMessageBox.information(self, "إضافة دفعة", "هذه الزيارة مدفوعة بالكامل")
                return
            amount, ok = QInputDialog.getDouble(self, "إضافة دفعة", f"أدخل مبلغ الدفعة (المتبقي: ${current_remaining:.2f}):", 0.0, 0.0, current_remaining, 2)
            if ok and amount > 0:
                try:
                    current_paid = float(self.visits_table.item(selected_row, 5).text().replace('$', ''))
                    new_paid = current_paid + amount
                    new_remaining = current_remaining - amount
                    new_status = 'completed' if new_remaining <= 0 else 'pending'
                    self.db.execute_query("""
                        UPDATE visits 
                        SET paid_amount = ?, remaining_amount = ?, status = ? 
                        WHERE visit_number = ?
                    """, (new_paid, new_remaining, new_status, visit_id))
                    QMessageBox.information(self, "نجاح", f"تم إضافة دفعة ${amount:.2f} للزيارة {visit_id}")
                    self.load_visits()
                except Exception as e:
                    QMessageBox.warning(self, "خطأ", f"فشل في إضافة الدفعة: {str(e)}")
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار زيارة لإضافة دفعة")


    # STOCK LOADING
    def load_stock(self):
        stock_items = self.stock_manager.get_stock_items()
        self.stock_table.setRowCount(len(stock_items))
        for i, item in enumerate(stock_items):
            self.stock_table.setItem(i, 0, QTableWidgetItem(str(item['id'])))
            self.stock_table.setItem(i, 1, QTableWidgetItem(item['item_name']))
            self.stock_table.setItem(i, 2, QTableWidgetItem(item['category'] or ""))
            quantity_item = QTableWidgetItem(str(item['quantity']))
            if item['quantity'] <= item['minimum_quantity']:
                quantity_item.setForeground(QColor(220, 53, 69))
            self.stock_table.setItem(i, 3, quantity_item)
            self.stock_table.setItem(i, 4, QTableWidgetItem(item['unit'] or ""))
            self.stock_table.setItem(i, 5, QTableWidgetItem(str(item['minimum_quantity'])))
            self.stock_table.setItem(i, 6, QTableWidgetItem(item['last_updated'] or ""))
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            use_btn = QPushButton("استخدام")
            use_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:60px} QPushButton:hover{background-color:#218838}")
            use_btn.setProperty('item_id', item['id'])
            use_btn.clicked.connect(lambda checked, iid=item['id']: self.use_stock_item(iid))
            actions_layout.addWidget(use_btn)
            actions_layout.addStretch()
            self.stock_table.setCellWidget(i, 7, actions_widget)

    def use_stock_item(self, item_id):
        stock_items = self.db.execute_query("SELECT item_name, quantity FROM stock WHERE id = ?", (item_id,))
        if stock_items:
            item_name = stock_items[0][0]
            quantity = stock_items[0][1]
            if quantity > 0:
                for i in range(self.material_combo.count()):
                    if self.material_combo.itemData(i) == item_id:
                        self.material_combo.setCurrentIndex(i)
                        QMessageBox.information(self, "نجاح", f"تم اختيار المادة: {item_name}")
                        break
            else:
                QMessageBox.warning(self, "تحذير", "هذه المادة غير متوفرة في المخزون")

    # CONTRIBUTORS LOADING
    def load_contributors(self):
        contributors = self.contributors_manager.get_contributors()
        self.contributors_table.setRowCount(len(contributors))
        for i, contributor in enumerate(contributors):
            self.contributors_table.setItem(i, 0, QTableWidgetItem(str(contributor['id'])))
            self.contributors_table.setItem(i, 1, QTableWidgetItem(contributor['name']))
            self.contributors_table.setItem(i, 2, QTableWidgetItem(contributor['type']))
            self.contributors_table.setItem(i, 3, QTableWidgetItem(contributor.get('contact', '')))
            balance_item = QTableWidgetItem(f"${contributor.get('balance', 0):.2f}")
            if contributor.get('balance', 0) < 0: balance_item.setForeground(QColor(220, 53, 69))
            self.contributors_table.setItem(i, 4, balance_item)
            self.contributors_table.setItem(i, 5, QTableWidgetItem(f"${contributor.get('salary', 0):.2f}"))
            self.contributors_table.setItem(i, 6, QTableWidgetItem(contributor.get('last_payment_date', '') or ""))
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            pay_btn = QPushButton("دفع")
            pay_btn.setStyleSheet("QPushButton{background-color:#28a745;color:white;border:none;padding:5px;border-radius:3px;font-size:12px;min-width:40px} QPushButton:hover{background-color:#218838}")
            pay_btn.setProperty('contributor_id', contributor['id'])
            pay_btn.clicked.connect(lambda checked, cid=contributor['id']: self.pay_contributor_direct(cid))
            actions_layout.addWidget(pay_btn)
            actions_layout.addStretch()
            self.contributors_table.setCellWidget(i, 7, actions_widget)

    def pay_contributor_direct(self, contributor_id):
        dialog = PaymentDialog(self.db, contributor_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_contributors()
            self.load_dashboard()

    def load_users(self):
        pass

    # PERMISSION METHODS
    def check_user_permissions(self):
        user_role = self.user.get('role', 'receptionist')
        access_level = self.user.get('access_level', 'receptionist')
        if access_level == 'receptionist':
            for i in range(self.tabs.count()):
                tab_text = self.tabs.tabText(i)
                if tab_text in ["الإعدادات", "المساهمين", "المخزون"]:
                    self.tabs.setTabEnabled(i, False)
        elif access_level == 'admin':
            for i in range(self.tabs.count()):
                self.tabs.setTabEnabled(i, True)

    # PATIENT SEARCH
    def search_patient(self):
        dialog = PatientSearchDialog(self.db)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            patient = dialog.get_selected_patient()
            if patient:
                self.current_patient = patient
                self.patient_name_input.setText(patient['name'])
                patients = self.db.execute_query("SELECT phone FROM patients WHERE id = ?", (patient['id'],))
                if patients and patients[0][0]:
                    self.patient_phone_input.setText(patients[0][0])

    def select_patient_from_table(self, patient_id):
        patients = self.db.execute_query("SELECT id, name, phone FROM patients WHERE id = ?", (patient_id,))
        if patients:
            patient = patients[0]
            self.current_patient = {'id': patient[0], 'name': patient[1]}
            self.patient_name_input.setText(patient[1])
            self.patient_phone_input.setText(patient[2] if patient[2] else "")

    # DOCTOR SEARCH
    def select_doctor(self):
        dialog = DoctorSearchDialog(self.db)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            doctor = dialog.get_selected_doctor()
            if doctor:
                self.current_doctor = doctor
                index = self.doctor_combo.findData(doctor['id'])
                if index >= 0:
                    self.doctor_combo.setCurrentIndex(index)
                doctors = self.db.execute_query("SELECT current_cases FROM doctors WHERE id = ?", (doctor['id'],))
                if doctors:
                    self.current_cases_label.setText(str(doctors[0][0]))

    def select_doctor_from_table(self, doctor_id):
        doctors = self.db.execute_query("SELECT id, name, current_cases FROM doctors WHERE id = ?", (doctor_id,))
        if doctors:
            doctor = doctors[0]
            self.current_doctor = {'id': doctor[0], 'name': doctor[1]}
            index = self.doctor_combo.findData(doctor[0])
            if index >= 0:
                self.doctor_combo.setCurrentIndex(index)
            self.current_cases_label.setText(str(doctor[2]))

    def on_doctor_changed(self, index):
        if index >= 0:
            doctor_id = self.doctor_combo.currentData()
            if doctor_id:
                doctors = self.db.execute_query("SELECT current_cases FROM doctors WHERE id = ?", (doctor_id,))
                if doctors:
                    self.current_cases_label.setText(str(doctors[0][0]))
                    self.current_doctor = {'id': doctor_id, 'name': self.doctor_combo.currentText()}

class DoctorSearchDialog(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.selected_doctor = None
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("بحث عن طبيب")
        self.setFixedSize(800, 500)
        self.setStyleSheet("QDialog{background-color:#1e1e1e} QLabel{color:white} QLineEdit{background-color:#2d2d2d;color:white;border:1px solid #505050;border-radius:5px;padding:8px;font-size:14px} QLineEdit:focus{border-color:#28a745;background-color:#353535} QPushButton{background-color:#404040;color:white;border:1px solid #505050;border-radius:5px;padding:8px 16px;font-size:14px} QPushButton:hover{background-color:#505050;border-color:#666666} QTableWidget{background-color:#2d2d2d;alternate-background-color:#252525;color:white;gridline-color:#505050;border:1px solid #505050;border-radius:5px;selection-background-color:#28a745;selection-color:white} QHeaderView::section{background-color:#404040;color:white;padding:8px;border:1px solid #505050;font-weight:bold}")
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        search_row = QHBoxLayout()
        search_label = QLabel("بحث:")
        search_label.setStyleSheet("font-size:14px;font-weight:bold")
        search_row.addWidget(search_label)
        self.search_input = QLineEdit()
        self.search_input.setMinimumHeight(40)
        self.search_input.setPlaceholderText("بحث باسم الطبيب أو التخصص...")
        self.search_input.textChanged.connect(self.search_doctors)
        search_row.addWidget(self.search_input)
        layout.addLayout(search_row)
        self.doctors_table = QTableWidget()
        self.doctors_table.setColumnCount(6)
        self.doctors_table.setHorizontalHeaderLabels(["ID", "الاسم", "التخصص", "الهاتف", "رسوم الكشف", "الحالات الحالية"])
        self.doctors_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.doctors_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.doctors_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.doctors_table.doubleClicked.connect(self.select_doctor)
        layout.addWidget(self.doctors_table)
        buttons = QHBoxLayout()
        buttons.addStretch()
        select_btn = QPushButton("اختيار")
        select_btn.setMinimumHeight(45)
        select_btn.clicked.connect(self.select_current_doctor)
        buttons.addWidget(select_btn)
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.setMinimumHeight(45)
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)
        self.load_all_doctors()
    
    def load_all_doctors(self):
        from doctors import DoctorsManager
        doctors_manager = DoctorsManager(self.db)
        doctors = doctors_manager.get_doctors()
        self.display_doctors(doctors)
    
    def search_doctors(self):
        search_term = self.search_input.text()
        from doctors import DoctorsManager
        doctors_manager = DoctorsManager(self.db)
        all_doctors = doctors_manager.get_doctors()
        if search_term:
            filtered_doctors = [doc for doc in all_doctors if search_term.lower() in doc['name'].lower() or (doc.get('specialization') and search_term.lower() in doc['specialization'].lower())]
        else:
            filtered_doctors = all_doctors
        self.display_doctors(filtered_doctors)
    
    def display_doctors(self, doctors):
        self.doctors_table.setRowCount(len(doctors))
        for i, doctor in enumerate(doctors):
            self.doctors_table.setItem(i, 0, QTableWidgetItem(str(doctor['id'])))
            self.doctors_table.setItem(i, 1, QTableWidgetItem(doctor['name']))
            self.doctors_table.setItem(i, 2, QTableWidgetItem(doctor.get('specialization', '')))
            self.doctors_table.setItem(i, 3, QTableWidgetItem(doctor.get('phone', '')))
            self.doctors_table.setItem(i, 4, QTableWidgetItem(f"${doctor.get('consultation_fee', 0):.2f}"))
            self.doctors_table.setItem(i, 5, QTableWidgetItem(str(doctor.get('current_cases', 0))))
    
    def select_current_doctor(self):
        selected_row = self.doctors_table.currentRow()
        if selected_row >= 0:
            doctor_id = int(self.doctors_table.item(selected_row, 0).text())
            doctor_name = self.doctors_table.item(selected_row, 1).text()
            self.selected_doctor = {'id': doctor_id, 'name': doctor_name}
            self.accept()
        else:
            QMessageBox.warning(self, "تحذير", "يرجى اختيار طبيب من القائمة")
    
    def select_doctor(self, index):
        doctor_id = int(self.doctors_table.item(index.row(), 0).text())
        doctor_name = self.doctors_table.item(index.row(), 1).text()
        self.selected_doctor = {'id': doctor_id, 'name': doctor_name}
        self.accept()
    
    def get_selected_doctor(self):
        return self.selected_doctor

# MAIN APPLICATION
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    from database_hospital import Database
    db = Database()
    test_user = {'id': 1, 'username': 'admin', 'name': 'مدير النظام', 'role': 'admin', 'access_level': 'admin'}
    window = ModernHospitalPOS(db, test_user)
    window.show()
    sys.exit(app.exec())