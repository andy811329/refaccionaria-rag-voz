import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.voz.stt_whisper import procesar_audio_bytes
from backend.voz.tts_edge import sintetizar_respuesta

app=FastAPI(title="Refaccionaria Backend")
#creamos la instancia de la aplicación
app.add_middleware( #registramos el middleware en la aplicación
    CORSMiddleware,
    allow_origins=["*"], #permitir peticiones desde cualquier origen durante el desarrollo
    allow_credentials=True, #permitimos las credenciales
    allow_methods=["*"],
    allow_headers=["*"],
)

#clase que administra clientes
class GestorConexiones:  
    def __init__(self)->None: 
        self.conexiones_activas:list[WebSocket]=[] #lista donde se guardan las conexiones activas

    async def conectar(self, websocket: WebSocket)->None: #método para aceptar y registrar clientes
        await websocket.accept() #aceptar la conexión
        self.conexiones_activas.append(websocket) #añadir el socket

    def desconectar(self, websocket: WebSocket)->None: #desconectar cuando se cierra
        if websocket in self.conexiones_activas:
            self.conexiones_activas.remove(websocket) #eliminar el socket de la lista

    async def broadcast_json(self, mensaje: dict)->None:
        for conexion in list(self.conexiones_activas): #recorre la lista para iterar
            await conexion.send_json(mensaje)


gestor_audio=GestorConexiones()
gestor_alertas=GestorConexiones()

async def _construir_respuesta_voz(texto_usuario: str)->str:
    #Punto de conexión futuro con consultar_rag(texto_usuario, filtros)
    if not texto_usuario:
        return "No logré escuchar bien.¿Puedes repetir qué refacción necesitas?"
    return f"Escuché: {texto_usuario}.Buscando opciones en el catálogo."

@app.get("/health") #comprobar el estado del servidor
async def verificar_estado()->dict:
    return {"estado": "ok", "modulo": "backend-ws-base"}


@app.websocket("/ws/voz")
async def websocket_voz(websocket: WebSocket)->None:
    await gestor_audio.conectar(websocket)
    try:
        while True: #mientras el cliente siga conectado el ciclo de escucha se mantiene
            mensaje=await websocket.receive()
            if mensaje["type"]=="websocket.disconnect":
                break
            if "bytes" in mensaje and mensaje["bytes"] is not None: #verificar si llego el bloque como audio
                audio_entrada = mensaje["bytes"]
                texto_transcrito = await asyncio.to_thread(
                    procesar_audio_bytes,
                    audio_entrada,
                )
                texto_respuesta = await _construir_respuesta_voz(texto_transcrito)
                audio_respuesta = await sintetizar_respuesta(texto_respuesta)
                
                await websocket.send_json({
                    "evento": "respuesta_voz",
                    "bytes_recibidos": len(audio_entrada),
                    "transcripcion": texto_transcrito,
                    "texto_respuesta": texto_respuesta,
                    "bytes_audio_respuesta": len(audio_respuesta),
                })

                if audio_respuesta:
                    await websocket.send_bytes(audio_respuesta)
                
            elif "text" in mensaje and mensaje["text"] is not None:
                texto_entrada = mensaje["text"].strip()
                texto_respuesta = await _construir_respuesta_voz(texto_entrada)
                audio_respuesta = await sintetizar_respuesta(texto_respuesta)

                await websocket.send_json({
                    "evento": "respuesta_texto_voz",
                    "datos": texto_entrada,
                    "texto_respuesta": texto_respuesta,
                    "bytes_audio_respuesta": len(audio_respuesta),
                })
                if audio_respuesta:
                    await websocket.send_bytes(audio_respuesta)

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