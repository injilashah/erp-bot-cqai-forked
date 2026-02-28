import logfire
from datetime import datetime
from auth.authentication import verify_password, create_access_token
from schemas import AuthenticationError, AuthorizationError, InternalServerError

async def authenticate_user_for_login(email: str, password: str, db) -> dict:
    with logfire.span("user_login", email=email):
        try:
            # Find user by email
            user = await db.users.find_one({"email": email})
            
            if not user or not verify_password(password, user.get("password")):
                logfire.warning("Login failed: invalid credentials", email=email)
                raise AuthenticationError("Invalid email or password")
            
            if user.get("status") == "inactive":
                raise AuthorizationError(
                    "Your account has been deactivated. Please contact admin for further assistance"
                )
            
            is_admin = user.get("isSuperUser", False)
            is_handler = user.get("isHandler", False)  
            user_id = str(user["_id"])
        
            token_data = {
                "user_id": user_id, 
                "name": user.get("name"),
                "email":email,
                "access_level": user.get("access_level"),
                "is_admin": is_admin,
                "is_handler": is_handler,
            }
            access_token = create_access_token(data=token_data)
            
            # Update last login timestamp
            await db.users.update_one(
                {"_id": user["_id"]},
                {"$set": {"last_login": datetime.now()}}
            )
            
            logfire.info(
                "Login successful",
                email=email,
                is_admin=is_admin
            )
            
            return {
                "access_token": access_token,
               
            }
        
        except (AuthenticationError, AuthorizationError):
            
            raise
        
        except Exception as e:
            logfire.error("Login error", error=str(e), exc_info=True)
            raise InternalServerError("Login failed due to internal server error")
