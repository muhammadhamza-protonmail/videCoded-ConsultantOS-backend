from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List
from database import get_db
import schemas, models
from api import dependencies
from services.websocket_manager import manager
from datetime import datetime

router = APIRouter(prefix="/messages", tags=["messages"])

@router.get("/history/{other_user_id}", response_model=List[schemas.MessageOut])
def get_chat_history(
    other_user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    """Fetch conversation history between the current user and another user."""
    messages = db.query(models.Message).filter(
        or_(
            and_(models.Message.sender_id == current_user.id, models.Message.receiver_id == other_user_id),
            and_(models.Message.sender_id == other_user_id, models.Message.receiver_id == current_user.id)
        )
    ).order_by(models.Message.created_at.asc()).all()
    
    # Mark messages as read if the current user is the receiver
    unread_messages = [m for m in messages if m.receiver_id == current_user.id and not m.is_read]
    if unread_messages:
        for m in unread_messages:
            m.is_read = True
        db.commit()
        
    return messages

@router.post("/", response_model=schemas.MessageOut)
async def send_message(
    payload: schemas.MessageCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(dependencies.get_current_active_user)
):
    """Send a message via REST API (fallback/alternative to WS)."""
    # Verify receiver exists
    receiver = db.query(models.User).filter(models.User.id == payload.receiver_id).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    db_message = models.Message(
        sender_id=current_user.id,
        receiver_id=payload.receiver_id,
        content=payload.content,
        is_read=False,
        created_at=datetime.utcnow()
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)

    # Convert to out schema dict for WebSocket
    msg_out = schemas.MessageOut.model_validate(db_message).model_dump()
    msg_out['created_at'] = msg_out['created_at'].isoformat()
    
    # Send via WebSocket to receiver if online
    await manager.send_personal_message(msg_out, payload.receiver_id)
    # Also send back to sender's other tabs if they have multiple open
    await manager.send_personal_message(msg_out, current_user.id)

    return db_message

@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time messaging."""
    # We authenticate the WS connection using the token passed in query string
    try:
        user = dependencies.get_current_user_ws(db, token)
        if not user:
            await websocket.close(code=1008)
            return
    except Exception:
        await websocket.close(code=1008)
        return

    await manager.connect(websocket, user.id)
    try:
        while True:
            data = await websocket.receive_text()
            # In a full implementation, the client could send messages directly via WS
            # For simplicity and to reuse our DB logic easily, clients will often 
            # POST to /messages and use WS just for listening.
            # But if we want to allow sending via WS:
            pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)
