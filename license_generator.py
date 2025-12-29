# license_generator.py - Hospital POS License Generator
import os
import json
import sys
import hashlib
from datetime import datetime, timedelta
from cryptography.fernet import Fernet # type: ignore
import base64

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class LicenseGenerator:
    def __init__(self):
        self.license_file = "hospital_pos_license.key"
        self.license_path = self.get_license_path()
        self.encryption_key = self.generate_encryption_key()
        
    def get_license_path(self):
        """Get license path in ProgramData - WORKS ON ALL WINDOWS"""
        try:
            # Get ProgramData path
            program_data = os.environ.get('PROGRAMDATA')
            if not program_data:
                program_data = "C:\\ProgramData"
            
            # Create our application folder in ProgramData
            app_folder = os.path.join(program_data, "HospitalPOS")
            os.makedirs(app_folder, exist_ok=True)
            
            # Full path to license file
            license_path = os.path.join(app_folder, self.license_file)
            return license_path
            
        except Exception as e:
            # Emergency fallback - current directory
            return self.license_file
    
    def generate_encryption_key(self):
        """Generate a consistent encryption key based on system info"""
        # Use a combination of system information to generate key
        import platform
        import uuid
        
        # Get system information
        system_info = f"{platform.node()}{platform.system()}{platform.release()}"
        
        # Generate a hash from system info
        hash_obj = hashlib.sha256(system_info.encode())
        
        # Use first 32 bytes for Fernet key (Fernet requires 32 bytes)
        key = base64.urlsafe_b64encode(hash_obj.digest()[:32])
        return key
    
    def create_license(self, hospital_name, license_type="PREMIUM", 
                      duration_days=365, max_users=7, max_admins=2):
        """Create a new license file"""
        
        # Generate unique license ID
        license_id = hashlib.sha256(f"{hospital_name}{datetime.now()}".encode()).hexdigest()[:16]
        
        # Create license data
        license_data = {
            "license_id": license_id,
            "license_type": license_type,
            "hospital_name": hospital_name,
            "max_users": max_users,
            "max_admins": max_admins,
            "activation_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "expiration_date": (datetime.now() + timedelta(days=duration_days)).strftime("%Y-%m-%d %H:%M:%S"),
            "duration_days": duration_days,
            "signature": "HOSPITAL_POS_SYSTEM",
            "version": "1.0.0",
            "features": [
                "patient_management",
                "doctor_management", 
                "visit_tracking",
                "stock_management",
                "financial_reports",
                "telegram_integration",
                "multi_user_support"
            ],
            "hardware_id": self.get_hardware_id(),
            "checksum": ""
        }
        
        # Generate checksum
        license_data["checksum"] = self.generate_checksum(license_data)
        
        # Encrypt the license data
        encrypted_license = self.encrypt_license(license_data)
        
        # Save to file
        with open(self.license_path, 'w', encoding='utf-8') as f:
            f.write(encrypted_license)
        
        print(f"✅ License created successfully!")
        print(f"📁 License saved to: {self.license_path}")
        print(f"🏥 Hospital: {hospital_name}")
        print(f"📅 Valid until: {license_data['expiration_date']}")
        print(f"👥 Max Users: {max_users} (including {max_admins} admins)")
        print(f"🔑 License ID: {license_id}")
        
        return license_data
    
    def encrypt_license(self, license_data):
        """Encrypt license data"""
        try:
            cipher = Fernet(self.encryption_key)
            license_json = json.dumps(license_data, ensure_ascii=False, indent=2)
            encrypted_data = cipher.encrypt(license_json.encode())
            
            # Add header and footer for easy identification
            encrypted_license = f"""-----BEGIN HOSPITAL POS LICENSE-----
{encrypted_data.decode()}
-----END HOSPITAL POS LICENSE-----"""
            
            return encrypted_license
            
        except Exception as e:
            print(f"❌ Encryption failed: {e}")
            # Fallback to unencrypted (for debugging)
            return json.dumps(license_data, ensure_ascii=False, indent=2)
    
    def decrypt_license(self, encrypted_license):
        """Decrypt license data"""
        try:
            # Extract the encrypted part
            lines = encrypted_license.strip().split('\n')
            encrypted_data = '\n'.join(lines[1:-1])  # Skip header and footer
            
            cipher = Fernet(self.encryption_key)
            decrypted_data = cipher.decrypt(encrypted_data.encode())
            return json.loads(decrypted_data.decode())
            
        except Exception as e:
            print(f"❌ Decryption failed, trying plain JSON...")
            # Try to parse as plain JSON
            try:
                return json.loads(encrypted_license)
            except:
                raise ValueError("Invalid license format")
    
    def get_hardware_id(self):
        """Generate hardware ID for the system"""
        import platform
        import uuid
        import hashlib
        
        try:
            # Get system information
            system_info = ""
            
            # Get MAC address
            mac = ':'.join(['{:02x}'.format((uuid.getnode() >> elements) & 0xff) 
                           for elements in range(0, 8*6, 8)][::-1])
            system_info += mac
            
            # Get processor info
            system_info += platform.processor()
            
            # Get machine architecture
            system_info += platform.machine()
            
            # Generate hash
            hardware_id = hashlib.sha256(system_info.encode()).hexdigest()[:32]
            return hardware_id
            
        except:
            # Fallback to random ID
            return hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()[:32]
    
    def generate_checksum(self, license_data):
        """Generate checksum for license validation"""
        # Create a string from important license data
        check_string = f"{license_data['license_id']}" \
                      f"{license_data['hospital_name']}" \
                      f"{license_data['activation_date']}" \
                      f"{license_data['signature']}"
        
        # Generate checksum
        checksum = hashlib.sha256(check_string.encode()).hexdigest()[:16]
        return checksum
    
    def validate_checksum(self, license_data):
        """Validate license checksum"""
        if 'checksum' not in license_data:
            return False
        
        stored_checksum = license_data['checksum']
        calculated_checksum = self.generate_checksum(license_data)
        
        return stored_checksum == calculated_checksum
    
    def check_license(self):
        """Check if license is valid"""
        print(f"🔍 Checking license at: {self.license_path}")
        
        if not os.path.exists(self.license_path):
            return False, "🚫 License file not found."
        
        try:
            with open(self.license_path, 'r', encoding='utf-8') as f:
                encrypted_content = f.read()
            
            # Decrypt license
            license_data = self.decrypt_license(encrypted_content)
            
            # Validate checksum
            if not self.validate_checksum(license_data):
                return False, "🚫 License checksum validation failed!"
            
            # Check signature
            if license_data.get('signature') != 'HOSPITAL_POS_SYSTEM':
                return False, "🚫 Invalid license signature!"
            
            # Check expiration
            expiration_date_str = license_data.get('expiration_date')
            if expiration_date_str:
                expiration_date = datetime.strptime(expiration_date_str, "%Y-%m-%d %H:%M:%S")
                if datetime.now() > expiration_date:
                    return False, f"🚫 License expired on {expiration_date_str}"
            
            # Check hardware ID (optional - can be disabled for testing)
            if self.validate_hardware_id(license_data):
                print("✅ Hardware ID validation successful")
            
            print("✅ License validation successful!")
            return True, "✅ License validated successfully!"
            
        except Exception as e:
            return False, f"🚫 License verification failed: {str(e)}"
    
    def validate_hardware_id(self, license_data):
        """Validate hardware ID (optional feature)"""
        # You can enable/disable this feature based on your needs
        try:
            current_hardware_id = self.get_hardware_id()
            license_hardware_id = license_data.get('hardware_id')
            
            if not license_hardware_id:
                return True  # No hardware ID in license, skip validation
            
            return current_hardware_id == license_hardware_id
            
        except:
            return True  # Skip validation if there's an error
    
    def get_license_info(self):
        """Get license information"""
        if not os.path.exists(self.license_path):
            return None
        
        try:
            with open(self.license_path, 'r', encoding='utf-8') as f:
                encrypted_content = f.read()
            
            license_data = self.decrypt_license(encrypted_content)
            return license_data
            
        except Exception as e:
            print(f"❌ Failed to read license: {e}")
            return None
    
    def update_license(self, new_duration_days=None, new_max_users=None):
        """Update existing license (extend duration, add users, etc.)"""
        license_data = self.get_license_info()
        if not license_data:
            print("❌ No existing license found")
            return False
        
        print(f"📋 Current License Info:")
        print(f"   Hospital: {license_data.get('hospital_name')}")
        print(f"   Expires: {license_data.get('expiration_date')}")
        print(f"   Max Users: {license_data.get('max_users')}")
        
        # Update duration if provided
        if new_duration_days:
            current_expiration = datetime.strptime(license_data['expiration_date'], "%Y-%m-%d %H:%M:%S")
            new_expiration = current_expiration + timedelta(days=new_duration_days)
            license_data['expiration_date'] = new_expiration.strftime("%Y-%m-%d %H:%M:%S")
            license_data['duration_days'] = license_data.get('duration_days', 0) + new_duration_days
            print(f"   Extended by {new_duration_days} days")
        
        # Update max users if provided
        if new_max_users:
            license_data['max_users'] = new_max_users
            print(f"   Max users updated to {new_max_users}")
        
        # Update checksum
        license_data['checksum'] = self.generate_checksum(license_data)
        
        # Re-encrypt and save
        encrypted_license = self.encrypt_license(license_data)
        
        with open(self.license_path, 'w', encoding='utf-8') as f:
            f.write(encrypted_license)
        
        print(f"✅ License updated successfully!")
        return True
    
    def create_trial_license(self, hospital_name, trial_days=30):
        """Create a trial license"""
        return self.create_license(
            hospital_name=hospital_name,
            license_type="TRIAL",
            duration_days=trial_days,
            max_users=3,
            max_admins=1
        )
    
    def create_permanent_license(self, hospital_name):
        """Create a permanent license (never expires)"""
        license_data = self.create_license(
            hospital_name=hospital_name,
            license_type="PERMANENT",
            duration_days=36500,  # 100 years
            max_users=999,
            max_admins=5
        )
        
        # Remove expiration date for permanent license
        license_data['expiration_date'] = "PERMANENT"
        
        # Re-save with updated data
        encrypted_license = self.encrypt_license(license_data)
        with open(self.license_path, 'w', encoding='utf-8') as f:
            f.write(encrypted_license)
        
        return license_data

