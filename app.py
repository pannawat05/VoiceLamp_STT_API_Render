import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Header, HTTPException
from faster_whisper import WhisperModel

MODEL_SIZE = os.getenv("MODEL_SIZE", "small")
LANGUAGE = os.getenv("LANGUAGE", "th")
MAX_AUDIO_BYTES = int(os.getenv("MAX_AUDIO_BYTES", "2097152"))
API_TOKEN = os.getenv("API_TOKEN", "")
CPU_THREADS = int(os.getenv("CPU_THREADS", "4"))

if len(API_TOKEN) < 12:
    raise RuntimeError("Set API_TOKEN to a secret value of at least 12 characters")

model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    model = WhisperModel(
        MODEL_SIZE, device="cpu", compute_type="int8",
        cpu_threads=CPU_THREADS
    )
    yield
    model = None

app = FastAPI(title="VoiceLamp Whisper API", version="1.1.0", lifespan=lifespan)

@app.get("/")
def root():
    return {"status": "online", "service": "VoiceLamp Whisper API",
            "model": MODEL_SIZE, "device": "cpu"}

@app.get("/health")
def health():
    return {"status": "healthy" if model is not None else "loading",
            "model": MODEL_SIZE, "device": "cpu"}

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...),
                     x_api_key: str = Header(default="")):
    if x_api_key != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if file.content_type not in (
        "audio/wav", "audio/x-wav", "application/octet-stream"
    ):
        raise HTTPException(status_code=415, detail="Upload a WAV audio file")

    audio_data = await file.read(MAX_AUDIO_BYTES + 1)
    if not audio_data:
        raise HTTPException(status_code=400, detail="Empty audio file")
    if len(audio_data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio file too large")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(audio_data)
            temp_path = tmp.name
        segments, info = model.transcribe(
            temp_path, language=LANGUAGE, beam_size=3,
            vad_filter=False, condition_on_previous_text=False
        )
        transcript = "".join(segment.text for segment in segments).strip()
        return {"success": True, "text": transcript,
                "language": info.language, "duration": info.duration,
                "model": MODEL_SIZE}
    except Exception:
        raise HTTPException(status_code=500, detail="Transcription failed")
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        await file.close()
