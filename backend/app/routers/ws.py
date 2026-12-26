from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger

router = APIRouter(tags=["websocket"])
logger = get_logger(__name__)


@router.websocket("/ws")
async def match_websocket(
    websocket: WebSocket,
    matchId: str = Query(default="demo"),
    since: int = Query(default=0, ge=0),
) -> None:
    """
    Realtime match stream with race-condition-free replay.
    Connect with: /ws?matchId=demo&since=25
    """
    app = websocket.app
    db = app.state.db
    hub = app.state.hub

    match = await db.get_match(matchId)
    if not match:
        await websocket.close(code=4404, reason=f"Match '{matchId}' not found")
        return

    session = await hub.connect_and_replay(
        websocket=websocket,
        match_id=matchId,
        since_seq=since,
        db=db,
    )
    try:
        while True:
            # Keep connection open; handle simple client ping frames
            msg = await websocket.receive_text()
            if msg.strip().lower() == "ping":
                await session.queue.put({"type": "pong", "match_id": matchId})
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug(f"WebSocket closed for match {matchId}: {exc}")
    finally:
        await hub.disconnect(session)
