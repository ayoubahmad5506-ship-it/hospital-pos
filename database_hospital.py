# database_hospital.py - HOSPITAL POS VERSION
import sqlite3
import os
from datetime import datetime

class Database:
    def __init__(self):
        self.db_file = "Hospital_Database.db"
        self.initialize()
    
    def get_data(self):
        """Get all data from the database in a structured format"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        data = {
            'users': [],
            'patients': [],
            'doctors': [],
            'stock': [],
            'contributors': [],
            'visits': [],
            'visit_items': [],
            'settings': [],
            'reports': []
        }
        
        try:
            # Get users
            cursor.execute("SELECT * FROM users")
            users_data = cursor.fetchall()
            for row in users_data:
                user_dict = {
                    'id': row[0], 
                    'username': row[1], 
                    'password': row[2],
                    'name': row[3],
                    'role': row[4],
                    'access_level': row[5] if len(row) > 5 else 'receptionist'
                }
                data['users'].append(user_dict)
        except Exception as e:
            print(f"Error loading users: {e}")
            data['users'] = []
        
        try:
            # Get patients
            cursor.execute("SELECT * FROM patients")
            data['patients'] = [{
                'id': row[0],
                'name': row[1],
                'phone': row[2],
                'age': row[3],
                'gender': row[4],
                'address': row[5],
                'created_date': row[6],
                'notes': row[7]
            } for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error loading patients: {e}")
            data['patients'] = []
        
        try:
            # Get doctors
            cursor.execute("SELECT * FROM doctors")
            data['doctors'] = [{
                'id': row[0],
                'name': row[1],
                'specialization': row[2],
                'phone': row[3],
                'consultation_fee': row[4],
                'current_cases': row[5],
                'total_cases_today': row[6],
                'last_reset_date': row[7]
            } for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error loading doctors: {e}")
            data['doctors'] = []
        
        try:
            # Get stock
            cursor.execute("SELECT * FROM stock")
            data['stock'] = [{
                'id': row[0],
                'item_name': row[1],
                'category': row[2],
                'quantity': row[3],
                'unit': row[4],
                'minimum_quantity': row[5],
                'last_updated': row[6],
                'notes': row[7]
            } for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error loading stock: {e}")
            data['stock'] = []
        
        try:
            # Get contributors (suppliers/employees)
            cursor.execute("SELECT * FROM contributors")
            data['contributors'] = [{
                'id': row[0],
                'name': row[1],
                'type': row[2],  # supplier or employee
                'contact': row[3],
                'balance': row[4],
                'salary': row[5],
                'last_payment_date': row[6],
                'notes': row[7]
            } for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error loading contributors: {e}")
            data['contributors'] = []
        
        try:
            # Get visits
            cursor.execute("SELECT * FROM visits")
            visits_data = []
            for row in cursor.fetchall():
                visit = {
                    'id': row[0],
                    'patient_id': row[1],
                    'doctor_id': row[2],
                    'visit_date': row[3],
                    'case_description': row[4],
                    'total_amount': row[5],
                    'payment_method': row[6],
                    'paid_amount': row[7],
                    'remaining_amount': row[8],
                    'status': row[9],
                    'notes': row[10],
                    'visit_number': row[11]
                }
                visits_data.append(visit)
            data['visits'] = visits_data
        except Exception as e:
            print(f"Error loading visits: {e}")
            data['visits'] = []
        
        try:
            # Get visit items
            cursor.execute("SELECT * FROM visit_items")
            data['visit_items'] = [{
                'id': row[0],
                'visit_id': row[1],
                'item_type': row[2],  # consultation, medication, procedure, etc.
                'item_name': row[3],
                'quantity': row[4],
                'unit_price': row[5],
                'total': row[6],
                'stock_item_id': row[7] if len(row) > 7 else None
            } for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error loading visit_items: {e}")
            data['visit_items'] = []
        
        try:
            # Get settings
            cursor.execute("SELECT * FROM settings")
            settings_data = cursor.fetchone()
            if settings_data:
                data['settings'] = {
                    'id': settings_data[0], 
                    'hospital_name': settings_data[1],
                    'telegram_bot_token': settings_data[2] if len(settings_data) > 2 else '', 
                    'telegram_chat_id': settings_data[3] if len(settings_data) > 3 else '', 
                    'printer_name': settings_data[4] if len(settings_data) > 4 else 'XP-80C',
                    'network_printer_ip': settings_data[5] if len(settings_data) > 5 else '',
                    'network_printer_port': settings_data[6] if len(settings_data) > 6 else 9100,
                    'consultation_fee_default': float(settings_data[7]) if len(settings_data) > 7 and settings_data[7] else 50.0
                }
            else:
                data['settings'] = {
                    'hospital_name': 'المستشفى العام',
                    'telegram_bot_token': '', 
                    'telegram_chat_id': '', 
                    'printer_name': 'XP-80C',
                    'network_printer_ip': '',
                    'network_printer_port': 9100,
                    'consultation_fee_default': 50.0
                }
        except Exception as e:
            print(f"Error loading settings: {e}")
            data['settings'] = {
                'hospital_name': 'المستشفى العام',
                'telegram_bot_token': '', 
                'telegram_chat_id': '', 
                'printer_name': 'XP-80C',
                'network_printer_ip': '',
                'network_printer_port': 9100,
                'consultation_fee_default': 50.0
            }
        
        conn.close()
        return data
    
    def initialize(self):
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create tables if they don't exist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'receptionist',
                access_level TEXT NOT NULL DEFAULT 'receptionist'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                age INTEGER,
                gender TEXT,
                address TEXT,
                created_date TEXT NOT NULL,
                notes TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                specialization TEXT,
                phone TEXT,
                consultation_fee REAL DEFAULT 50.0,
                current_cases INTEGER DEFAULT 0,
                total_cases_today INTEGER DEFAULT 0,
                last_reset_date TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT,
                quantity INTEGER NOT NULL DEFAULT 0,
                unit TEXT DEFAULT 'piece',
                minimum_quantity INTEGER DEFAULT 10,
                last_updated TEXT NOT NULL,
                notes TEXT
            )
        ''')

        # Stock transactions table (for tracking stock changes)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_item_id INTEGER NOT NULL,
                quantity_change INTEGER NOT NULL,
                reason TEXT,
                transaction_date TEXT NOT NULL,
                FOREIGN KEY (stock_item_id) REFERENCES stock (id)
            )
        ''')

        # Expenses table (for tracking hospital expenses)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL,  -- 'salaries', 'supplies', 'utilities', 'other'
                description TEXT NOT NULL,
                amount REAL NOT NULL DEFAULT 0,
                paid_to TEXT,
                payment_method TEXT DEFAULT 'cash',
                notes TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contributors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,  -- 'supplier' or 'employee'
                contact TEXT,
                balance REAL DEFAULT 0,
                salary REAL DEFAULT 0,
                last_payment_date TEXT,
                notes TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                visit_date TEXT NOT NULL,
                case_description TEXT,
                total_amount REAL NOT NULL DEFAULT 0,
                payment_method TEXT NOT NULL DEFAULT 'cash',
                paid_amount REAL NOT NULL DEFAULT 0,
                remaining_amount REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',  -- pending, completed, cancelled
                notes TEXT,
                visit_number TEXT NOT NULL,
                FOREIGN KEY (patient_id) REFERENCES patients (id),
                FOREIGN KEY (doctor_id) REFERENCES doctors (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS visit_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_id INTEGER NOT NULL,
                item_type TEXT NOT NULL,  -- consultation, medication, procedure, test
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL DEFAULT 0,
                total REAL NOT NULL DEFAULT 0,
                stock_item_id INTEGER,
                FOREIGN KEY (visit_id) REFERENCES visits (id) ON DELETE CASCADE,
                FOREIGN KEY (stock_item_id) REFERENCES stock (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hospital_name TEXT DEFAULT 'المستشفى العام',
                telegram_bot_token TEXT,
                telegram_chat_id TEXT,
                printer_name TEXT DEFAULT 'XP-80C',
                network_printer_ip TEXT,
                network_printer_port INTEGER DEFAULT 9100,
                consultation_fee_default REAL DEFAULT 50.0
            )
        ''')
        
        # Check and insert default data
        self._check_and_insert_defaults(cursor)
        
        conn.commit()
        conn.close()
        
        print("Hospital Database initialized successfully!")
    
    def _check_and_insert_defaults(self, cursor):
        """Insert default data if tables are empty"""
        
        # Check if users table is empty
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            default_users = [
                ('admin', 'admin123', 'مدير النظام', 'admin', 'admin'),
                ('reception1', 'recep123', 'موظف الاستقبال 1', 'receptionist', 'receptionist'),
                ('reception2', 'recep123', 'موظف الاستقبال 2', 'receptionist', 'receptionist'),
                ('reception3', 'recep123', 'موظف الاستقبال 3', 'receptionist', 'receptionist'),
                ('reception4', 'recep123', 'موظف الاستقبال 4', 'receptionist', 'receptionist'),
                ('reception5', 'recep123', 'موظف الاستقبال 5', 'receptionist', 'receptionist')
            ]
            for user in default_users:
                cursor.execute(
                    "INSERT INTO users (username, password, name, role, access_level) VALUES (?, ?, ?, ?, ?)",
                    user
                )
            print("Created default users")
        
        # Check if doctors table is empty
        cursor.execute("SELECT COUNT(*) FROM doctors")
        if cursor.fetchone()[0] == 0:
            default_doctors = [
                ('د. أحمد محمد', 'طب عام', '0123456789', 50.0),
                ('د. سارة خالد', 'أمراض باطنية', '0112345678', 70.0),
                ('د. عمر علي', 'جراحة', '0101234567', 100.0),
                ('د. فاطمة حسن', 'أطفال', '0151234567', 60.0)
            ]
            for doctor in default_doctors:
                cursor.execute(
                    "INSERT INTO doctors (name, specialization, phone, consultation_fee) VALUES (?, ?, ?, ?)",
                    doctor
                )
            print("Created default doctors")
        
        # Check if stock table is empty
        cursor.execute("SELECT COUNT(*) FROM stock")
        if cursor.fetchone()[0] == 0:
            default_stock = [
                ('باراسيتامول 500mg', 'أدوية', 100, 'علبة', 20, datetime.now().strftime('%Y-%m-%d')),
                ('إيبوبروفين 400mg', 'أدوية', 50, 'علبة', 15, datetime.now().strftime('%Y-%m-%d')),
                ('مضاد حيوي أموكسيسيلين', 'أدوية', 30, 'علبة', 10, datetime.now().strftime('%Y-%m-%d')),
                ('حقنة 5ml', 'مستهلكات طبية', 200, 'قطعة', 50, datetime.now().strftime('%Y-%m-%d')),
                ('قفازات طبية', 'مستهلكات طبية', 500, 'زوج', 100, datetime.now().strftime('%Y-%m-%d')),
                ('كمامات طبية', 'مستهلكات طبية', 1000, 'قطعة', 200, datetime.now().strftime('%Y-%m-%d'))
            ]
            for item in default_stock:
                cursor.execute(
                    "INSERT INTO stock (item_name, category, quantity, unit, minimum_quantity, last_updated) VALUES (?, ?, ?, ?, ?, ?)",
                    item
                )
            print("Created default stock items")
        
        # Check if settings table is empty
        cursor.execute("SELECT COUNT(*) FROM settings")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO settings (hospital_name, telegram_bot_token, telegram_chat_id, printer_name, network_printer_ip, network_printer_port, consultation_fee_default) VALUES (?, ?, ?, ?, ?, ?, ?)",
                ('المستشفى العام', '', '', 'XP-80C', '', 9100, 50.0)
            )
            print("Created default settings")
    
    def get_connection(self):
        return sqlite3.connect(self.db_file)
    
    def execute_query(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(query, params)
            result = cursor.fetchall()
            conn.commit()
            return result
        except sqlite3.Error as e:
            print(f"Database error: {e}")
            print(f"Query: {query}")
            print(f"Params: {params}")
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_last_insert_id(self):
        """Get the last inserted row ID"""
        result = self.execute_query("SELECT last_insert_rowid()")
        return result[0][0] if result else None
    
    def reset_database(self):
        """Reset the entire database (use with caution!)"""
        try:
            if os.path.exists(self.db_file):
                os.remove(self.db_file)
                print("Database reset successfully!")
                # Reinitialize
                self.initialize()
                return True
        except Exception as e:
            print(f"Error resetting database: {e}")
            return False

# Test function
def test_database():
    """Test the database functionality"""
    print("Testing Hospital Database...")
    db = Database()
    
    # Test getting data
    data = db.get_data()
    print(f"Users: {len(data['users'])}")
    print(f"Doctors: {len(data['doctors'])}")
    print(f"Patients: {len(data['patients'])}")
    print(f"Stock Items: {len(data['stock'])}")
    print(f"Settings: {data['settings']}")
    
    print("Hospital Database test completed successfully!")

if __name__ == "__main__":
    test_database()