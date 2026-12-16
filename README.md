# Support Triage Dashboard

An AI-assisted customer support analytics dashboard for multilingual support teams. It combines deterministic message triage and business-hours SLA tracking with optional, human-reviewed AI reply drafting.

> This repository is an independent portfolio project. The demo dataset contains synthetic messages only.

## Features

- **Multilingual message intake** for Persian, English, and common Finglish expressions.
- **Intent classification** into `delivery`, `payment`, `refund`, `product_quality`, `account`, and `other`, using deterministic keyword and pattern rules.
- **Duplicate detection** based on normalized customer/message content.
- **Order reference extraction** from structured fields and message text, including Persian and Arabic-Indic digits.
- **Business-hours SLA calculations** with Tehran time, configured working days, working hours, and the 1405 holiday calendar.
- **Live attention queue** that ranks unresolved high-severity messages by remaining business minutes.
- **Optional reply drafting** through an OpenAI-compatible endpoint, with conservative approved-sentence validation and manual review.
- **CSV upload, analytics, and CLI** for dashboard and batch workflows.
- **Docker Compose** setup for the frontend and backend.

## Screenshots

Screenshots will be added after a verified local run. No mock or unverified UI images are presented as application screenshots.

## Architecture

```mermaid
flowchart TD
    A[CSV export] --> B[FastAPI ingestion]
    B --> C[Normalization and validation]
    C --> D[Duplicate detection]
    C --> E[Order reference extraction]
    C --> F[Rule-based classification]
    C --> G[Business-hours SLA engine]
    D --> H[Analysis response]
    E --> H
    F --> H
    G --> H
    H --> I[React dashboard]
    I --> J[Attention queue and analytics]
    I -->|Explicit user action| K[Draft API]
    K --> L[Optional OpenAI-compatible LLM]
    L --> M[Draft validation]
    M --> N[Editable draft for human approval]
```

### Components

- `frontend/`: React, TypeScript, and Vite application. Nginx serves the production build and proxies `/api/` requests to FastAPI.
- `backend/`: FastAPI endpoints, CSV analysis pipeline, SLA calculations, reply-draft safeguards, and command-line interface.
- `data/`: synthetic demo CSV only. Replace it with your own export when running locally.
- `docker-compose.yml`: local multi-container orchestration.

## Tech Stack

| Area | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, CSS |
| Backend | Python, FastAPI, Pandas |
| Validation and tests | Pydantic, Pytest, Vitest, Testing Library |
| AI integration | OpenAI-compatible HTTP API (optional) |
| Runtime | Docker, Docker Compose, Nginx |

## Getting Started

### Prerequisites

- Docker Engine
- Docker Compose v2

### Run the application

```bash
git clone https://github.com/faanid/support-triage-dashboard.git
cd support-triage-dashboard
docker compose up --build
```

Open [http://localhost:5173](http://localhost:5173).

Upload `data/sample_messages.csv` from the dashboard to explore the demo.

### Configure reply drafting

Copy `.env.example` to `.env` and set the provider details:

```dotenv
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=
```

The application can analyze messages without an LLM provider. Reply drafting is optional and is only requested when a user explicitly clicks the draft action. If the provider is unavailable or a draft fails validation, the API returns a blocked response rather than displaying an unverified draft.

Do not commit `.env` or real customer exports.

## CLI

The backend CLI supports batch analysis:

```bash
docker compose run --rm backend python -m app.cli analyze \
  --input /data/sample_messages.csv \
  --output /data/sample-report.json \
  --now 2026-12-14T10:30:00Z
```

The output is written to the mounted `data/` directory.

## API

- `GET /api/health` — backend health check.
- `POST /api/analyze` — upload and analyze a CSV export.
- `POST /api/countdown` — calculate live business-minute countdowns.
- `POST /api/draft` — request a guarded reply draft for a selected message.

## Testing

Backend tests:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

Frontend tests and production build:

```bash
cd frontend
npm ci
npm test
npm run build
```

## Limitations

- Classification is deterministic and rule-based; it is not a trained classifier. Unseen phrasing may be assigned to `other` or another imperfect category.
- The holiday calendar currently contains the specified Solar Hijri year 1405 dates. It must be updated for other calendar years.
- The demo CSV is synthetic and is not representative of a production support dataset.
- Reply drafting requires an externally configured OpenAI-compatible provider. Provider availability, rate limits, and output quality depend on that service.
- Draft validation restricts output to a small approved sentence set. This favors safety over personalization and may block otherwise useful drafts.
- Human review remains mandatory. The application does not send replies to customers.
- Production authentication, authorization, persistent storage, observability, and deployment hardening are outside the current scope.
- Docker Compose startup and all test suites should be verified in the target environment before production use.

## License

No license has been added yet. Unless a license is explicitly added, standard copyright restrictions apply to reuse.
