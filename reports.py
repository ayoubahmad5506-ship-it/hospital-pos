# reports.py - Hospital POS Reports (FIXED)
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QDialog, QLineEdit, QComboBox, QDateEdit,
                            QMessageBox, QLabel, QDialogButtonBox, QFormLayout,
                            QGroupBox, QTextEdit, QTabWidget, QCheckBox)
from PyQt6.QtCore import Qt, QDate
import sqlite3

class ReportsManager:
    def __init__(self, db):
        self.db = db
    
    def generate_daily_report(self, date=None):
        """Generate daily report - FIXED"""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        report = {
            'date': date,
            'summary': {},
            'visits': [],
            'doctors': [],
            'financial': {},
            'stock': {}
        }
        
        try:
            # Get daily summary - FIXED QUERY
            summary = self.db.execute_query("""
                SELECT 
                    COUNT(*) as total_visits,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_visits,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_visits,
                    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_visits,
                    COALESCE(SUM(CASE WHEN status = 'completed' THEN total_amount ELSE 0 END), 0) as total_revenue,
                    COALESCE(SUM(CASE WHEN status = 'completed' THEN paid_amount ELSE 0 END), 0) as collected,
                    COALESCE(SUM(CASE WHEN status = 'completed' THEN remaining_amount ELSE 0 END), 0) as pending_amount
                FROM visits 
                WHERE DATE(visit_date) = ?
            """, (date,))
            
            if summary:
                report['summary'] = {
                    'total_visits': summary[0][0] or 0,
                    'completed_visits': summary[0][1] or 0,
                    'pending_visits': summary[0][2] or 0,
                    'cancelled_visits': summary[0][3] or 0,
                    'total_revenue': float(summary[0][4]) if summary[0][4] else 0.0,
                    'collected': float(summary[0][5]) if summary[0][5] else 0.0,
                    'pending_amount': float(summary[0][6]) if summary[0][6] else 0.0
                }
            
            # Get new patients - FIXED
            new_patients = self.db.execute_query("""
                SELECT COUNT(*) FROM patients WHERE DATE(created_date) = ?
            """, (date,))
            report['summary']['new_patients'] = new_patients[0][0] if new_patients and new_patients[0][0] else 0
            
            # Get visits details - FIXED
            visits = self.db.execute_query("""
                SELECT v.id, v.visit_date, p.name as patient_name, d.name as doctor_name,
                       v.case_description, v.total_amount, v.paid_amount, v.status
                FROM visits v
                LEFT JOIN patients p ON v.patient_id = p.id
                LEFT JOIN doctors d ON v.doctor_id = d.id
                WHERE DATE(v.visit_date) = ?
                ORDER BY v.visit_date DESC
            """, (date,))
            
            for visit in visits:
                report['visits'].append({
                    'id': visit[0],
                    'time': visit[1],
                    'patient': visit[2] or 'غير معروف',
                    'doctor': visit[3] or 'غير معروف',
                    'case': visit[4] or '',
                    'total': float(visit[5]) if visit[5] else 0.0,
                    'paid': float(visit[6]) if visit[6] else 0.0,
                    'status': visit[7] or 'غير معروف'
                })
            
            # Get doctors activity - FIXED
            doctors = self.db.execute_query("""
                SELECT d.name, d.specialization,
                       COUNT(v.id) as visit_count,
                       COALESCE(SUM(v.total_amount), 0) as revenue
                FROM doctors d
                LEFT JOIN visits v ON d.id = v.doctor_id AND DATE(v.visit_date) = ? AND v.status = 'completed'
                GROUP BY d.id
                ORDER BY visit_count DESC
            """, (date,))
            
            for doctor in doctors:
                report['doctors'].append({
                    'name': doctor[0] or 'غير معروف',
                    'specialization': doctor[1] or '',
                    'visits': doctor[2] or 0,
                    'revenue': float(doctor[3]) if doctor[3] else 0.0
                })
            
            # Get financial details - FIXED
            expenses = self.db.execute_query("""
                SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE DATE(date) = ?
            """, (date,))
            report['financial']['expenses'] = abs(float(expenses[0][0])) if expenses and expenses[0][0] else 0.0
            
            # Get stock updates
            low_stock = self.db.execute_query("""
                SELECT COUNT(*) FROM stock WHERE quantity <= minimum_quantity
            """)
            report['stock']['low_stock'] = low_stock[0][0] if low_stock and low_stock[0][0] else 0
            
        except Exception as e:
            print(f"Error generating daily report: {e}")
            report['error'] = str(e)
        
        return report
    
    def generate_monthly_report(self, year_month=None):
        """Generate monthly report - FIXED"""
        if year_month is None:
            year_month = datetime.now().strftime("%Y-%m")
        
        report = {
            'month': year_month,
            'summary': {},
            'daily_trends': [],
            'top_doctors': [],
            'top_patients': [],
            'financial': {}
        }
        
        try:
            # Get monthly summary - FIXED
            summary = self.db.execute_query("""
                SELECT 
                    COUNT(*) as total_visits,
                    COALESCE(SUM(total_amount), 0) as total_revenue,
                    COALESCE(SUM(paid_amount), 0) as collected,
                    COALESCE(SUM(remaining_amount), 0) as pending_amount,
                    AVG(total_amount) as avg_visit_amount
                FROM visits 
                WHERE strftime('%Y-%m', visit_date) = ? AND status = 'completed'
            """, (year_month,))
            
            if summary:
                report['summary'] = {
                    'total_visits': summary[0][0] or 0,
                    'total_revenue': float(summary[0][1]) if summary[0][1] else 0.0,
                    'collected': float(summary[0][2]) if summary[0][2] else 0.0,
                    'pending_amount': float(summary[0][3]) if summary[0][3] else 0.0,
                    'avg_visit_amount': float(summary[0][4]) if summary[0][4] else 0.0
                }
            
            # Get new patients - FIXED
            new_patients = self.db.execute_query("""
                SELECT COUNT(*) FROM patients WHERE strftime('%Y-%m', created_date) = ?
            """, (year_month,))
            report['summary']['new_patients'] = new_patients[0][0] if new_patients and new_patients[0][0] else 0
            
            # Get daily trends - FIXED
            daily_trends = self.db.execute_query("""
                SELECT 
                    DATE(visit_date) as day,
                    COUNT(*) as visits,
                    COALESCE(SUM(total_amount), 0) as revenue
                FROM visits 
                WHERE strftime('%Y-%m', visit_date) = ? AND status = 'completed'
                GROUP BY DATE(visit_date)
                ORDER BY day
            """, (year_month,))
            
            for day in daily_trends:
                report['daily_trends'].append({
                    'date': day[0],
                    'visits': day[1] or 0,
                    'revenue': float(day[2]) if day[2] else 0.0
                })
            
            # Get top doctors - FIXED
            top_doctors = self.db.execute_query("""
                SELECT 
                    d.name,
                    d.specialization,
                    COUNT(v.id) as visit_count,
                    COALESCE(SUM(v.total_amount), 0) as revenue
                FROM visits v
                JOIN doctors d ON v.doctor_id = d.id
                WHERE strftime('%Y-%m', v.visit_date) = ? AND v.status = 'completed'
                GROUP BY d.id
                ORDER BY revenue DESC
                LIMIT 10
            """, (year_month,))
            
            for doctor in top_doctors:
                report['top_doctors'].append({
                    'name': doctor[0] or 'غير معروف',
                    'specialization': doctor[1] or '',
                    'visits': doctor[2] or 0,
                    'revenue': float(doctor[3]) if doctor[3] else 0.0
                })
            
            # Get top patients - FIXED
            top_patients = self.db.execute_query("""
                SELECT 
                    p.name,
                    COUNT(v.id) as visit_count,
                    COALESCE(SUM(v.total_amount), 0) as total_spent
                FROM visits v
                JOIN patients p ON v.patient_id = p.id
                WHERE strftime('%Y-%m', v.visit_date) = ? AND v.status = 'completed'
                GROUP BY p.id
                ORDER BY visit_count DESC
                LIMIT 10
            """, (year_month,))
            
            for patient in top_patients:
                report['top_patients'].append({
                    'name': patient[0] or 'غير معروف',
                    'visits': patient[1] or 0,
                    'total_spent': float(patient[2]) if patient[2] else 0.0
                })
            
            # Get financial details - FIXED
            expenses = self.db.execute_query("""
                SELECT 
                    type,
                    COALESCE(SUM(amount), 0) as amount
                FROM expenses 
                WHERE strftime('%Y-%m', date) = ?
                GROUP BY type
            """, (year_month,))
            
            report['financial']['expenses_by_type'] = {}
            for expense in expenses:
                if expense[0]:
                    report['financial']['expenses_by_type'][expense[0]] = abs(float(expense[1])) if expense[1] else 0.0
            
            total_expenses = self.db.execute_query("""
                SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', date) = ?
            """, (year_month,))
            report['financial']['total_expenses'] = abs(float(total_expenses[0][0])) if total_expenses and total_expenses[0][0] else 0.0
            
            # Calculate net income
            if 'summary' in report and 'collected' in report['summary']:
                report['financial']['net_income'] = report['summary']['collected'] - report['financial']['total_expenses']
        
        except Exception as e:
            print(f"Error generating monthly report: {e}")
            report['error'] = str(e)
        
        return report
    
    def generate_patient_report(self, patient_id):
        """Generate detailed patient report - FIXED"""
        try:
            # Get patient info
            patient = self.db.execute_query("SELECT * FROM patients WHERE id = ?", (patient_id,))
            if not patient:
                return None
            
            patient = patient[0]
            
            report = {
                'patient_info': {
                    'id': patient[0],
                    'name': patient[1] or '',
                    'phone': patient[2] or '',
                    'age': patient[3],
                    'gender': patient[4] or '',
                    'address': patient[5] or '',
                    'created_date': patient[6] or '',
                    'notes': patient[7] or ''
                },
                'visits': [],
                'statistics': {}
            }
            
            # Get all visits - FIXED
            visits = self.db.execute_query("""
                SELECT 
                    v.id,
                    v.visit_date,
                    d.name as doctor_name,
                    v.case_description,
                    v.total_amount,
                    v.paid_amount,
                    v.remaining_amount,
                    v.status,
                    v.payment_method
                FROM visits v
                LEFT JOIN doctors d ON v.doctor_id = d.id
                WHERE v.patient_id = ?
                ORDER BY v.visit_date DESC
            """, (patient_id,))
            
            total_visits = 0
            total_amount = 0.0
            total_paid = 0.0
            visit_types = {}
            
            for visit in visits:
                total_visits += 1
                total_amount += float(visit[4]) if visit[4] else 0.0
                total_paid += float(visit[5]) if visit[5] else 0.0
                
                report['visits'].append({
                    'id': visit[0],
                    'date': visit[1] or '',
                    'doctor': visit[2] or 'غير معروف',
                    'case': visit[3] or '',
                    'total': float(visit[4]) if visit[4] else 0.0,
                    'paid': float(visit[5]) if visit[5] else 0.0,
                    'remaining': float(visit[6]) if visit[6] else 0.0,
                    'status': visit[7] or 'غير معروف',
                    'payment_method': visit[8] or ''
                })
                
                # Count by status
                status = visit[7] or 'unknown'
                visit_types[status] = visit_types.get(status, 0) + 1
            
            report['statistics'] = {
                'total_visits': total_visits,
                'total_amount': total_amount,
                'total_paid': total_paid,
                'total_remaining': total_amount - total_paid,
                'avg_visit_amount': total_amount / total_visits if total_visits > 0 else 0.0,
                'visit_types': visit_types,
                'first_visit': report['visits'][-1]['date'] if report['visits'] else None,
                'last_visit': report['visits'][0]['date'] if report['visits'] else None
            }
            
        except Exception as e:
            print(f"Error generating patient report: {e}")
            report = {
                'error': str(e),
                'patient_info': {'id': patient_id},
                'visits': [],
                'statistics': {}
            }
        
        return report
    
    def generate_doctor_report(self, doctor_id, start_date=None, end_date=None):
        """Generate doctor performance report - FIXED"""
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        
        report = {
            'doctor_info': {},
            'period': {
                'start': start_date,
                'end': end_date
            },
            'statistics': {},
            'daily_performance': [],
            'patient_types': {}
        }
        
        try:
            # Get doctor info
            doctor = self.db.execute_query("SELECT * FROM doctors WHERE id = ?", (doctor_id,))
            if not doctor:
                return None
            
            doctor = doctor[0]
            
            report['doctor_info'] = {
                'id': doctor[0],
                'name': doctor[1] or '',
                'specialization': doctor[2] or '',
                'phone': doctor[3] or '',
                'consultation_fee': float(doctor[4]) if doctor[4] else 0.0,
                'current_cases': doctor[5] or 0,
                'total_cases_today': doctor[6] or 0
            }
            
            # Get statistics for period - FIXED
            stats = self.db.execute_query("""
                SELECT 
                    COUNT(*) as total_visits,
                    COALESCE(SUM(total_amount), 0) as total_revenue,
                    COALESCE(SUM(paid_amount), 0) as collected,
                    AVG(total_amount) as avg_revenue_per_visit,
                    COUNT(DISTINCT patient_id) as unique_patients
                FROM visits 
                WHERE doctor_id = ? 
                    AND visit_date BETWEEN ? AND ?
                    AND status = 'completed'
            """, (doctor_id, f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            if stats:
                report['statistics'] = {
                    'total_visits': stats[0][0] or 0,
                    'total_revenue': float(stats[0][1]) if stats[0][1] else 0.0,
                    'collected': float(stats[0][2]) if stats[0][2] else 0.0,
                    'avg_revenue_per_visit': float(stats[0][3]) if stats[0][3] else 0.0,
                    'unique_patients': stats[0][4] or 0
                }
            
            # Get daily performance - FIXED
            daily = self.db.execute_query("""
                SELECT 
                    DATE(visit_date) as day,
                    COUNT(*) as visits,
                    COALESCE(SUM(total_amount), 0) as revenue
                FROM visits 
                WHERE doctor_id = ? 
                    AND visit_date BETWEEN ? AND ?
                    AND status = 'completed'
                GROUP BY DATE(visit_date)
                ORDER BY day
            """, (doctor_id, f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            for day in daily:
                report['daily_performance'].append({
                    'date': day[0],
                    'visits': day[1] or 0,
                    'revenue': float(day[2]) if day[2] else 0.0
                })
        
        except Exception as e:
            print(f"Error generating doctor report: {e}")
            report['error'] = str(e)
        
        return report
    
    def generate_stock_report(self):
        """Generate comprehensive stock report - FIXED"""
        report = {
            'summary': {},
            'items': [],
            'low_stock': [],
            'transactions': [],
            'categories': {}
        }
        
        try:
            # Get all stock items - FIXED
            items = self.db.execute_query("""
                SELECT * FROM stock ORDER BY category, item_name
            """)
            
            total_items = 0
            total_value = 0.0
            category_counts = {}
            
            for item in items:
                total_items += 1
                # Estimate value
                estimated_value = (item[3] or 0) * 10  # Assuming average cost of $10 per item
                
                report['items'].append({
                    'id': item[0],
                    'name': item[1] or '',
                    'category': item[2] or 'غير مصنف',
                    'quantity': item[3] or 0,
                    'unit': item[4] or '',
                    'minimum': item[5] or 0,
                    'last_updated': item[6] or '',
                    'status': 'low' if (item[3] or 0) <= (item[5] or 0) else 'ok',
                    'estimated_value': estimated_value
                })
                
                total_value += estimated_value
                
                # Count by category
                category = item[2] or 'غير مصنف'
                category_counts[category] = category_counts.get(category, 0) + 1
                
                # Add to low stock if applicable
                if (item[3] or 0) <= (item[5] or 0):
                    report['low_stock'].append({
                        'name': item[1] or '',
                        'quantity': item[3] or 0,
                        'minimum': item[5] or 0,
                        'unit': item[4] or '',
                        'category': item[2] or 'غير مصنف'
                    })
            
            report['summary'] = {
                'total_items': total_items,
                'total_value': total_value,
                'low_stock_count': len(report['low_stock']),
                'categories': category_counts
            }
            
            # Get recent transactions - FIXED
            transactions = self.db.execute_query("""
                SELECT st.*, s.item_name 
                FROM stock_transactions st
                JOIN stock s ON st.stock_item_id = s.id
                ORDER BY st.transaction_date DESC
                LIMIT 50
            """)
            
            for trans in transactions:
                report['transactions'].append({
                    'id': trans[0],
                    'item_id': trans[1],
                    'item_name': trans[6] or '',
                    'quantity_change': trans[2] or 0,
                    'reason': trans[3] or '',
                    'date': trans[4] or '',
                    'type': 'addition' if (trans[2] or 0) > 0 else 'consumption'
                })
            
            # Get category statistics - FIXED
            categories = self.db.execute_query("""
                SELECT 
                    COALESCE(category, 'غير مصنف') as category,
                    COUNT(*) as item_count,
                    SUM(quantity) as total_quantity,
                    SUM(CASE WHEN quantity <= minimum_quantity THEN 1 ELSE 0 END) as low_stock_count
                FROM stock 
                GROUP BY COALESCE(category, 'غير مصنف')
                ORDER BY category
            """)
            
            for cat in categories:
                report['categories'][cat[0]] = {
                    'item_count': cat[1] or 0,
                    'total_quantity': cat[2] or 0,
                    'low_stock_count': cat[3] or 0
                }
        
        except Exception as e:
            print(f"Error generating stock report: {e}")
            report['error'] = str(e)
        
        return report
    
    def generate_financial_report(self, start_date, end_date):
        """Generate financial report for a period - FIXED"""
        report = {
            'period': {
                'start': start_date,
                'end': end_date
            },
            'revenue': {'by_payment_method': {}, 'by_doctor': []},
            'expenses': {'by_type': {}},
            'summary': {},
            'trends': []
        }
        
        try:
            # Get revenue breakdown - FIXED
            revenue = self.db.execute_query("""
                SELECT 
                    COALESCE(payment_method, 'غير محدد') as payment_method,
                    COUNT(*) as transaction_count,
                    COALESCE(SUM(total_amount), 0) as total_amount,
                    COALESCE(SUM(paid_amount), 0) as paid_amount,
                    COALESCE(SUM(remaining_amount), 0) as pending_amount
                FROM visits 
                WHERE visit_date BETWEEN ? AND ? AND status = 'completed'
                GROUP BY COALESCE(payment_method, 'غير محدد')
            """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            total_revenue = 0.0
            total_collected = 0.0
            total_pending = 0.0
            
            for rev in revenue:
                report['revenue']['by_payment_method'][rev[0]] = {
                    'transactions': rev[1] or 0,
                    'total': float(rev[2]) if rev[2] else 0.0,
                    'collected': float(rev[3]) if rev[3] else 0.0,
                    'pending': float(rev[4]) if rev[4] else 0.0
                }
                total_revenue += float(rev[2]) if rev[2] else 0.0
                total_collected += float(rev[3]) if rev[3] else 0.0
                total_pending += float(rev[4]) if rev[4] else 0.0
            
            # Get revenue by doctor - FIXED
            revenue_by_doctor = self.db.execute_query("""
                SELECT 
                    d.name,
                    d.specialization,
                    COUNT(v.id) as visit_count,
                    COALESCE(SUM(v.total_amount), 0) as total_revenue
                FROM visits v
                JOIN doctors d ON v.doctor_id = d.id
                WHERE v.visit_date BETWEEN ? AND ? AND v.status = 'completed'
                GROUP BY d.id
                ORDER BY total_revenue DESC
            """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            for doc in revenue_by_doctor:
                report['revenue']['by_doctor'].append({
                    'name': doc[0] or 'غير معروف',
                    'specialization': doc[1] or '',
                    'visits': doc[2] or 0,
                    'revenue': float(doc[3]) if doc[3] else 0.0
                })
            
            # Get expenses - FIXED
            expenses = self.db.execute_query("""
                SELECT 
                    COALESCE(type, 'غير محدد') as type,
                    COUNT(*) as transaction_count,
                    COALESCE(SUM(amount), 0) as total_amount
                FROM expenses 
                WHERE date BETWEEN ? AND ?
                GROUP BY COALESCE(type, 'غير محدد')
                ORDER BY total_amount
            """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            total_expenses = 0.0
            
            for exp in expenses:
                report['expenses']['by_type'][exp[0]] = {
                    'transactions': exp[1] or 0,
                    'total': abs(float(exp[2])) if exp[2] else 0.0
                }
                total_expenses += abs(float(exp[2])) if exp[2] else 0.0
            
            # Get daily trends - FIXED
            daily_trends = self.db.execute_query("""
                SELECT 
                    DATE(visit_date) as day,
                    COUNT(*) as visits,
                    COALESCE(SUM(total_amount), 0) as revenue,
                    COALESCE(SUM(paid_amount), 0) as collected
                FROM visits 
                WHERE visit_date BETWEEN ? AND ? AND status = 'completed'
                GROUP BY DATE(visit_date)
                ORDER BY day
            """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
            
            total_visits_trend = 0
            for day in daily_trends:
                report['trends'].append({
                    'date': day[0],
                    'visits': day[1] or 0,
                    'revenue': float(day[2]) if day[2] else 0.0,
                    'collected': float(day[3]) if day[3] else 0.0
                })
                total_visits_trend += day[1] or 0
            
            # Calculate summary
            net_income = total_collected - total_expenses
            profit_margin = (net_income / total_collected * 100) if total_collected > 0 else 0.0
            
            report['summary'] = {
                'total_revenue': total_revenue,
                'total_collected': total_collected,
                'total_pending': total_pending,
                'total_expenses': total_expenses,
                'net_income': net_income,
                'profit_margin': profit_margin,
                'avg_daily_revenue': total_collected / max(len(report['trends']), 1),
                'avg_visit_value': total_revenue / total_visits_trend if total_visits_trend > 0 else 0.0
            }
        
        except Exception as e:
            print(f"Error generating financial report: {e}")
            report['error'] = str(e)
        
        return report
    
    def generate_comprehensive_report(self):
        """Generate comprehensive system report - FIXED"""
        report = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'system_summary': {},
            'patients': {'by_gender': {}, 'by_age': {}},
            'doctors': {'by_specialization': {}},
            'stock': {},
            'financial': {},
            'alerts': []
        }
        
        try:
            # System summary - FIXED
            total_patients = self.db.execute_query("SELECT COUNT(*) FROM patients")
            report['system_summary']['total_patients'] = total_patients[0][0] if total_patients and total_patients[0][0] else 0
            
            total_doctors = self.db.execute_query("SELECT COUNT(*) FROM doctors")
            report['system_summary']['total_doctors'] = total_doctors[0][0] if total_doctors and total_doctors[0][0] else 0
            
            total_visits = self.db.execute_query("SELECT COUNT(*) FROM visits")
            report['system_summary']['total_visits'] = total_visits[0][0] if total_visits and total_visits[0][0] else 0
            
            active_visits = self.db.execute_query("SELECT COUNT(*) FROM visits WHERE status = 'pending'")
            report['system_summary']['active_visits'] = active_visits[0][0] if active_visits and active_visits[0][0] else 0
            
            # Patient statistics - FIXED
            patients_by_gender = self.db.execute_query("""
                SELECT COALESCE(gender, 'غير محدد'), COUNT(*) FROM patients GROUP BY COALESCE(gender, 'غير محدد')
            """)
            for row in patients_by_gender:
                report['patients']['by_gender'][row[0]] = row[1]
            
            patients_by_age = self.db.execute_query("""
                SELECT 
                    CASE 
                        WHEN age < 18 THEN 'أطفال'
                        WHEN age BETWEEN 18 AND 40 THEN 'شباب'
                        WHEN age BETWEEN 41 AND 60 THEN 'وسط'
                        ELSE 'كبار'
                    END as age_group,
                    COUNT(*)
                FROM patients 
                WHERE age IS NOT NULL
                GROUP BY age_group
            """)
            for row in patients_by_age:
                report['patients']['by_age'][row[0]] = row[1]
            
            # Doctor statistics - FIXED
            doctors_by_specialization = self.db.execute_query("""
                SELECT COALESCE(specialization, 'عام'), COUNT(*) FROM doctors GROUP BY COALESCE(specialization, 'عام')
            """)
            for row in doctors_by_specialization:
                report['doctors']['by_specialization'][row[0]] = row[1]
            
            # Stock alerts - FIXED
            low_stock = self.db.execute_query("""
                SELECT item_name, quantity, minimum_quantity, unit 
                FROM stock 
                WHERE quantity <= minimum_quantity
            """)
            
            for item in low_stock:
                report['alerts'].append({
                    'type': 'low_stock',
                    'item': item[0] or '',
                    'current': item[1] or 0,
                    'minimum': item[2] or 0,
                    'unit': item[3] or '',
                    'severity': 'high' if (item[1] or 0) == 0 else 'medium'
                })
            
            # Pending payments - FIXED
            pending_payments = self.db.execute_query("""
                SELECT COUNT(*), COALESCE(SUM(remaining_amount), 0)
                FROM visits 
                WHERE remaining_amount > 0 AND status = 'completed'
            """)
            
            if pending_payments and pending_payments[0][1] and float(pending_payments[0][1]) > 0:
                report['alerts'].append({
                    'type': 'pending_payments',
                    'count': pending_payments[0][0] or 0,
                    'amount': float(pending_payments[0][1]) if pending_payments[0][1] else 0.0,
                    'severity': 'medium'
                })
        
        except Exception as e:
            print(f"Error generating comprehensive report: {e}")
            report['error'] = str(e)
        
        return report