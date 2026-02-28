from fastapi import Header, WebSocket
from fastapi.params import Depends
from auth.authentication import authenticate_user, is_token_blacklisted
from schemas import (
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
)
from utils import decode_jwt, get_db


async def get_current_user(Authorization: str = Header(...), db=Depends(get_db)):
    """
    Extract Bearer token, check blacklist, and decode it
    """
    if not Authorization.startswith("Bearer "):
        raise AuthenticationError("Invalid authorization header")

    token = Authorization.split(" ", 1)[1]

    if await is_token_blacklisted(token, db):
        raise AuthenticationError("Session Token has been revoked")

    user_id = decode_jwt(token)
    return user_id


def _extract_ws_token(websocket: WebSocket) -> str:
    """
    Extract JWT token for WebSocket connections from multiple browser‑compatible locations:
    1) Authorization header:      Authorization: Bearer <token>
    2) Query param:               ?token=<token>
    3) Sec-WebSocket-Protocol:    either "Bearer <token>" or raw "<token>"
    """
    # 1) Standard Authorization header (kept for backwards compatibility)
    auth_header = websocket.headers.get("Authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() == "bearer" and token:
            return token

    # 2) Token via query parameter (e.g. ws://.../ws/ask_question_with_streaming?token=...)
    token = websocket.query_params.get("token")
    if token:
        return token

    # 3) Token via Sec-WebSocket-Protocol
    #    Common patterns:
    #      - "Bearer <token>"
    #      - "<token>"
    subprotocol_header = websocket.headers.get("sec-websocket-protocol")
    if subprotocol_header:
        # Can be a comma‑separated list. Take the first valid token we can parse.
        for raw_proto in subprotocol_header.split(","):
            proto = raw_proto.strip()
            if not proto:
                continue

            # "Bearer <token>"
            if proto.lower().startswith("bearer "):
                bearer_token = proto.split(" ", 1)[1].strip()
                if bearer_token:
                    return bearer_token

            # Fallback: treat the entire subprotocol value as the token
            return proto

    # If we reach here, no auth mechanism was provided
    raise AuthenticationError("Authentication token missing")


async def get_current_user_for_ws(websocket: WebSocket):
    """
    Resolve the current WebSocket user using any of:
    - Authorization: Bearer <token> header
    - ?token=<token> query parameter
    - Sec-WebSocket-Protocol header carrying the token
    """
    token = _extract_ws_token(websocket)

    # Access the shared DB instance from FastAPI app state
    db = websocket.app.state.db

    if await is_token_blacklisted(token, db):
        raise AuthenticationError("Session Token has been revoked")

    employee_id = decode_jwt(token)
    return employee_id, db

async def authorize_handler(handler_id, db):
    user_info = await authenticate_user(handler_id, db)

    if not user_info.get("isHandler"):
        raise AuthorizationError("User is not authorized as handler")

    return user_info

async def authorize_admin(admin_id, db):
    user_info = await authenticate_user(admin_id, db)

    if not user_info:
        raise NotFoundError("User not found")

    if not user_info.get("isSuperUser", False):
        raise AuthorizationError("Access denied")

    return user_info
