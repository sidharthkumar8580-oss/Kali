# Ankit Kryptex Video AI

A self-hosted video-generation web application. The website, UI, API bridge and browser-side history are maintained in this repository.

## Implemented
- Responsive mobile-first studio UI
- Text-to-video and image-to-video request forms
- Duration choices up to 15 seconds and 9:16 / 16:9 / 1:1 ratios
- Backend validation and health/engine endpoints
- GPU worker health check, job submission and status polling bridge
- Video preview and open/download link when the worker returns a result URL
- Local browser history with remove and clear controls
- No paid video-generation API is called

## Important: actual model/inference is not installed here
Render Free web services do not provide a suitable GPU for modern video diffusion models. This project intentionally does not fake a generated video. Until a compatible GPU worker is connected, the UI reports that the engine is unavailable and generation remains disabled. Free GPU availability is not guaranteed. Training a competitive video model from scratch is far beyond a phone/Render-Free setup.

## Worker contract
Set the Render environment variable `GPU_WORKER_URL` to the base URL of a worker you own. It must implement:
- `GET /health` returning HTTP 200
- `POST /api/jobs` accepting JSON: `prompt`, `mode` (text or image), optional `image_url`, `duration` (1-15), and `aspect_ratio`
- The submit response must include `id` or `job_id` and may include `status`
- `GET /api/jobs/{id}` returning `status` and, when complete, `video_url` (or `output_url` / `result_url`)

The worker must enforce its own resource limits and return a publicly reachable video URL for browser playback/download.

## Deploy on Render
Build: `pip install -r requirements.txt`
Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
Environment:
- `GPU_WORKER_URL`: your own compatible worker URL; unset means generation is safely disabled.
- `MAX_VIDEO_SECONDS`: maximum duration, default 15 (the app caps this at 15).
- `WORKER_TIMEOUT_SECONDS`: submission timeout, default 60.

## Local run
`pip install -r requirements.txt`
`uvicorn main:app --host 0.0.0.0 --port 8000`
