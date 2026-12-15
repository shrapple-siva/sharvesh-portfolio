# Sharvesh Sivakumar — Public Portfolio & Python REST API

A bold, expressive engineering portfolio powered by a zero-dependency Python REST API (`http.server` + SQLite + GitHub REST API sync).

## Run Locally

```bash
python -m app.server
```

Then visit `http://localhost:8000`.

## API Endpoints

- `GET /api/health` — API health check and available endpoints
- `GET /api/profile` — Profile, links, skills, and bio
- `GET /api/academics` — Verified Semester 1 & Semester 2 transcript metrics and courses
- `GET /api/skills` — Categorized technical skillset
- `GET /api/projects` — Curated + live-synced GitHub projects (`?category=...`)
- `GET /api/github` — Live public GitHub repositories for `shrapple-siva` (`?refresh=true`)
- `POST /api/contact` — Saves visitor messages into SQLite (`data/portfolio.db`)
- `GET /api/messages` & `POST /api/projects` — Admin-protected (`X-Admin-Key` header matching `PORTFOLIO_ADMIN_KEY` env var)

## Importing ChatGPT Projects

Because ChatGPT conversation history is private, export your ChatGPT data (**Settings → Data controls → Export data**) and run:

```bash
python scripts/import_chatgpt_export.py path/to/conversations.json
```

## Public Deployment

Included configs support one-click deployment on **Railway** (`railway.toml` + `Dockerfile`) or **Render** (`render.yaml`).
Set optional environment variables on your host:
- `GITHUB_TOKEN` (optional, raises GitHub API rate limits)
- `PORTFOLIO_ADMIN_KEY` (recommended in production to protect `POST /api/projects` and `GET /api/messages`)
