from __future__ import annotations

import os
import secrets
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from starlette.responses import JSONResponse

app = FastAPI(
    title="Sakure Media Gateway API",
    version="1.0.0",
    description="Adapter for a media provider API that the operator is authorized to use.",
)

UPSTREAM_BASE_URL = os.getenv("UPSTREAM_BASE_URL", "").rstrip("/")
UPSTREAM_API_KEY = os.getenv("UPSTREAM_API_KEY", "")
API_ACCESS_KEY = os.getenv("API_ACCESS_KEY", "")
TIMEOUT = float(os.getenv("UPSTREAM_TIMEOUT", "20"))


@app.middleware("http")
async def protect_api(request: Request, call_next):
    if request.url.path.startswith("/v1/") and API_ACCESS_KEY:
        supplied = request.headers.get("x-api-key", "")
        authorization = request.headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            supplied = authorization[7:].strip()
        if not secrets.compare_digest(supplied, API_ACCESS_KEY):
            return JSONResponse(
                status_code=401,
                content={"detail": "A valid API key is required."},
                headers={"WWW-Authenticate": "Bearer"},
            )
    return await call_next(request)


def configured_path(variable: str, default: str) -> str:
    return os.getenv(variable, default).strip("/")


async def upstream_get(path: str, params: dict[str, Any] | None = None) -> Any:
    if not UPSTREAM_BASE_URL:
        raise HTTPException(
            status_code=503,
            detail="Provider API is not configured. Set UPSTREAM_BASE_URL in the hosting environment.",
        )
    headers = {"Accept": "application/json"}
    if UPSTREAM_API_KEY:
        headers["Authorization"] = f"Bearer {UPSTREAM_API_KEY}"
    url = f"{UPSTREAM_BASE_URL}/{path.lstrip('/')}"
    clean_params = {key: value for key, value in (params or {}).items() if value is not None}
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False) as client:
            response = await client.get(url, params=clean_params, headers=headers)
            response.raise_for_status()
            if "json" not in response.headers.get("content-type", "").lower():
                raise HTTPException(502, "Provider returned a non-JSON response.")
            return response.json()
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"Provider API returned HTTP {exc.response.status_code}.") from exc
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        raise HTTPException(502, "Could not reach the provider API.") from exc


@app.get("/")
async def index():
    return {
        "service": "Sakure Media Gateway API",
        "status": "online",
        "docs": "/docs",
        "health": "/health",
        "provider_configured": bool(UPSTREAM_BASE_URL),
    }


@app.get("/health")
async def health():
    return {"ok": True, "provider_configured": bool(UPSTREAM_BASE_URL)}


@app.get("/v1/movies")
async def movies(category: str | None = None, page: int = Query(1, ge=1)):
    return await upstream_get(configured_path("UPSTREAM_MOVIES_PATH", "movies"), {"category": category, "page": page})


@app.get("/v1/movie-categories")
async def movie_categories():
    return await upstream_get(configured_path("UPSTREAM_MOVIE_CATEGORIES_PATH", "movie-categories"))


@app.get("/v1/series")
async def series(category: str | None = None, page: int = Query(1, ge=1)):
    return await upstream_get(configured_path("UPSTREAM_SERIES_PATH", "series"), {"category": category, "page": page})


@app.get("/v1/series/{series_id}/seasons")
async def seasons(series_id: str):
    safe_id = quote(series_id, safe="")
    base = configured_path("UPSTREAM_SEASONS_PATH", "series")
    return await upstream_get(f"{base}/{safe_id}/seasons")


@app.get("/v1/series/{series_id}/episodes")
async def episodes(series_id: str, season: str | None = None):
    safe_id = quote(series_id, safe="")
    base = configured_path("UPSTREAM_EPISODES_PATH", "series")
    return await upstream_get(f"{base}/{safe_id}/episodes", {"season": season})


@app.get("/v1/tv/categories")
async def tv_categories():
    return await upstream_get(configured_path("UPSTREAM_TV_CATEGORIES_PATH", "tv/categories"))


@app.get("/v1/tv/channels")
async def tv_channels(category: str | None = None, page: int = Query(1, ge=1)):
    return await upstream_get(configured_path("UPSTREAM_TV_CHANNELS_PATH", "tv/channels"), {"category": category, "page": page})


@app.get("/v1/playback/{content_type}/{content_id}")
async def playback(content_type: str, content_id: str):
    if content_type not in {"movie", "episode", "channel"}:
        raise HTTPException(400, "content_type must be movie, episode, or channel.")
    safe_id = quote(content_id, safe="")
    base = configured_path("UPSTREAM_PLAYBACK_PATH", "playback")
    return await upstream_get(f"{base}/{content_type}/{safe_id}")
