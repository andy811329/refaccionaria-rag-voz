import os
import tempfile

from faster_whisper import WhisperModel

MODELO_WHISPER_PREDETERMINADO="small" #definimos el tamaño del modelo
PROMPT_AUTOMOTRIZ=(
    "Refaccionaria automotriz en México: balatas, discos, amortiguadores, "
    "bieletas, terminales, bujías, filtros, bomba de agua, radiador, sensor, "
    "Nissan, Versa, Chevrolet, Aveo, Volkswagen, Jetta, Toyota, Honda, Ford."
)

_modelo_whisper:WhisperModel|None=None #variable para guardar el modelo 


def cargar_modelo_whisper( #cargmos el modelo solo una vez
    tamano_modelo: str=MODELO_WHISPER_PREDETERMINADO, #tamaño del modelo
    dispositivo: str="cpu", 
    tipo_computo: str="int8" #parámetro de precisión, por defecto
) -> WhisperModel: 
    global _modelo_whisper
    if _modelo_whisper is None: #revisar si el modelo aún no se ha cargado en memoria
        _modelo_whisper=WhisperModel( 
            tamano_modelo, #pasa el tamaño
            device=dispositivo, #pasa el dispostivo
            compute_type=tipo_computo, #pasa el tipo de computo siempre int8
        )
    return _modelo_whisper #devuelve el modelo


def procesar_audio_entrada(ruta_audio: str) -> str: #funcion para transcribir un archivo de audio y devolver texto
    modelo=cargar_modelo_whisper() #obtener el modelo Whisper
    segmentos, _=modelo.transcribe( #se realiza la transcripción y separa los segmentos de texto
        ruta_audio, #pasa la ruta del audio a transcribir
        language="es", #lenguaje español
        initial_prompt=PROMPT_AUTOMOTRIZ, #usa el lenguaje que definimos
    )
    texto_transcrito=" ".join(segmento.text.strip() for segmento in segmentos).strip() #unir todos los segmentos en una sola frase
    return texto_transcrito #retornar el texto transcrito

def procesar_audio_bytes(audio_bytes: bytes, suffix: str = ".wav") -> str:
    if not audio_bytes:
        return ""

    ruta_temporal = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as archivo_temp:
            archivo_temp.write(audio_bytes)
            ruta_temporal = archivo_temp.name

        return procesar_audio_entrada(ruta_temporal)
    finally:
        if ruta_temporal and os.path.exists(ruta_temporal):
            os.remove(ruta_temporal)