"""
User Invite System with Token Generation
Simple invite system using smtplib for email delivery
"""
from config.settings import BASE_URL,SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional
#import resend
from dotenv import load_dotenv
from auth.authentication import authenticate_employee_by_email
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from schemas import ConflictError, InternalServerError
load_dotenv()

def get_access_level(level: int) -> str:
    """Get access level as string"""
    return str(level)

def validate_access_level(level: int) -> bool:
    """Validate if access level is valid"""
    return 0 <= level <= 7

class InviteSystem:
    """Handle user invitations with tokens"""
    
    def __init__(self, db):
        self.db = db
        self.sender_email = SMTP_USERNAME
        self.base_url = BASE_URL
        self.smtp_server = SMTP_SERVER
        self.smtp_port = SMTP_PORT
        self.sender_password = SMTP_PASSWORD
        
    def generate_invite_token(self) -> str:
        """Generate a secure random token"""
        return secrets.token_urlsafe(32)
    
    async def create_invite(
        self,
        email: str,
        access_level: int,
        invited_by: str,
        expires_in_hours: int = 72
    ) -> Dict:
        """Create an invitation record in the database"""

        # Check if email already exists in users
        existing_user = await authenticate_employee_by_email(email,self.db )
        if existing_user is not None:
            raise ConflictError("User with this email already exists")
        
        existing_invite = await self.db.invites.find_one({
            "email": email,
            "isUsed": False,
            "expiresAt": {"$gt": datetime.now()}
        })
        if existing_invite:
            raise ConflictError("Active invite already exists for this email")

        token = self.generate_invite_token()
        invite_data = {
            "email": email,
            "access_level": access_level,
            "token": token,
            "createdBy": invited_by,
            "isUsed": False,
            "usedBy": None,
            "createdAt": datetime.now(),
            "expiresAt": datetime.now() + timedelta(hours=expires_in_hours)
        }
       
        result = await self.db.invites.insert_one(invite_data)
        
        if not result.inserted_id:
            raise InternalServerError("Failed to create invite")
        
        return {
            "invite_id": str(result.inserted_id),
            "token": token,
            "email": email,
            "expires_at": invite_data["expiresAt"].isoformat()
        }
    
    async def send_invite_email(
         self,
        email: str,
        token: str,
        invited_by_name: str
    ) -> bool:
        """Send simple invitation email using SMTP"""
        
        try:
            # Create signup URL #erp.com/signup
            signup_url = f"{self.base_url}/register-with-invite?token={token}"
        
            # Print the registration URL to terminal
            print(f"Registration URL sent to {email}:")
            print(f"   {signup_url}")
            print(f"   (Token: {token[:20]}...)")
            print()
            
            # Simple HTML email
            html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2>You're Invited!</h2>
                <p>Hello,</p>
                <p><strong>{invited_by_name}</strong> has invited you to join our platform.</p>
                <p>Click the button below to complete your registration:</p>
                <p><a href="{signup_url}" style="display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px;">Complete Registration</a></p>
                <p style="color: #666; font-size: 14px;">This invitation will expire in 72 hours.</p>
                <p style="color: #666; font-size: 14px;"><strong>Note:</strong> This link will take you to the invitation registration page where you'll need to provide your personal details.</p>
                <p style="color: #666; font-size: 12px;">If the button doesn't work, copy this link: {signup_url}</p>
            </div>
            """
            
            # Create email message
            message = MIMEMultipart("alternative")
            message["Subject"] = "You're Invited to Join!"
            message["From"] = self.sender_email
            message["To"] = email
            
            # Attach HTML content
            html_part = MIMEText(html, "html")
            message.attach(html_part)
            
            # Send email using SMTP
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(message)
            
            print(f"Email sent successfully to {email}")
            return True
            
        except Exception as e:
            print(f"Failed to send email: {str(e)}")
            return False
    
    async def validate_token_backend(self, token: str) -> Optional[Dict]:
        """Validate invite token in backend"""
        
        invite = await self.db.invites.find_one({
            "token": token,
            "isUsed": False,
            "expiresAt": {"$gt": datetime.now()}
        })
        
        if not invite:
            return None
        
        return {
            "email": invite["email"],
            "access_level": invite["access_level"],
            "expires_at": invite["expiresAt"]
        }
    
    async def accept_invite(self, token: str, user_id: str) -> bool:
        """Mark invite as used after registration"""
        
        result = await self.db.invites.update_one(
            {
                "token": token,
                "isUsed": False,
                "expiresAt": {"$gt": datetime.now()}
            },
            {
                "$set": {
                    "isUsed": True,
                    "usedBy": user_id,
                    "usedAt": datetime.now()
                }
            }
        )
        
        return result.modified_count > 0
    
    async def get_active_invites(self, admin_id: str) -> list:
        """Get all active invites created by admin"""
        
        invites = await self.db.invites.find({
            "createdBy": admin_id,
            "isUsed": False,
            "expiresAt": {"$gt": datetime.now()}
        }).sort("createdAt", -1).to_list(length=100)
        
        now = datetime.now()
        return [
            {
                "id": str(invite["_id"]),
                "email": invite["email"],
                "access_level": invite["access_level"],
                "createdAt": invite["createdAt"].isoformat(),
                "expiresAt": invite["expiresAt"].isoformat(),
                "timeLeft": str(invite["expiresAt"] - now)
            }
            for invite in invites
        ]