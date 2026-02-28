from datetime import datetime
from fastapi import HTTPException
from typing import Optional
from schemas import EmployeeStatus, NotFoundError,ValidationError,InternalServerError
from auth.authentication import authenticate_employee_by_email

class HandleEmployeeAuthorization:
    """Service class to handle employee authorization changes"""
    
    def __init__(self, db):
        self.db = db
    
    def validate_update_fields(
        self,
        access_level: Optional[int],
        isHandler: Optional[bool],
        status: Optional[EmployeeStatus]
    ):
        """Validate that at least one field is provided"""
        if all(field is None for field in [access_level, isHandler, status]):
            raise ValidationError(
              "At least one field must be provided"
            )
        
    def build_update_document(
        self,
        access_level: Optional[int],
        isHandler: Optional[bool],
        status: Optional[EmployeeStatus],
        admin_email: str
    ) -> tuple[dict, list]:
        """Build the update document and changes list"""
        update_fields = {}
        changes_made = []
        
        if access_level is not None:
            update_fields["access_level"] = access_level
            changes_made.append(f"access_level: {access_level}")
        
        if isHandler is not None:
            update_fields["isHandler"] = isHandler
            changes_made.append(f"isHandler: {isHandler}")
        
        if status is not None:
            update_fields["status"] = status.value
            changes_made.append(f"status: {status.value}")
        
        # Add metadata
        update_fields["last_modified_by"] = admin_email
        update_fields["last_modified_at"] = datetime.now()
        
        return update_fields, changes_made
    
    async def update_employee_authorization(
        self,
        employee_email: str,
        update_fields: dict
    ) -> bool:
        """Update employee authorization in database"""
        result = await self.db.users.update_one(
            {"email": employee_email},
            {"$set": update_fields}
        )
        
        if result.modified_count == 0:
            raise InternalServerError(
            "Failed to update employee authorization"
            )
        
        return True
    
    async def change_employee_authorization(
        self,
        admin_user: dict,
        employee_email: str,
        access_level: Optional[int],
        isHandler: Optional[bool],
        status: Optional[EmployeeStatus]
    ) -> dict:
        """
        Main function to handle employee authorization change
        
        Returns:
            dict: Response with success message and changes made
        """
        self.validate_update_fields(access_level, isHandler, status)
        
        employee = await authenticate_employee_by_email(employee_email,self.db)
        if employee is None:
                raise NotFoundError(
                        f"Employee with email '{employee_email}' not found"
                    )
        
        if employee_email == admin_user.get("email"):
            raise ValidationError(
               "You cannot modify your own super user status"
            )
        
        
        update_fields, changes_made = self.build_update_document(
            access_level,
            isHandler,
            status,
            admin_user.get("email")
        )
        
        # 6. Update employee in database
        await self.update_employee_authorization(employee_email, update_fields)
        
        # 7. Return response
        return {
            "message": f"Authorization updated for {employee_email}",
            "changes_made": changes_made,
            "updated_by": admin_user.get("email")
        }

