
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi import APIRouter, Query
from typing import Union, List
import logfire
from bson import ObjectId
from config.settings import security
from fastapi.params import Depends
from schemas import (
    ChatResponse, TicketLog, TicketDetails ,RaiseTicketRequest, RespondToTicketRequest,
    EscalateTicketRequest, NotFoundError, InternalServerError, ValidationError, ConflictError
)
from source.backend_trs_module.vector_search_for_routing.preprocess import PreprocessDataFrame
from source.backend_trs_module.vector_search_for_routing.retrieve import retrieve_department
from schemas import User
from utils import  get_db,build_page_link
from auth.authorization import get_current_user, authorize_handler
from auth.authentication import authenticate_user
import time
from fastapi import Request
from bson import ObjectId
router = APIRouter(dependencies=[Depends(security)])
email_service= None
db_service= None


def set_services(email, db):
    """Set the service instances from main.py"""
    global email_service, db_service
    email_service = email
    db_service = db

@router.post("/api/raise_ticket", response_model=Union[ChatResponse, str])
async def raise_ticket(
    request: RaiseTicketRequest,
    Employee_ID= Depends(get_current_user),
    db=Depends(get_db)
):
    """
    Raise a support ticket from a user query.

    Classifies the issue, routes it to the correct department,
    sends an email to the handler, and logs the ticket.

    Returns:
    - ticket_sent: Whether the ticket was created
    - handler: Assigned department
    - notification_sent: Email delivery status
    """
    with logfire.span("chat_message_flow", query=request.query, Employee_ID=Employee_ID):
        try:
            user_info = await authenticate_user(Employee_ID,db)

            user_info = User(
                user_id=str(user_info.get("_id")),
                name= user_info.get("name"),
                email= user_info.get("email"),
                department=user_info.get("department", "N/A"),
                position= user_info.get("position", "N/A"),
                
            )  
            user_info=user_info.model_dump()
            preprocessed_msg = PreprocessDataFrame.clean_text(request.query)
            department = retrieve_department(preprocessed_msg)
            recipient_email = await db_service.get_handler_email(department)
            user_query= request.query
            message_id = await email_service.send_issue_email(recipient_email, user_query, user_info)
            email_sent = bool(message_id)
            ticket_info=TicketLog(
                recipient_email= recipient_email,
                recipient_category= department,
                issue=f"{request.query}",
                user_info=user_info,
                ticket_status= "To_do",
            ).model_dump()
            insert_id = await db_service.log_ticket(ticket_info)
            logfire.info("Ticket successfully created", ticket_id=insert_id)
            return ChatResponse(ticket_sent=True, handler=department,notification_sent=email_sent,)
        except NotFoundError:
                raise 
        except Exception as e:
            logfire.exception("Error from raise_ticket endpoint", error=str(e))
            raise

@router.get("/api/get_tickets_raised_by_user")
async def get_tickets_raised_by_user(
    status: List[str] = Query([], description="Filter by ticket statuses (To_do, In-Progress, Resolved, Rejected). Can specify multiple times."),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(5, ge=1, le=50, description="Number of items per page"),
    req: Request = None,
    Employee_ID=Depends(get_current_user)
):
    """
    Retrieve tickets raised by the authenticated user.

    Query Parameters:
    - status: Optional[List[str]] - Filter by ticket status (To_do, In-Progress, Resolved, Rejected). Can specify multiple times.
      Example: ?status=To_do&status=In-Progress
    - page: int - Page number (default: 1)
    - page_size: int - Number of items per page (default: 5, max: 50)

    Returns:
    - List of tickets raised by the user
    """
    try:

        # If status list is provided, filter by those statuses; otherwise get all tickets
        status_list = status if status else None
        offset=(page - 1) * page_size
        logs,total_records = await db_service.get_ticket_logs(Employee_ID, status_list, limit=page_size, offset=offset)
        has_next = offset + page_size < total_records
        has_prev = page > 1

        next_link = (
            build_page_link(req, page + 1, page_size)
            if has_next else None
        )

        prev_link = (
            build_page_link(req, page - 1, page_size)
            if has_prev else None
        )
        return {
            "data": logs,
            "total": total_records,
            "pagination": {
                "page": page,
                "next": next_link,
                "previous": prev_link
            }
        }
        
    except Exception as e:
        raise 

