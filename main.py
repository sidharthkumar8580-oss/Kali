import os
import uuid
from typing import Optional
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(title="Ankit Kryptex Video AI", version="0.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
GPU_WORKER_URL = os.getenv("GPU_WORKER_URL", "").rstrip("/")
MAX_VIDEO_SECONDS = int(os.getenv("MAX_VIDEO_SECONDS", "15"))

class VideoRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    mode: str = Field(pattern="^(text|image)$")
    image_url: Optional[str] = None
    duration: int = Field(default=15, ge=1, le=15)
    aspect_ratio: str = Field(default="9:16", pattern="^(9:16|16:9|1:1)$")

@app.get("/")
async def home():
    return FileResponse("static/index.html")

@app.get("/health")
async def health():
    return {"status": "ok", "app": "ankit-kryptex-video-ai"}

@app.get("/api/engine")
async def engine_status():
    return {
        "engine": "self-hosted-worker-bridge",
        "ready": bool(GPU_WORKER_URL),
        "worker_configured": bool(GPU_WORKER_URL),
        "max_duration_seconds": MAX_VIDEO_SECONDS,
        "note": "Connect your own GPU worker running an open-source video model to enable generation."
    }

@app.post("/api/jobs")
async def create_job(request: VideoRequest):
    if request.duration > MAX_VIDEO_SECONDS:
        raise HTTPException(status_code=400, detail="Requested duration exceeds configured limit.")
    if request.mode == "image" and not request.image_url:
        raise HTTPException(status_code=400, detail="Image-to-video requires an image URL.")
    if not GPU_WORKER_URL:
        raise HTTPException(
            status_code=503,
            detail="Video engine is not connected yet. Render Free has no GPU; configure a compatible self-hosted GPU worker first."
        )
    payload = request.model_dump()
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(f"{GPU_WORKER_URL}/api/jobs", json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"GPU worker request failed: {type(exc).__name__}")

@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    if not GPU_WORKER_URL:
        raise HTTPException(status_code=503, detail="GPU worker is not configured.")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(f"{GPU_WORKER_URL}/api/jobs/{job_id}")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"GPU worker request failed: {type(exc).__name__}")
