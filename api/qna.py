import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bson import ObjectId
from fastapi import APIRouter,File, UploadFile, Form, WebSocket,  status
import logfire
import time
from config.settings import RERANKER_THRESHOLD,security
from fastapi.params import Depends
from schemas import (
    IngestionResponse, Department, Role, AskQuestionRequest, SchemaResponse,
    ValidationError,NotFoundError,InternalServerError,APIException,StreamingGenerationError,AuthenticationError)
from typing import Optional
#from utils import redis_client
from utils import clear_chat_cache, parse_access_control, get_db, get_reranker, init_doc_ingestion_system
from auth.authorization import get_current_user
from source.backend_qna_rag_module.retriever import DocumentRetrievalPipeline
from auth.authentication import authenticate_user
from auth.authorization import authorize_handler,get_current_user_for_ws
from fastapi.websockets import WebSocketDisconnect, WebSocketState

http_router = APIRouter(dependencies=[Depends(security)])
ws_router = APIRouter()

@http_router.get("/api/get available departments and roles", response_model=SchemaResponse)
async def get_available_departments_and_roles():
    """Get available departments and roles schema"""
    logfire.info("Schema request received")
    departments = [dept.value for dept in Department]
    roles = [{"role": role.name, "level": role.value} for role in Role]
    
    logfire.info("Schema returned", num_departments=len(departments), num_roles=len(roles))
    return SchemaResponse(departments=departments, roles=roles)


@http_router.post("/api/ingest", response_model=IngestionResponse)
async def ingest_document(Handler_id=Depends(get_current_user),
                          db=Depends(get_db),
    ingestion_system=Depends(init_doc_ingestion_system),
    file: UploadFile = File(None),
    #upload_mode: UploadMode = UploadMode.SINGLE,
    description: Optional[str] = Form(None,max_length=1000),
    #is_public: bool = Form(False),
    departments: Department = Department.ALL,
    min_access_level: Role = Role.ALL,
    #specific_users: List[EmailStr] = Depends(parse_emails),
    
):
    """
    Handler endpoint to ingest documents into the knowledge base.

    Supports single PDF/TXT uploads or ZIP folders.
    Applies access control based on department, role, or specific users.

    Returns:
    - message: Ingestion summary
    - total_files: Number of files processed
    - total_chunks: Number of chunks created
    - files_processed: Successfully ingested files
    - failed_files: Files that failed (if any)
    """
    await authorize_handler(Handler_id,db) 
    with logfire.span("ingest_document", 
                     filename=file.filename if file else None):
                     #upload_mode=upload_mode.value):
                     #is_public=is_public
        logfire.info("Document ingestion request received", 
                    filename=file.filename if file else None)
                    #upload_mode=upload_mode.value)     
    try:
        
        # Read file content
        file_content = await file.read()
        
        # Parse access control
        access_control = parse_access_control(departments, min_access_level, specific_users=None)
        
        # Prepare additional metadata
        additional_metadata = {}
    
        if description:
            additional_metadata['description'] = description

        # Handle ZIP folder
        """if upload_mode == "folder" and file.filename.endswith('.zip'):
            
            files = ingestion_system.extract_files_from_zip(file_content)
            
            if not files:
                raise HTTPException(status_code=400, detail="No valid PDF or TXT files found in ZIP")

            result = ingestion_system.ingest_multiple_documents(
                files=files,
                access_control=access_control,
                additional_metadata=additional_metadata
            )

            logfire.info("ZIP ingestion completed",
                        total_files=result['total_files'],
                        successful=len(result['successful']),
                        total_chunks=result['total_chunks'])

            return IngestionResponse(
        
                message=f"Successfully processed {len(result['successful'])} / {result['total_files']} files",
                total_files=result['total_files'],
                total_chunks=result['total_chunks'],
                files_processed=result['successful'],
                failed_files=result['failed'] if result['failed'] else None
            )

        # Handle single file
        else:"""
            
        allowed_extensions = ['.pdf', '.txt']
        file_extension = os.path.splitext(file.filename)[1].lower()

        if file_extension not in allowed_extensions:
            raise ValidationError(
    f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
)

        result = ingestion_system.ingest_document(
    
            file_content=file_content,
            filename=file.filename,
            access_control=access_control,
            additional_metadata=additional_metadata
        )

        if not result.get("success"):
            logfire.error(
                "Document ingestion failed",
                filename=file.filename,
                error=result.get("error")
            )
            raise InternalServerError(
                result.get("error", "Document ingestion failed")
            )

        logfire.info(
            "Document successfully ingested",
            filename=file.filename,
            chunks_created=result["chunks_created"]
        )

        return IngestionResponse(
            message=f"Document '{file.filename}' ingested with {result['chunks_created']} chunks",
            files_processed=[file.filename]
        )

    except APIException:
        raise

    except Exception as e:
        logfire.error(
            "Unhandled error in /api/ingest",
            error=str(e),
            exc_info=True
        )
        raise InternalServerError("Unexpected error during document ingestion")

@http_router.get("/api/index-stats")
async def get_index_stats(ingestion_system=Depends(init_doc_ingestion_system)):
    """
    Retrieve vector index statistics.

    Returns:
    - total_vectors: Number of vectors in the index
    - dimension: Vector embedding dimension
    - index_fullness: Index capacity usage
    - namespaces: Namespace-level statistics
    """

    logfire.info("Index stats request received")
    
    try:
        stats = ingestion_system.index.describe_index_stats()
        logfire.info("Index stats retrieved",
                    total_vectors=stats.total_vector_count,
                    dimension=stats.dimension)
        return {
            "total_vectors": stats.total_vector_count,
            "dimension": stats.dimension,
            "index_fullness": stats.index_fullness,
            "namespaces": stats.namespaces
        }
    except APIException:
        raise

    except Exception as e:
        logfire.error("Error getting index stats", error=str(e), exc_info=True)
        raise InternalServerError("Failed to retrieve index statistics")