@router.get("/api/get_tickets_assigned_to_handler")
async def get_tickets_assigned_to_handler(
    status: List[str] = Query([], description="Filter by ticket statuses (To_do, In-Progress, Resolved, Rejected). Can specify multiple times."),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(5, ge=1, le=50, description="Number of items per page"),
    request: Request = None,
    Handler_ID=Depends(get_current_user)
):
    #later a handler input could be included to filter tickets for a specific date-range
    """
    Retrieve tickets assigned to the authenticated handler

    Query Parameters:
    - status: Optional[List[str]] - Filter by ticket status (To_do, In-Progress, Resolved, Rejected). Can specify multiple times.
      Example: ?status=To_do&status=In-Progress
    - page: int - Page number (default: 1)
    - page_size: int - Number of items per page (default: 5, max: 50)

    Returns:
    - Tickets assigned to the handler
    """

    try:
        status_list = status if status else None
        offset = (page - 1) * page_size
        ticket_logs,total_records = await db_service.get_tickets_raised(Handler_ID,status_list, limit=page_size, offset=offset)
        if ticket_logs is None:
            logfire.debug("Failed to retrieve tickets.")
            raise InternalServerError("Failed to retrieve tickets.")
        has_next = offset + page_size < total_records
        has_prev = page > 1

        next_link = (
            build_page_link(request, page + 1, page_size)
            if has_next else None
        )

        prev_link = (
            build_page_link(request, page - 1, page_size)
            if has_prev else None
        )
        return {
            "data": ticket_logs,
            "total": total_records,
            "pagination": {
                "page": page,
                "next": next_link,
                "previous": prev_link
            }
        }
        
    except Exception as e:
        raise 
    
@router.get("/api/get_ticket_details_by_ticket_id", response_model=TicketDetails)
async def get_ticket_details_by_ticket_id(
    ticket_id: str = Query(..., description="Unique ticket ID (24 character hex string)"),
    db=Depends(get_db),
    employee_id=Depends(get_current_user)
):
    """
    Get detailed information about a specific ticket.

    Access Control:
    - Handlers can  view tickets assigned to them and raised by them.
    - Regular users can only view tickets they created

    Returns:
    - Complete ticket information including status, and user details
    """
    try:
        user_info = await authenticate_user(employee_id, db)
        if not ticket_id or len(ticket_id) != 24 :
            raise ValidationError("Invalid ticket ID format. Must be a 24-character hexadecimal string.")

        if user_info.get("isHandler", False):
            
            query = {"_id": ObjectId(ticket_id),"$or": [{"recipient_email": user_info.get("email")},{"user_info.user_id": employee_id}]}
        else:
            query = {"_id": ObjectId(ticket_id), "user_info.user_id": employee_id}
 
        ticket_details = await db.Ticket_logs.find_one(query)

        if not ticket_details:
            logfire.warning("Ticket not found",
                          ticket_id=ticket_id,
                          user_id=employee_id,
                          isHandler=user_info.get("isHandler", False))
            raise NotFoundError("Ticket not found")
        ticket_details["id"] = str(ticket_details["_id"])
        ticket_details["created_at"] = str(ticket_details["created_at"])
        if "updated_at" in ticket_details:
            ticket_details["updated_at"] = str(ticket_details["updated_at"])
        logfire.info("Ticket details retrieved successfully",
                    ticket_id=ticket_id,
                    user_id=employee_id,
                    status=ticket_details.get("ticket_status"))

        return TicketDetails(**ticket_details)
    except ValidationError:
      raise
    except NotFoundError:
        raise
    except Exception as e:
        logfire.error("Error retrieving ticket details",
                     ticket_id=ticket_id,
                     user_id=employee_id,
                     error=str(e))
        raise InternalServerError("Failed to retrieve ticket details")
    
@router.post("/api/respond_to_ticket")
async def respond_to_ticket(request: RespondToTicketRequest, Handler_ID=Depends(get_current_user)):
    """
    Respond to a support ticket as a handler.
    Updates ticket status, stores the response,
    and notifies the employee via email.

    Returns:
    - Ticket_id: Ticket identifier
    - Updated_Status: New ticket status
    - notification_sent: Email delivery status
    """

    ticket_log = await db_service.get_ticket_info(request.ticket_id, Handler_ID)
    status = await email_service.predict_status(ticket_log["issue"], request.reply_message)
    await db_service.update_ticket_logs(request.ticket_id, status, request.reply_message)
    logfire.info("Database updated with latest status and response")
    # Send email notification to employee
    was_email_sent = await email_service.send_response_email(
        ticket_details=ticket_log,
        handler_reply=request.reply_message)
    return {
        "Ticket_id": request.ticket_id,
        "Updated_Status": status,
        "notification_sent": was_email_sent
    }