def interactive_license_creation():
    """Interactive CLI for creating licenses"""
    print("=" * 50)
    print("🏥 HOSPITAL POS LICENSE GENERATOR")
    print("=" * 50)
    print()
    
    generator = LicenseGenerator()
    
    while True:
        print("\n📋 MENU:")
        print("1. Create New License")
        print("2. Create Trial License (30 days)")
        print("3. Create Permanent License")
        print("4. Check Current License")
        print("5. Update/Extend License")
        print("6. View License Info")
        print("7. Exit")
        
        choice = input("\nSelect option (1-7): ").strip()
        
        if choice == "1":
            print("\n📝 Create New License")
            hospital_name = input("Hospital Name: ").strip()
            if not hospital_name:
                print("❌ Hospital name is required!")
                continue
            
            try:
                duration = int(input("Duration (days, default 365): ") or "365")
                max_users = int(input("Max Users (default 7): ") or "7")
                max_admins = int(input("Max Admins (default 2): ") or "2")
                
                generator.create_license(
                    hospital_name=hospital_name,
                    duration_days=duration,
                    max_users=max_users,
                    max_admins=max_admins
                )
                
            except ValueError:
                print("❌ Invalid input! Please enter numbers.")
                
        elif choice == "2":
            print("\n🆓 Create Trial License")
            hospital_name = input("Hospital Name: ").strip()
            if not hospital_name:
                print("❌ Hospital name is required!")
                continue
            
            try:
                trial_days = int(input("Trial Days (default 30): ") or "30")
                generator.create_trial_license(hospital_name, trial_days)
            except ValueError:
                print("❌ Invalid input!")
                
        elif choice == "3":
            print("\n⭐ Create Permanent License")
            hospital_name = input("Hospital Name: ").strip()
            if not hospital_name:
                print("❌ Hospital name is required!")
                continue
            
            generator.create_permanent_license(hospital_name)
            
        elif choice == "4":
            print("\n🔍 Checking License...")
            valid, message = generator.check_license()
            print(message)
            
        elif choice == "5":
            print("\n🔄 Update/Extend License")
            print("What would you like to update?")
            print("1. Extend Duration")
            print("2. Increase User Limit")
            print("3. Both")
            
            update_choice = input("Select option (1-3): ").strip()
            
            new_duration = None
            new_users = None
            
            if update_choice in ["1", "3"]:
                try:
                    extra_days = int(input("Additional days to add: ").strip())
                    new_duration = extra_days
                except ValueError:
                    print("❌ Invalid number of days!")
                    continue
                    
            if update_choice in ["2", "3"]:
                try:
                    user_limit = int(input("New maximum users: ").strip())
                    new_users = user_limit
                except ValueError:
                    print("❌ Invalid number of users!")
                    continue
            
            if new_duration or new_users:
                generator.update_license(new_duration, new_users)
            else:
                print("❌ No changes specified!")
                
        elif choice == "6":
            print("\n📄 License Information:")
            info = generator.get_license_info()
            if info:
                print(f"License ID: {info.get('license_id')}")
                print(f"Hospital: {info.get('hospital_name')}")
                print(f"Type: {info.get('license_type')}")
                print(f"Activated: {info.get('activation_date')}")
                print(f"Expires: {info.get('expiration_date')}")
                print(f"Max Users: {info.get('max_users')}")
                print(f"Max Admins: {info.get('max_admins')}")
                print(f"Features: {', '.join(info.get('features', []))}")
            else:
                print("❌ No license found!")
                
        elif choice == "7":
            print("\n👋 Goodbye!")
            break
            
        else:
            print("❌ Invalid choice! Please select 1-7.")

