# telegram_hospital.py - Hospital POS Telegram Integration
import requests
from datetime import datetime
import json

class TelegramExporter:
    def __init__(self, db):
        self.db = db
    
    def send_message(self, message):
        """Send a message to Telegram"""
        # Get settings from database
        settings_result = self.db.execute_query("SELECT * FROM settings WHERE id = 1")
        if not settings_result:
            return False, "إعدادات النظام غير موجودة"
        
        settings = settings_result[0]
        bot_token = settings[2] or ''  # telegram_bot_token at index 2
        chat_id = settings[3] or ''     # telegram_chat_id at index 3
        
        if not bot_token or not chat_id:
            return False, "يرجى تعيين رمز البوت ومعرف الدردشة في الإعدادات"
        
        try:
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, data=payload, timeout=10)
            
            # Check if the response is successful
            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    return True, "تم الإرسال بنجاح"
                else:
                    error_description = result.get('description', 'Unknown error')
                    return False, f"خطأ من Telegram: {error_description}"
            else:
                return False, f"خطأ في الاتصال: {response.status_code} - {response.text}"
                
        except requests.exceptions.RequestException as e:
            return False, f"خطأ في الاتصال: {str(e)}"
        except Exception as e:
            return False, f"خطأ غير متوقع: {str(e)}"
    
    def export_daily_report(self):
        """Export daily hospital report"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Get today's visits
        visits = self.db.execute_query("""
            SELECT COUNT(*), COALESCE(SUM(total_amount), 0), COALESCE(SUM(paid_amount), 0)
            FROM visits 
            WHERE DATE(visit_date) = ? AND status = 'completed'
        """, (today,))
        
        visits_count, total_amount, paid_amount = visits[0] if visits else (0, 0, 0)
        
        # Get new patients today
        new_patients = self.db.execute_query("""
            SELECT COUNT(*) FROM patients WHERE DATE(created_date) = ?
        """, (today,))
        new_patients_count = new_patients[0][0] if new_patients else 0
        
        # Get doctors activity
        active_doctors = self.db.execute_query("""
            SELECT d.name, COUNT(v.id) as visit_count
            FROM doctors d
            LEFT JOIN visits v ON d.id = v.doctor_id AND DATE(v.visit_date) = ?
            GROUP BY d.id
            ORDER BY visit_count DESC
        """, (today,))
        
        # Get low stock items
        low_stock = self.db.execute_query("""
            SELECT item_name, quantity, minimum_quantity, unit
            FROM stock 
            WHERE quantity <= minimum_quantity
            ORDER BY quantity ASC
            LIMIT 10
        """)
        
        # Build report
        report = f"🏥 تقرير يومي - {today}\n\n"
        report += f"📊 إحصائيات اليوم:\n"
        report += f"   • عدد الزيارات: {visits_count}\n"
        report += f"   • إجمالي الفواتير: ${total_amount:.2f}\n"
        report += f"   • المبلغ المحصل: ${paid_amount:.2f}\n"
        report += f"   • المبلغ المتبقي: ${total_amount - paid_amount:.2f}\n"
        report += f"   • مرضى جدد: {new_patients_count}\n\n"
        
        report += "👨‍⚕️ نشاط الأطباء:\n"
        for doctor in active_doctors:
            report += f"   • {doctor[0]}: {doctor[1]} زيارة\n"
        
        if low_stock:
            report += "\n⚠️ تحذيرات المخزون:\n"
            for item in low_stock:
                report += f"   • {item[0]}: {item[1]} {item[3]} (الحد الأدنى: {item[2]})\n"
        
        return self.send_message(report)
    
    def export_patient_report(self, patient_id):
        """Export patient report with visit history"""
        # Get patient info
        patient = self.db.execute_query("SELECT * FROM patients WHERE id = ?", (patient_id,))
        if not patient:
            return False, "المريض غير موجود"
        
        patient = patient[0]
        
        # Get patient visits
        visits = self.db.execute_query("""
            SELECT v.visit_date, v.case_description, v.total_amount, v.paid_amount, 
                   v.status, d.name as doctor_name
            FROM visits v
            LEFT JOIN doctors d ON v.doctor_id = d.id
            WHERE v.patient_id = ?
            ORDER BY v.visit_date DESC
        """, (patient_id,))
        
        report = f"📋 تقرير المريض\n\n"
        report += f"👤 معلومات المريض:\n"
        report += f"   الاسم: {patient[1]}\n"
        report += f"   الهاتف: {patient[2] or 'غير محدد'}\n"
        report += f"   العمر: {patient[3] or 'غير محدد'}\n"
        report += f"   الجنس: {patient[4] or 'غير محدد'}\n"
        report += f"   تاريخ التسجيل: {patient[6]}\n\n"
        
        report += f"🏥 سجل الزيارات:\n"
        total_visits = 0
        total_amount = 0
        total_paid = 0
        
        for visit in visits:
            total_visits += 1
            total_amount += visit[2] or 0
            total_paid += visit[3] or 0
            
            report += f"\n   📅 {visit[0]}\n"
            report += f"   الطبيب: {visit[5]}\n"
            report += f"   الحالة: {visit[4]}\n"
            if visit[1]:
                report += f"   التشخيص: {visit[1][:100]}...\n"
            report += f"   المبلغ: ${visit[2]:.2f} (مدفوع: ${visit[3]:.2f})\n"
        
        report += f"\n📊 الإجماليات:\n"
        report += f"   عدد الزيارات: {total_visits}\n"
        report += f"   إجمالي الفواتير: ${total_amount:.2f}\n"
        report += f"   إجمالي المدفوع: ${total_paid:.2f}\n"
        report += f"   المتبقي: ${total_amount - total_paid:.2f}\n"
        
        return self.send_message(report)
    
    def export_doctor_report(self, doctor_id):
        """Export doctor performance report"""
        # Get doctor info
        doctor = self.db.execute_query("SELECT * FROM doctors WHERE id = ?", (doctor_id,))
        if not doctor:
            return False, "الطبيب غير موجود"
        
        doctor = doctor[0]
        
        # Get doctor visits for current month
        current_month = datetime.now().strftime("%Y-%m")
        monthly_visits = self.db.execute_query("""
            SELECT COUNT(*), COALESCE(SUM(total_amount), 0), COALESCE(SUM(paid_amount), 0)
            FROM visits 
            WHERE doctor_id = ? AND strftime('%Y-%m', visit_date) = ? AND status = 'completed'
        """, (doctor_id, current_month))
        
        # Get today's visits
        today = datetime.now().strftime("%Y-%m-%d")
        today_visits = self.db.execute_query("""
            SELECT COUNT(*) FROM visits 
            WHERE doctor_id = ? AND DATE(visit_date) = ? AND status = 'completed'
        """, (doctor_id, today))
        
        # Get pending visits
        pending_visits = self.db.execute_query("""
            SELECT COUNT(*) FROM visits 
            WHERE doctor_id = ? AND status = 'pending'
        """, (doctor_id,))
        
        report = f"👨‍⚕️ تقرير أداء الطبيب\n\n"
        report += f"الطبيب: {doctor[1]}\n"
        report += f"التخصص: {doctor[2] or 'غير محدد'}\n"
        report += f"رسوم الكشف: ${doctor[4]:.2f}\n\n"
        
        report += f"📊 الإحصائيات:\n"
        report += f"   • الحالات اليوم: {today_visits[0][0] if today_visits else 0}\n"
        report += f"   • الحالات الشهرية: {monthly_visits[0][0] if monthly_visits else 0}\n"
        report += f"   • الإيرادات الشهرية: ${monthly_visits[0][1] if monthly_visits else 0:.2f}\n"
        report += f"   • الحالات في الانتظار: {pending_visits[0][0] if pending_visits else 0}\n"
        report += f"   • الحالات الحالية: {doctor[5]}\n"
        report += f"   • إجمالي الحالات اليوم: {doctor[6]}\n"
        
        return self.send_message(report)
    
    def export_stock_report(self):
        """Export stock status report"""
        # Get all stock items
        stock = self.db.execute_query("""
            SELECT item_name, category, quantity, unit, minimum_quantity
            FROM stock 
            ORDER BY category, item_name
        """)
        
        # Get low stock items
        low_stock = self.db.execute_query("""
            SELECT item_name, quantity, minimum_quantity, unit
            FROM stock 
            WHERE quantity <= minimum_quantity
            ORDER BY quantity ASC
        """)
        
        # Get out of stock items
        out_of_stock = self.db.execute_query("""
            SELECT item_name, category, unit
            FROM stock 
            WHERE quantity = 0
            ORDER BY category, item_name
        """)
        
        report = f"📦 تقرير المخزون\n\n"
        
        report += f"📊 ملخص المخزون:\n"
        report += f"   • إجمالي المواد: {len(stock)}\n"
        report += f"   • مواد منخفضة: {len(low_stock)}\n"
        report += f"   • مواد ناقصة: {len(out_of_stock)}\n\n"
        
        if low_stock:
            report += f"⚠️ مواد تحت الحد الأدنى:\n"
            for item in low_stock:
                report += f"   • {item[0]}: {item[1]} {item[3]} (الحد: {item[2]})\n"
            report += "\n"
        
        if out_of_stock:
            report += f"❌ مواد ناقصة:\n"
            for item in out_of_stock:
                report += f"   • {item[0]} ({item[1]}) - {item[2]}\n"
        
        return self.send_message(report)
    
    def export_financial_report(self, start_date, end_date):
        """Export financial report for a period"""
        # Get visits revenue
        revenue = self.db.execute_query("""
            SELECT 
                COUNT(*) as visit_count,
                COALESCE(SUM(total_amount), 0) as total_revenue,
                COALESCE(SUM(paid_amount), 0) as collected,
                COALESCE(SUM(remaining_amount), 0) as pending
            FROM visits 
            WHERE visit_date BETWEEN ? AND ? AND status = 'completed'
        """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
        
        # Get expenses
        expenses = self.db.execute_query("""
            SELECT 
                COALESCE(SUM(amount), 0) as total_expenses
            FROM expenses 
            WHERE date BETWEEN ? AND ?
        """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
        
        # Get top doctors by revenue
        top_doctors = self.db.execute_query("""
            SELECT d.name, COUNT(v.id) as visits, COALESCE(SUM(v.total_amount), 0) as revenue
            FROM visits v
            JOIN doctors d ON v.doctor_id = d.id
            WHERE v.visit_date BETWEEN ? AND ? AND v.status = 'completed'
            GROUP BY d.id
            ORDER BY revenue DESC
            LIMIT 5
        """, (f"{start_date} 00:00:00", f"{end_date} 23:59:59"))
        
        visit_count, total_revenue, collected, pending = revenue[0] if revenue else (0, 0, 0, 0)
        total_expenses = expenses[0][0] if expenses else 0
        net_income = collected + total_expenses  # expenses are negative
        
        report = f"💰 التقرير المالي\n"
        report += f"الفترة: من {start_date} إلى {end_date}\n\n"
        
        report += f"📊 الإيرادات:\n"
        report += f"   • عدد الزيارات: {visit_count}\n"
        report += f"   • إجمالي الفواتير: ${total_revenue:.2f}\n"
        report += f"   • المبلغ المحصل: ${collected:.2f}\n"
        report += f"   • المبلغ المتبقي: ${pending:.2f}\n"
        report += f"   • المصروفات: ${abs(total_expenses):.2f}\n"
        report += f"   • صافي الدخل: ${net_income:.2f}\n\n"
        
        report += f"🏆 أفضل الأطباء:\n"
        for doctor in top_doctors:
            report += f"   • {doctor[0]}: {doctor[1]} زيارة، ${doctor[2]:.2f}\n"
        
        return self.send_message(report)
    
    def test_connection(self):
        """Test Telegram connection"""
        test_message = "🔧 اختبار اتصال Telegram - نظام المستشفى\n\nتم إعداد البوت بنجاح! ✅\nالوقت: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.send_message(test_message)