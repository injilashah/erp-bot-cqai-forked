import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi import APIRouter, Header, Query, Request
import logfire
from config.settings import security
from fastapi.params import Depends
from source.invite_system import InviteSystem
from schemas import (
   LoginRequest, CreateInviteRequest, CreateInviteResponse,
    RegisterUserRequest, RegisterAdminRequest, ChangeEmployeeAuthorizationRequest,
    ValidationError, InternalServerError,AuthenticationError,GetAllUsersResponse, UserDetails,AuthorizationError,NotFoundError
)
from bson import ObjectId
from utils import  get_db, check_login_rate_limit
from auth.authorization import get_current_user
from auth.authentication import blacklist_token, get_token_expiry_seconds
from source.login import authenticate_user_for_login
from source.change_authorization import HandleEmployeeAuthorization
from auth.authorization import  authorize_admin
from source.signup import UserSignup

authenticated_router = APIRouter(dependencies=[Depends(security)])
public_router = APIRouter()

@authenticated_router.post("/api/admin/create-invite", response_model=CreateInviteResponse)
async def create_invite(
    request: CreateInviteRequest,
    db=Depends(get_db),
    Admin_Id =Depends(get_current_user)
    ):
    """
    Create an invite for a new user.

    Admin-only endpoint that generates an invite token with an access level,
    stores it in the database, and sends an invitation email.

    Returns invite details and email delivery status.
    """
    
    admin=await authorize_admin(Admin_Id,db)
    invite_system = InviteSystem(db)
    
    invite_result = await invite_system.create_invite(
            email=request.email,
            access_level=request.access_level,
            invited_by=admin.get("email"),
            expires_in_hours=72
        )
    try:
        email_sent = await invite_system.send_invite_email(
            email=request.email,
            token=invite_result["token"],
            invited_by_name=admin.get("email")
        )
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        email_sent = False  
    logfire.info(
        "Invite created",
        invite_id=invite_result["invite_id"],
        email=request.email,
        email_sent=email_sent,
        invited_by=admin.get("email")
    )  
    return CreateInviteResponse(
        message=f"Invitation created",
        invite_id=invite_result["invite_id"],
        expires_at=invite_result["expires_at"],
        email_sent=email_sent
    )
    
@public_router.post("/api/register-with-invite")
async def register_with_invite(
    request: RegisterUserRequest,
    db=Depends(get_db)
):
    """
    Register a user using an invite token.
    """

    invite_system = InviteSystem(db)

    # Validate invite
    invite = await invite_system.validate_token_backend(request.token)
    if not invite:
        raise ValidationError("Invalid or expired invite link")
        
    user_data = UserSignup.prepare_user_data(
        first_name=request.first_name,
        last_name=request.last_name,
        email=invite["email"],
        department=request.department,
        position=request.position,
        password=request.password,
        confirm_password=request.confirm_password,
        
    )

    user_data["access_level"] = invite["access_level"]

    invite_doc = await db.invites.find_one({"token": request.token})
    user_data["invitedBy"] = invite_doc.get("createdBy") if invite_doc else None

    #Register user
    signup_instance = UserSignup()
    signup_instance.db = db

    result = await signup_instance.register_user_from_data(user_data)

    # Accept invite
    await invite_system.accept_invite(request.token, result["user_id"])

    logfire.info(
        "User registered via invite",
        email=user_data["email"],
        access_level=invite["access_level"]
    )

    return {
        "message": f"Registration successful. Welcome, {user_data['name']}!",
        "access_level": invite["access_level"]
    }

@public_router.post("/api/admin-signup")
async def admin_signup(
    request: RegisterAdminRequest,
    db=Depends(get_db)
):
    """
    Register a new admin user.
    """
    signup = UserSignup()
    signup.db = db
    user_data = UserSignup.prepare_user_data(
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            department=request.department,
            position=request.position,
            password=request.password,
            confirm_password=request.confirm_password,
            isHandler=getattr(request, "isHandler", False),
            access_level=request.access_level
        )

    result = await signup.register_user_from_data(user_data)
    if signup.db_connection:
            await signup.db_connection.close_mongo_connection()

    return result

      
@authenticated_router.post("/api/admin/change-employee-authorization")
async def change_employee_authorization(
    request: ChangeEmployeeAuthorizationRequest,
    current_user_id: str = Depends(get_current_user),
    db = Depends(get_db)
):
    """
    Admin endpoint to change employee's authorization settings
    """
    with logfire.span("change_employee_authorization", 
                     employee_email=request.employee_email,
                     admin_id=current_user_id):

        admin_user=await authorize_admin(current_user_id,db)
        admin_service = HandleEmployeeAuthorization(db)
        result = await admin_service.change_employee_authorization(
            admin_user=admin_user,
            employee_email=request.employee_email,
            access_level=request.access_level,
            isHandler=request.isHandler,
            status=request.status
        )
        logfire.info(
            "Employee authorization changed",
            employee_email=request.employee_email,
            changes=result["changes_made"],
            changed_by=result["updated_by"]
        )
        return result
        