@http_router.post("/ask")
async def ask_question(
    request: AskQuestionRequest,
    db=Depends(get_db),
    reranker=Depends(get_reranker),
    Employee_ID=Depends(get_current_user)
):
    """
    Ask a question to the RAG system.

    Authenticates the user, retrieves relevant documents,
    and generates a response using the retrieval pipeline.

    Returns:
    - Answer: Final generated answer
    - documents_used: List of source documents
    """

    user = await authenticate_user(Employee_ID,db)
    with logfire.span("ask_question",
                     query_length=len(request.query),
                     Employee_ID=Employee_ID):
        logfire.info("Question received",
                    query_preview=request.query[:100] if len(request.query) > 100 else request.query,
                    Employee_ID=Employee_ID)
       
        logfire.info("User found", 
                    Employee_ID=Employee_ID,
                    department=user.get("department"))
        start=time.time()
        
        retriever = DocumentRetrievalPipeline(Employee_ID,reranker)
        
        reranker_threshold = RERANKER_THRESHOLD
        
        result,rewritten_query = retriever.answer_query(request.query, user, reranker_threshold=reranker_threshold)

        # Check if there is a direct answer (from memory or no docs found)
        if isinstance(result, dict) and "answer" in result:
            end=time.time()
            finish_time = end-start
            print("Total time taken", finish_time)
            logfire.info(
                "Direct answer returned",
                time_taken=finish_time
            )
            return {
                "answer": result["answer"],
            }

        
        try:
                final_answer = retriever.generate_response(rewritten_query, result)
        except Exception as e:
                raise InternalServerError("Internal Server Error")

        end = time.time()
        finish_time = end-start
        print("Total time taken", finish_time)
        logfire.info("Question answered",documents_used=list( {c.get("document_name") for c in result} ),
                time_taken=end - start)
        return {
            "answer": final_answer,
        }


async def ws_close_with_message(
    websocket: WebSocket,
    message: str,
    code: int,
):
    if websocket.application_state == WebSocketState.CONNECTED:
        await websocket.send_text(message)
        await websocket.close(code=code)


@ws_router.websocket("/ws/ask_question_with_streaming")
async def ask_question_with_streaming(websocket: WebSocket):
    """
    WebSocket endpoint for streaming RAG responses.
    Supports multiple questions per connection.
    JWT is expected in Authorization header:
    Authorization: Bearer <token>
    """

    await websocket.accept()
    try:
        employee_id, db = await get_current_user_for_ws(websocket)
        user= await authenticate_user(employee_id,db)
    except AuthenticationError as e:
        logfire.warning("WebSocket authentication failed", error=str(e))
        await ws_close_with_message(
            websocket,
            f"Authentication failed: {str(e)}",
            status.WS_1008_POLICY_VIOLATION,
        )
        return

    try:
        app = websocket.scope["app"]
        db = app.state.db
        reranker = app.state.reranker

        while True:
            try:
                data = await websocket.receive_json()
            except WebSocketDisconnect:
                logfire.info("Client disconnected")
                break


            if not isinstance(data, dict):
                await websocket.send_text("Invalid request format")
                continue

            #query = data.get("request.query")
            query = data.get("query")
            if not query or not query.strip():
                await websocket.send_text("Invalid request payload")
                continue

            start_time = time.time()
            logfire.info(
                "Question received",
                query=query[:100],
                employee_id=employee_id,
            )

            retriever = DocumentRetrievalPipeline(employee_id, reranker)
            reranker_threshold = RERANKER_THRESHOLD

            result, rewritten_query = retriever.answer_query(
                query,
                user,
                reranker_threshold=reranker_threshold,
            )
        
            if isinstance(result, dict) and "answer" in result:
                await websocket.send_text(result["answer"])
                continue  

            if not result:
                await websocket.send_text(
                    "Sorry! No relevant information found."
                )
                continue
           
            try:
                    async for token in retriever.generate_response_with_streaming(rewritten_query, result):
                        if token:
                            try:
                                await websocket.send_text(token) 
                            except WebSocketDisconnect:
                                logfire.info("Client disconnected during streaming")
                                return
                    

            except StreamingGenerationError:

                    logfire.warning("Streaming failed",employee_id=employee_id,)

                    await websocket.send_json({
                        "type": "error",
                        "message": "Failed to generate response",
                    })
                    continue

            end_time = time.time()
            logfire.info("Question answered",documents_used=list( {c.get("document_name") for c in result} ),
                time_taken=end_time - start_time,)

    except Exception as e:
        logfire.error(
            "Unexpected WebSocket error",
            error=str(e),
            exc_info=True,
        )
        await ws_close_with_message(
            websocket,
            "Unexpected server error occurred",
            1011,
        )

@http_router.post("/clear_cache")
async def clear_cache(
    db=Depends(get_db),
    Employee_ID=Depends(get_current_user)
):  
    """Clear chat history for the authenticated user."""
    await authenticate_user(Employee_ID,db)
    logfire.info("User found", 
                    Employee_ID=Employee_ID,)
    session_id = Employee_ID
    await clear_chat_cache(session_id)
    logfire.info("Chat history cleared", Employee_ID=Employee_ID)
    return {"message": "Chat history cleared"}