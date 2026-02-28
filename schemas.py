from enum import Enum
from pydantic import BaseModel, Field, EmailStr,StringConstraints, ConfigDict
from dataclasses import dataclass
from datetime import datetime
from typing_extensions import Annotated,List,Optional

class BaseRequestModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

NonEmptyStr = Annotated[
    str,
    StringConstraints(
        min_length=1,
        strip_whitespace=True
    )
]

class Department(str,Enum):
    COI = "COI"
    HR = "HR"
    IT = "IT"
    BRANDING_AND_MARKETING= "Branding and Marketing"
    ALL = "All"
    FACILITIES = "Facilities"
    MEDIA_AND_COMMUNICATIONS = "Media and communications"
    TRAININGS = "Trainings"

class Role(int, Enum):
    INTERN = 1
    JUNIOR = 2
    SENIOR = 3
    LEAD = 4
    MANAGER = 5
    DIRECTOR = 6
    C_LEVEL = 7
    ALL = 0

class IngestionResponse(BaseModel):
    message: str
    files_processed: List[str]
    
class RoleSchema(BaseModel):
    role: str
    level: int

class RaiseTicketRequest(BaseRequestModel):
    query: str = Field(..., min_length=15, max_length=1000, description="User message describing the issue")

class AskQuestionRequest(BaseRequestModel):
    query:str = Field(..., min_length=15, max_length=1000, description="User question to ask the RAG system")

class SchemaResponse(BaseModel):
    departments: List[str]
    roles: List[RoleSchema]

@dataclass
class AccessControl:
    """Access control configuration for a document"""
    departments: List[Department]
    min_access_level: Role
    is_public: bool = False
    specific_users: Optional[List[str]] = None

class EmployeeStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"

class UploadMode(str, Enum):
    SINGLE = "single"
    MULTIPLE = "multiple"

@dataclass
class EvaluationRow:
    """Single row for evaluation"""
    question: str
    answer: str
    retrieved_contexts: List[str]
    #grading_notes: Optional[str]
    reference: str
    reference_contexts:List[str]

class MessageRole (str, Enum):
    USER="user"
    Handler = "handler"

class Category(str, Enum):
    IT = "IT"
    HR = "HR"
    FACILITIES = "Facilities"
    ADMIN = "Admin"
    MEDIA_AND_COMMUNICATIONS = "Media and communications"
    BRANDING_AND_MARKETING = "Branding and Marketing"
    COI = "COI"
    TRAININGS = "Trainings"

class Message(BaseModel):
    role: MessageRole
    user_query: Optional[str] = None
    handler_response: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
class User(BaseModel):
    user_id: str = Field(..., description="unique mongodb document  id in the users collection")
    name: str = Field(...,  description="Name of the employee/user")
    email: EmailStr
    department: str = Field(...,  description="Department of the employee/user")
    position: str = Field(..., description="Designation of the employee/user")

class ChatResponse(BaseModel):
    ticket_sent: bool = False
    handler: Category = None
    notification_sent: bool = False
   
class TicketResponseItem(BaseModel):
    """Single handler response in a ticket's response history."""
    response_id: str = Field(..., description="Unique identifier for this response")
    content: str = Field(..., description="The actual response text")
    date: datetime = Field(..., description="ISO timestamp when the response was created")


class TicketDetails(BaseModel):
    id: Optional[str] = Field(None, description="MongoDB ObjectId as string")
    recipient_email: str = Field(..., description="Email ID where the ticket was sent")
    recipient_category: str = Field(..., description="Department or team receiving the ticket")
    issue: str = Field(..., description="The actual email content sent")
    user_info: User = Field(..., description="Details of the user who raised the ticket")
    ticket_status: str = Field(default="To_do", description="Ticket processing status")
    created_at: Optional[str] = Field(None, description="ISO timestamp when the ticket was created")
    responses: Optional[List["TicketResponseItem"]] = Field(
        default_factory=list,
        description="List of handler responses (each with response_id, content, date)"
    )
    updated_at: Optional[str] = Field(None, description="ISO timestamp when the ticket was last updated")

class TicketLog(BaseModel):
    recipient_email: str = Field(..., description="Email ID where the ticket was sent")
    recipient_category: str = Field(..., description="Department or team receiving the ticket")
    issue: str = Field(..., description="The actual email content sent")
    user_info: User = Field(..., description="Details of the user who raised the ticket")
    ticket_status: str = Field(default="To_do", description="Ticket processing status")
     