@router.post("/api/escalate_ticket")
async def escalate_ticket(
    request: EscalateTicketRequest,
    Handler_ID=Depends(get_current_user),
    db=Depends(get_db)
):
    """
    Escalate an assigned ticket to another department.

    Only the handler currently assigned to the ticket can escalate it.
 
    """
    try:
    
        handler = await authorize_handler(Handler_ID, db)
        
        
        if not request.ticket_id or len(request.ticket_id) != 24:
            raise ValidationError("Invalid ticket ID format. Must be a 24-character hexadecimal string.")
        
        if request.new_department.value == handler.get("department"):
            raise ConflictError("Ticket is already assigned to this department")
        
        ticket_log= await db.Ticket_logs.find_one({"_id": ObjectId(request.ticket_id)})
        
        if not ticket_log:
            raise NotFoundError("Ticket not found")

        user_info = ticket_log.get("user_info")
        email = ticket_log.get("recipient_email") 

        if user_info.get("user_id") == Handler_ID and  email != handler.get("email"):
            raise ConflictError("You cannot escalate Your own raised ticket.")
        
        if email != handler.get("email"):
            raise ConflictError("You can only escalate tickets assigned to you")
        
        new_recipient_email, updated_ticket= await db_service.escalate_and_update_ticket_info(request.ticket_id,request.new_department.value)

        user_info = updated_ticket.get("user_info")
       
        user_query= updated_ticket.get("issue")
        message_id = await email_service.send_issue_email(
            new_recipient_email,
            user_query,
            user_info
            
        )
        email_sent = bool(message_id)
        
        logfire.info(
            "Ticket escalated successfully",
            ticket_id=request.ticket_id,
            from_handler=handler.get("email"),
            to_department=request.new_department.value,
            to_handler_email=new_recipient_email,
        )

        return {
            "ticket_id": request.ticket_id,
            "new_department": request.new_department.value,
            "new_handler_email": new_recipient_email,
            "notification_sent": email_sent,
        }
    except (ValidationError, NotFoundError,ConflictError):
        raise
    except Exception as e:
        logfire.exception(
            "Error while escalating ticket",
            ticket_id=request.ticket_id,
            handler_id=Handler_ID,
            error=str(e),
        )
        raise InternalServerError("Failed to escalate ticket")

@router.get("/api/employee_ticket_stats")
async def get_employee_ticket_stats(Employee_ID: str = Depends(get_current_user), db= Depends(get_db)):
    """Retrieves the ticket statistics for tickets raised by employees"""
    start = time.perf_counter()
    pipeline = [
        {"$match": {"user_info.user_id": Employee_ID}}, 
        {"$group": {
            "_id": "$ticket_status",
            "count": {"$sum": 1}
        }}
    ]

    result = await db["Ticket_logs"].aggregate(pipeline).to_list(length=None)
    end = time.perf_counter()
    print(f"Aggregation query took {(end - start) * 1000:.2f}ms")
    stats = {doc["_id"]: doc["count"] for doc in result}
    stats["total_tickets"] = sum(stats.values())

    return {"stats": stats}
    


@router.get("/api/handler_ticket_stats")
async def get_handler_ticket_stats(Handler_ID: str = Depends(get_current_user), db = Depends(get_db)):
    """Retrieves the ticket statistics for tickets assigned to a handler"""
    user = await authorize_handler(Handler_ID, db)  
    start=time.perf_counter()
    pipeline = [
        {"$match": {"recipient_email": user.get("email")}},       # only this handler's tickets
        {"$group": {
            "_id": "$ticket_status",
            "count": {"$sum": 1}
        }}
    ]

    result = await db["Ticket_logs"].aggregate(pipeline).to_list(length=None)
    end =time.perf_counter()
    print(f"Aggregation query took {(end - start) * 1000:.2f}ms")
    stats = {doc["_id"]: doc["count"] for doc in result}
    stats["total_tickets"] = sum(stats.values())

    return {"stats": stats}
    