import edge_tts

VOZ_PREDETERMINADA="es-MX-DaliaNeural" #voz neutral para México

async def sintetizar_respuesta( #funcion para generar audio a partir de texto
    texto_respuesta: str, #texto que se convertira en voz
    voz: str=VOZ_PREDETERMINADA, #asignamos la voz que vamos a usar
) -> bytes: #devuelve los bytes del audio 
    if not texto_respuesta or not texto_respuesta.strip(): #comprobar que no este vacio o con espacios
        return b"" 

    comunicador=edge_tts.Communicate(text=texto_respuesta.strip(), voice=voz)
    audio_bytes=bytearray() 

    async for chunk in comunicador.stream():
        if chunk.get("type") == "audio" and chunk.get("data"): #filtrar fragmentos que no contengan audios no vacios
            audio_bytes.extend(chunk["data"]) #agregamos los bytes al acu,ulador

    return bytes(audio_bytes)