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

class GestorConexiones:
    def __init__(self)->None:
        self.conexiones_activas:list[WebSocket]=[]

    async def conectar(self, websocket: WebSocket)->None:
        await websocket.accept()
        self.conexiones_activas.append(websocket)

    def desconectar(self, websocket: WebSocket)->None:
        if websocket in self.conexiones_activas:
            self.conexiones_activas.remove(websocket)

    async def broadcast_json(self, mensaje: dict)->None:
        for conexion in list(self.conexiones_activas):
            await conexion.send_json(mensaje)


gestor_audio=GestorConexiones()
gestor_alertas=GestorConexiones()


@app.get("/health")
async def verificar_estado()->dict:
    return {"estado": "ok", "modulo": "backend-ws-base"}


@app.websocket("/ws/voz")
async def websocket_voz(websocket: WebSocket)->None:
    await gestor_audio.conectar(websocket)
    try:
        while True:
            mensaje=await websocket.receive()
            if mensaje["type"]=="websocket.disconnect":
                break
            if "bytes" in mensaje and mensaje["bytes"] is not None:
                await websocket.send_json({
                    "event": "audio_chunk_recibido",
                    "bytes": len(mensaje["bytes"]),
                })
            elif "text" in mensaje and mensaje["text"] is not None:
                await websocket.send_json({
                    "evento": "control_confirmacion",
                    "datos": mensaje["text"],
                })
    except WebSocketDisconnect:
        gestor_audio.desconectar(websocket)


@app.websocket("/ws/alertas")
async def websocket_alertas(websocket: WebSocket)->None:
    await gestor_alertas.conectar(websocket)
    try:
        while True:
            datos=await websocket.receive_json()
            await gestor_alertas.broadcast_json({
                "evento":"alerta_broadcast",
                "datos":datos,
            })
    except WebSocketDisconnect:
        gestor_alertas.desconectar(websocket)