# Command line interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Hospital POS License Generator")
    parser.add_argument("--create", help="Create new license for hospital")
    parser.add_argument("--trial", help="Create trial license for hospital")
    parser.add_argument("--permanent", help="Create permanent license for hospital")
    parser.add_argument("--check", action="store_true", help="Check current license")
    parser.add_argument("--info", action="store_true", help="Show license information")
    parser.add_argument("--extend", type=int, help="Extend license by X days")
    parser.add_argument("--users", type=int, help="Update maximum users")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode")
    
    args = parser.parse_args()
    
    generator = LicenseGenerator()
    
    if args.interactive:
        interactive_license_creation()
        
    elif args.create:
        generator.create_license(hospital_name=args.create)
        
    elif args.trial:
        generator.create_trial_license(hospital_name=args.trial)
        
    elif args.permanent:
        generator.create_permanent_license(hospital_name=args.permanent)
        
    elif args.check:
        valid, message = generator.check_license()
        print(message)
        
    elif args.info:
        info = generator.get_license_info()
        if info:
            import json
            print(json.dumps(info, indent=2, ensure_ascii=False))
        else:
            print("No license found")
            
    elif args.extend or args.users:
        generator.update_license(args.extend, args.users)
        
    else:
        # Default: show help
        parser.print_help()
        
    print(f"\n📁 License location: {generator.license_path}")