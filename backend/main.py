from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

app=FastAPI(title="Refaccionaria Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self)->None:
        self.active_connections:list[WebSocket]=[]

    async def connect(self, websocket: WebSocket)->None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket)->None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast_json(self, message: dict)->None:
        for connection in list(self.active_connections):
            await connection.send_json(message)


audio_manager=ConnectionManager()
alerts_manager=ConnectionManager()


@app.get("/health")
async def health_check()->dict:
    return {"status": "ok", "module": "backend-ws-base"}


@app.websocket("/ws/voz")
async def websocket_voz(websocket: WebSocket)->None:
    await audio_manager.connect(websocket)
    try:
        while True:
            message=await websocket.receive()
            if message["type"]=="websocket.disconnect":
                break
            if "bytes" in message and message["bytes"] is not None:
                await websocket.send_json({
                    "event": "audio_chunk_received",
                    "bytes": len(message["bytes"]),
                })
            elif "text" in message and message["text"] is not None:
                await websocket.send_json({
                    "event": "control_ack",
                    "payload": message["text"],
                })
    except WebSocketDisconnect:
        audio_manager.disconnect(websocket)


@app.websocket("/ws/alertas")
async def websocket_alertas(websocket: WebSocket)->None:
    await alerts_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await alerts_manager.broadcast_json({
                "event": "alert_broadcast",
                "data": data,
            })
    except WebSocketDisconnect:
        alerts_manager.disconnect(websocket)