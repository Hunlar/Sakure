# Sakure — Media Gateway API

A FastAPI service that connects an application to a media provider API that you are authorized to use. This repository is public and its source code can be shared by link.

## Current status — important

This repository contains a configurable API adapter, **not a completed Inat Box extractor and not a verified Inat Box API**.

Reviewing the supplied APK exposed media-related native symbols, but did not establish a verified provider API base URL, endpoint paths, authentication method, or playable stream URLs. The adapter cannot return real film, series, TV, or playback data until the rights holder/provider supplies official API documentation and credentials.

This project does not bypass DRM, certificate pinning, login, subscriptions, or application security. It forwards requests only to the upstream API configured by the operator.

## Included features

- Movies and movie categories
- Series, seasons, and episodes
- Live-TV categories and channels
- Playback metadata lookup
- Health endpoint and interactive OpenAPI docs
- Optional API key protection for clients
- Heroku-compatible Procfile

## API routes

| Method | Route | Purpose |
|---|---|---|
| GET | / | Service information |
| GET | /health | Health/configuration check |
| GET | /docs | Interactive API documentation |
| GET | /v1/movies?category=&page=1 | Movie list |
| GET | /v1/movie-categories | Movie categories |
| GET | /v1/series?category=&page=1 | Series list |
| GET | /v1/series/{series_id}/seasons | Seasons |
| GET | /v1/series/{series_id}/episodes?season= | Episodes |
| GET | /v1/tv/categories | TV categories |
| GET | /v1/tv/channels?category=&page=1 | TV channels |
| GET | /v1/playback/{movie-or-episode-or-channel}/{content_id} | Authorized playback metadata |

## Deploy to Heroku

1. Create a Heroku app and connect this GitHub repository.
2. Select the main branch for deployment.
3. In Settings → Config Vars, add values supplied by the provider:
   - UPSTREAM_BASE_URL
   - UPSTREAM_API_KEY (only if the provider uses one)
4. Set API_ACCESS_KEY to a long random secret if you want to restrict API use to your own bot/app. Keep it in Heroku Config Vars, never in this public repository.
5. Deploy the branch. Heroku starts the web process from Procfile.
6. Test https://YOUR-APP.herokuapp.com/health and open /docs.

## Environment variables

See the .env.example file. Endpoint path variables must match the provider's official documentation; defaults are examples, not confirmed provider routes.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill .env with provider-issued settings.
set -a
source .env
set +a
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://127.0.0.1:8000/docs.

## Security

- Never commit provider API keys, passwords, cookies, or tokens.
- Keep upstream credentials in Heroku Config Vars or another secret manager.
- If API_ACCESS_KEY is set, clients must send it as X-API-Key or as a Bearer token.
- Do not publish private stream URLs or account credentials in client-side code.

## License

No license has been granted in this repository yet. All rights and permissions remain with their respective owners.
