import re
import asyncio
from datetime import datetime
from typing import Dict
from config.settings import VALID_DEPARTMENTS
from database.connection import DatabaseConnection
from config.settings import pwd_context
from auth.authentication import authenticate_employee_by_email
from schemas import ValidationError, ConflictError, InternalServerError

class UserSignup:
    
    def __init__(self):
        self.db_connection = DatabaseConnection()
        self.db = None

    def get_user_details(self) -> Dict[str, str]:
        """Collect all necessary user details"""
        print("=== User Registration ===")

        first_name = input("Enter your first name: ").strip()
        last_name = input("Enter your last name: ").strip()
        email = self._get_valid_email()
        department = self._get_department()
        position = input("Enter your position: ").strip()
        password = self._get_valid_password()
        confirm_password = self._get_password_confirmation(password)

        return {
            'name': f"{first_name} {last_name}",
            'email': email,
            'department': department,
            'position': position,
            'password': self.hash_password(password),
            'created_at': datetime.now().isoformat()
        }

    def _get_valid_email(self) -> str:
        """Get and validate email address (CLI only)"""
        while True:
            email = input("Enter your email address: ").strip().lower()
            try:
                return self.validate_email(email)
            except ValueError as e:
                print(f"Invalid email format. Please try again.")

    @staticmethod
    def validate_email(email: str) -> str:
        """Validate and normalize email address"""
        email = email.strip().lower()
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValidationError("Invalid email format")
        return email

    @staticmethod
    def validate_department(department: str) -> str:
        """Validate and normalize department"""
        department = department.strip()
        if department not in VALID_DEPARTMENTS:
            raise ValidationError(f"Invalid department. Must be one of: {', '.join(VALID_DEPARTMENTS)}")
        return department

    @staticmethod
    def validate_password(password: str, confirm_password: str = None) -> None:
        """Validate password strength"""
        
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter")

        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter")

        if not re.search(r'[0-9]', password):
            raise ValidationError("Password must contain at least one number")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError("Password must contain at least one special character")

        if confirm_password is not None and password != confirm_password:
            raise ValidationError("Passwords do not match")

    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)
       
    @staticmethod
    def prepare_user_data(
        first_name: str,
        last_name: str,
        email: str,
        department: str,
        position: str,
        password: str,
        confirm_password: str,
        isSuperUser: bool = False,
        status: str = "active",
        isHandler: bool = False,
        access_level: int = None
    ) -> Dict[str, str]:
        """Validate and prepare user data for registration """
        #email_normalized = UserSignup.validate_email(email)
        department_normalized = UserSignup.validate_department(department)
        UserSignup.validate_password(password, confirm_password)
        
        return {
            'name': f"{first_name} {last_name}",
            'email': email,
            'department': department_normalized,
            'position': position.strip(),
            'password': UserSignup.hash_password(password),
            'joining_date': datetime.now().date().isoformat(),
            'isSuperUser': isSuperUser,
            'status': status or 'active',
            'created_at': datetime.now().isoformat(),
            "isHandler": isHandler,
            "access_level": access_level
        }

    async def register_user_from_data(self, user_data) -> Dict:
        """Register user from prepared user data """
        try:
            
            if self.db is None:
                self.db = await self.db_connection.connect_to_mongo()

            # Check if user already exists in MongoDB
            existing_user = await authenticate_employee_by_email(
                user_data['email'],self.db
            )

            if existing_user:
                raise ConflictError("User with this email already exists")

            result = await self.db.users.insert_one(user_data)
            if not result.inserted_id:
               raise InternalServerError("Failed to create user account")

            return {
                    
                    "message": f"User registered successfully",
                    "user_id": str(result.inserted_id)
                }
        except ConflictError:
          raise
        except ValidationError:
          raise
    
        except Exception as e:
          raise InternalServerError("Failed to create user account")    
        
    def _get_department(self) -> str:
        """Get department from predefined options (CLI only)"""
        print("\nAvailable departments:")
        for i, dept in enumerate(VALID_DEPARTMENTS, 1):
            print(f"{i}. {dept}")

        while True:
            try:
                choice = int(input("Select your department (1-8): "))
                if 1 <= choice <= len(VALID_DEPARTMENTS):
                    return VALID_DEPARTMENTS[choice - 1]
                else:
                    print("Invalid choice. Please select 1-8.")
            except ValueError:
                print("Please enter a number.")

    def _get_valid_password(self) -> str:
        """Get and validate password (CLI only)"""
        while True:
            password = input("Enter password (min 8 characters): ")
            
            self.validate_password(password)
            return password   

    def _get_password_confirmation(self, original_password: str) -> str:
        """Confirm password matches (CLI only)"""
        while True:
            confirm = input("Confirm password: ")
            
            self.validate_password(original_password, confirm)
            return confirm
            
    async def register_user(self) -> bool:
        """Main registration function with MongoDB storage"""
        try:
    
            if self.db is None:
                self.db = await self.db_connection.connect_to_mongo()

            user_data = self.get_user_details()
            
            result = await self.register_user_from_data(user_data)
            
            print("Registration successful!")
            print(f"Welcome, {user_data['name']}!")
            print(f"Department: {user_data['department']}")
            print(f"User ID: {result['user_id']}")
            return True

        except KeyboardInterrupt:
            print("\n\nRegistration cancelled.")
            return False
        except Exception as e:
            print(f"Registration failed: {str(e)}")
            return False

async def main():
    """Main function with async MongoDB operations"""
    signup = UserSignup()

    try:
        success = await signup.register_user()

        if success:
            print("\nYou can now log in with your credentials!")
        else:
            print("\n Registration was not completed.")
    except Exception as e:
        print(f" Application error: {str(e)}")
    finally:
        
        if signup.db_connection and hasattr(signup.db_connection, 'close_mongo_connection'):
            await signup.db_connection.close_mongo_connection()

if __name__ == "__main__":
    asyncio.run(main())