class HealthResponse(BaseModel):
    status: str = "healthy"
    database: bool
    email: bool

class TicketResponse(BaseModel):
    ticket_id: str
    reply_message: str

class TicketStatus(str, Enum):
    to_do = "To_do"
    in_progress = "In-Progress"
    resolved = "Resolved"
    rejected = "Rejected"

class CreateInviteRequest(BaseRequestModel):
    email: EmailStr = Field(..., description="Email address of the person to invite")
    access_level: int = Field(..., ge=0, le=7, description="Access level (0-7)")

class CreateInviteResponse(BaseModel):

    message: str
    invite_id: str
    expires_at: str
    email_sent: bool

class UserDetails(BaseModel):
    id: str
    name: str
    email: str
    department: str
    position: str
    access_level: int
    isHandler: bool
    status: str
    
class GetAllUsersResponse(BaseModel):
    total_users: int
    users: List[UserDetails]

class RegisterUserRequest(BaseRequestModel):
    token: NonEmptyStr
    first_name: NonEmptyStr = Field(min_length=1, max_length=50)
    last_name: NonEmptyStr = Field(min_length=1, max_length=50)
    department: NonEmptyStr
    position: NonEmptyStr
    password: str = Field(min_length=8, max_length=100)
    confirm_password: str = Field(min_length=8, max_length=100)

class RegisterAdminRequest(BaseRequestModel):
    first_name: NonEmptyStr = Field(min_length=1, max_length=50)
    last_name: NonEmptyStr = Field(min_length=1, max_length=50)
    email: EmailStr
    department: NonEmptyStr
    position: NonEmptyStr
    password: str = Field(min_length=8, max_length=100)
    confirm_password: str = Field(min_length=8, max_length=100)
    isHandler: bool = False
    access_level: int = Field(..., ge=0, le=7)

class ChangeEmployeeAuthorizationRequest(BaseRequestModel):
    employee_email: EmailStr
    access_level: Optional[int] = Field(None, ge=0, le=7)
    isHandler: Optional[bool] = False
    status: Optional[EmployeeStatus] = EmployeeStatus.ACTIVE

TicketID = Annotated[
    str,
    StringConstraints(
        min_length=24,
        max_length=26,
        pattern=r"^[a-f0-9]{24}$"
    )
]

class EscalateTicketRequest(BaseRequestModel):
    ticket_id: TicketID
    new_department: Category

class RespondToTicketRequest(BaseRequestModel):
    ticket_id: TicketID
    reply_message: str = Field(max_length=1000)

class LoginRequest(BaseRequestModel):
    email: NonEmptyStr
    password: NonEmptyStr

# Custom Exception Classes
class APIException(Exception):
    """Base exception for API errors"""
    def __init__(self, error_code: str, message: str, status_code: int = 400):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class ValidationError(APIException):
    """Raised when input validation fails"""
    def __init__(self, message: str):
        super().__init__("VALIDATION_ERROR", message, 422)

class AuthenticationError(APIException):
    """Raised when authentication fails"""
    def __init__(self, message: str):
        super().__init__("AUTHENTICATION_ERROR", message, 401)

class AuthorizationError(APIException):
    """Raised when authorization fails"""
    def __init__(self, message: str):
        super().__init__("AUTHORIZATION_ERROR", message, 403)

class NotFoundError(APIException):
    """Raised when resource is not found"""
    def __init__(self, message: str):
        super().__init__("NOT_FOUND", message, 404)

class ConflictError(APIException):
    """Raised when there's a conflict (e.g., duplicate resource)"""
    def __init__(self, message: str):
        super().__init__("CONFLICT", message, 409)

class ServiceUnavailableError(APIException):
    """Raised when external service is unavailable"""
    def __init__(self, message: str):
        super().__init__("SERVICE_UNAVAILABLE", message, 503)

class InternalServerError(APIException):
    """Raised when there's an internal server error"""
    def __init__(self, message: str):
        super().__init__("INTERNAL_SERVER_ERROR", message, 500)


class StreamingGenerationError(APIException):
    """
    Raised when streamed LLM response generation fails.
    """
    def __init__(self, message: str = "Streaming generation failed"):
        super().__init__(message)