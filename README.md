# Ankit Kryptex Video AI

A self-hosted video-generation platform scaffold. The web app and API are owned by this repository; actual video inference runs in a separate GPU worker.

## Current status
- FastAPI backend and responsive web UI
- Text-to-video and image-to-video request interface
- Job/status API and health endpoint
- Honest readiness checks: generation stays disabled until a compatible GPU worker is configured
- No paid video-generation API is called

## Important hardware note
Render Free web services do not provide the GPU memory or compute needed to run modern video diffusion models. This repository does not pretend otherwise and does not return fake videos. A self-hosted GPU worker running an open-source model must be connected before real generation can start. Free GPU availability is not guaranteed.

## Run
`pip install -r requirements.txt`
`uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment
- `GPU_WORKER_URL`: URL of the user's own compatible GPU worker. Leave unset to keep generation safely disabled.
- `MAX_VIDEO_SECONDS`: maximum requested duration (default 15).

## API
- `GET /health`
- `GET /api/engine`
- `POST /api/jobs` (requires configured GPU worker)
- `GET /api/jobs/{job_id}`

Do not put secrets in frontend code or commit them to Git.
