from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from app.utils.time import utcnow_iso

router = APIRouter(tags=["streams"])


@router.websocket("/ws/activations/{activation_id}")
async def activation_stream(websocket: WebSocket, activation_id: str):
    manager = websocket.app.state.activations
    ctx = manager.get(activation_id)
    if ctx is None:
        await websocket.close(code=4404, reason="Activation not found")
        return

    await websocket.accept()
    ctx.connected_clients += 1

    send_task = asyncio.create_task(_drain_queue_to_socket(websocket, ctx))
    receive_task = asyncio.create_task(_receive_heartbeats(websocket, ctx))
    ping_task = asyncio.create_task(_send_pings(websocket))

    try:
        done, pending = await asyncio.wait(
            [send_task, receive_task, ping_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()
    except Exception:
        pass
    finally:
        ctx.connected_clients -= 1
        if websocket.client_state != WebSocketState.DISCONNECTED:
            try:
                await websocket.close()
            except Exception:
                pass


async def _drain_queue_to_socket(websocket: WebSocket, ctx) -> None:
    while True:
        event = await ctx.queue.get()
        if websocket.client_state != WebSocketState.CONNECTED:
            return
        try:
            await websocket.send_text(json.dumps(event, default=str))
        except (WebSocketDisconnect, RuntimeError):
            return


async def _receive_heartbeats(websocket: WebSocket, ctx) -> None:
    while True:
        try:
            text = await websocket.receive_text()
        except WebSocketDisconnect:
            return
        try:
            msg = json.loads(text)
        except json.JSONDecodeError:
            continue
        if msg.get("type") == "heartbeat":
            client_version = msg.get("local_version", 0)
            current_version = ctx.state.get("version", 0)
            if current_version - client_version > 10:
                try:
                    await websocket.send_text(json.dumps({
                        "type": "state_snapshot_recommended",
                    }))
                except (WebSocketDisconnect, RuntimeError):
                    return


async def _send_pings(websocket: WebSocket, interval_seconds: float = 15.0) -> None:
    while True:
        await asyncio.sleep(interval_seconds)
        if websocket.client_state != WebSocketState.CONNECTED:
            return
        try:
            await websocket.send_text(json.dumps({
                "type": "ping",
                "server_time": utcnow_iso(),
            }))
        except (WebSocketDisconnect, RuntimeError):
            return