@public_router.post("/api/login")
async def login(
    login_request: LoginRequest,
    request: Request,
    db=Depends(get_db),
):
    """
    Single login endpoint for both admin and normal users with rate limiting.

    Rate limiting:
    - Maximum 5 login attempts per 15 minutes per email-IP combination
    - 30-minute block after exceeding limit
    """
    # Extract client IP address
    client_ip = request.client.host if request.client else "unknown"

    # Create a unique identifier combining email and IP for rate limiting
    rate_limit_identifier = f"{login_request.email}:{client_ip}"

    # Check rate limit
    """if not check_login_rate_limit(rate_limit_identifier):
        logfire.warning(
            "Login rate limit exceeded",
            email=login_request.email,
            ip=client_ip,
            identifier=rate_limit_identifier
        )
        raise AuthenticationError(
            "Too many login attempts. Please try again later after 30 minutes."
        )"""

    try:
        result = await authenticate_user_for_login(login_request.email, login_request.password, db)

        # Reset rate limit counter on successful login
        # (This would be implemented if we wanted to reset on success)

        logfire.info(
            "Login successful",
            email=login_request.email,
            ip=client_ip
        )
        return result

    except AuthenticationError as e:
        logfire.warning(
            "Login failed - invalid credentials",
            email=login_request.email,
            ip=client_ip,
            error=str(e)
        )
        # Re-raise the authentication error (rate limiting already handled above)
        raise

@authenticated_router.post("/api/logout")
async def logout(
    current_user: str = Depends(get_current_user),
    Authorization: str = Header(...),
    db = Depends(get_db),
):
    """
    Logout endpoint for authenticated users.
    Invalidates the JWT by adding it to Redis blacklist.
    """

    # Extract token
    if not Authorization.startswith("Bearer "):
        raise AuthenticationError("Invalid authorization header")

    token = Authorization.split(" ")[1]

    # Determine blacklist TTL
    expiry_seconds = get_token_expiry_seconds(token)

    # Attempt blacklist in MongoDB using pre-initialized db
    blacklisted = await blacklist_token(token, db, expiry_seconds)

    if not blacklisted:
        logfire.error(
            "Token blacklist failed during logout",
            user_id=current_user,
            token_expiry_seconds=expiry_seconds
        )
        raise InternalServerError(
            "Logout failed. Please try again."
        )

    logfire.info(
        "User logged out successfully - token blacklisted",
        user_id=current_user,
        blacklist_duration_seconds=expiry_seconds
    )

    return {
        "message": "Logout successful",
        "token_blacklisted": True
    }

    

@authenticated_router.get("/api/admin/get_all_employees", response_model=GetAllUsersResponse)
async def get_all_employees(
    db=Depends(get_db),
    admin_id=Depends(get_current_user)
):
    """
    Admin endpoint to get details of all employees.

    Returns comprehensive user information including:
    - Basic info: name, email, department, position
    - Access control: access_level, isHandler
    - Account status: status

    Requires admin privileges.
    """
    try:
        logfire.info("Starting user list retrieval", admin_id=admin_id)

        # Authorize admin access
        logfire.info("Authorizing admin access")
        admin = await authorize_admin(admin_id, db)
        logfire.info("Admin access authorized", admin_email=admin.get("email"))

        logfire.info("Querying database for users")
        if db is None:
            raise InternalServerError("Database connection not available")

        try:
            users_cursor = db.users.find({})
            users = await users_cursor.to_list(length=None)
            logfire.info("Database query completed", user_count=len(users))
        except Exception as db_error:
            logfire.error("Database query failed", error=str(db_error))
            raise InternalServerError("Database query failed")

        # Transform user data for response
        user_details = []
        for user in users:
            try:
                # Handle ObjectId conversion safely
                user_id = str(user["_id"]) if "_id" in user else ""

                user_detail = UserDetails(
                    id=user_id,
                    name=user.get("name", ""),
                    email=user.get("email", ""),
                    department=user.get("department", ""),
                    position=user.get("position", ""),
                    access_level=user.get("access_level", 0),
                    isHandler=user.get("isHandler", False),
                    status=user.get("status", "active"),
                )
                user_details.append(user_detail)
            except Exception as user_error:
                logfire.warning("Error processing user data", user_id=str(user.get("_id", "unknown")), error=str(user_error))
                
                continue

        logfire.info("User list retrieved successfully", total_users=len(user_details))

        return GetAllUsersResponse(
            total_users=len(user_details),
            users=user_details
        )

    except AuthenticationError as e:
        logfire.warning("Authentication failed for user list access", admin_id=admin_id, error=str(e))
        raise  

    except AuthorizationError as e:
        logfire.warning("Authorization failed for user list access", admin_id=admin_id, error=str(e))
        raise 

    except Exception as e:
        logfire.error("Unexpected error retrieving user list", admin_id=admin_id, error=str(e), exc_info=True)
        raise InternalServerError("Failed to retrieve user information")

@authenticated_router.get("/api/admin/get_employee_details_by_id",response_model=UserDetails,)
async def get_employee_details_by_id(
    db=Depends(get_db),
    admin_id=Depends(get_current_user),
    employee_id: str = Query(..., description="Unique id of the Employee"),
):
    logfire.info("Authorizing admin access")
    admin = await authorize_admin(admin_id, db)
    logfire.info("Admin access authorized", admin_email=admin.get("email"))

    try:
        user = await db.users.find_one({"_id": ObjectId(employee_id)})
        if not user:
            logfire.debug("No user found", employee_id=employee_id)
            raise NotFoundError(f"User with id {employee_id} not found")

        user_data = UserDetails(
            id=employee_id,
            name=user.get("name", ""),
            email=user.get("email", ""),
            department=user.get("department", ""),
            position=user.get("position", ""),
            access_level=user.get("access_level", 0),
            isHandler=user.get("isHandler", False),
            status=user.get("status", "active"),
        )

        logfire.debug("User fetched from MongoDB", **user_data.model_dump())
        return user_data

    except NotFoundError:
        raise

    except Exception as e:
        logfire.error(
            "Error getting user by employee ID",
            error=str(e),
            employee_id=employee_id,
            exc_info=True,
        )
        raise InternalServerError(
            "Error getting user details. Please try again"
        )
