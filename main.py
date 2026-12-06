import os
import uuid
import httpx
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, HttpUrl

app = FastAPI(title="Ankit Kryptex Video AI", version="0.2.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
GPU_WORKER_URL = os.getenv("GPU_WORKER_URL", "").rstrip("/")
MAX_VIDEO_SECONDS = max(1, min(15, int(os.getenv("MAX_VIDEO_SECONDS", "15"))))
WORKER_TIMEOUT = float(os.getenv("WORKER_TIMEOUT_SECONDS", "60"))

class VideoRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    mode: str = Field(pattern="^(text|image)$")
    image_url: Optional[HttpUrl] = None
    duration: int = Field(default=15, ge=1, le=15)
    aspect_ratio: str = Field(default="9:16", pattern="^(9:16|16:9|1:1)$")

@app.get("/")
async def home():
    return FileResponse("static/index.html")

@app.get("/health")
async def health():
    return {"status": "ok", "app": "ankit-kryptex-video-ai", "version": "0.2.0"}

@app.get("/api/engine")
async def engine_status():
    worker_ok = False
    worker_message = "No GPU worker is configured. The website is online, but video generation is not active."
    if GPU_WORKER_URL:
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.get(f"{GPU_WORKER_URL}/health")
                response.raise_for_status()
                worker_ok = True
                worker_message = "Your connected GPU worker is responding."
        except httpx.HTTPError:
            worker_message = "GPU worker URL is configured, but its health check failed."
    return {
        "engine": "self-hosted-worker-bridge",
        "ready": worker_ok,
        "worker_configured": bool(GPU_WORKER_URL),
        "max_duration_seconds": MAX_VIDEO_SECONDS,
        "note": worker_message,
        "supported_modes": ["text", "image"],
        "supported_aspect_ratios": ["9:16", "16:9", "1:1"]
    }

@app.post("/api/jobs")
async def create_job(request: VideoRequest):
    if request.duration > MAX_VIDEO_SECONDS:
        raise HTTPException(status_code=400, detail=f"Maximum duration is {MAX_VIDEO_SECONDS} seconds.")
    if request.mode == "image" and not request.image_url:
        raise HTTPException(status_code=400, detail="Image-to-video requires a valid image URL.")
    if not GPU_WORKER_URL:
        raise HTTPException(status_code=503, detail="The website is ready, but no GPU video engine is connected. Real generation cannot run on Render Free alone.")
    payload = request.model_dump(mode="json")
    try:
        async with httpx.AsyncClient(timeout=WORKER_TIMEOUT) as client:
            response = await client.post(f"{GPU_WORKER_URL}/api/jobs", json=payload)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not (data.get("id") or data.get("job_id")):
                raise HTTPException(status_code=502, detail="GPU worker returned an invalid job response.")
            data.setdefault("status", "queued")
            return data
    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="GPU worker timed out while accepting the job.")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"GPU worker rejected the request (HTTP {exc.response.status_code}).")
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="Could not communicate with the GPU worker.")

@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    if not GPU_WORKER_URL:
        raise HTTPException(status_code=503, detail="GPU worker is not configured.")
    if len(job_id) > 128 or not job_id.strip():
        raise HTTPException(status_code=400, detail="Invalid job ID.")
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.get(f"{GPU_WORKER_URL}/api/jobs/{job_id}")
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="GPU worker status check timed out.")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"GPU worker status check failed (HTTP {exc.response.status_code}).")
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="Could not retrieve job status.")
