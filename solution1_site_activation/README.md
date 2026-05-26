# Site Activation Accelerator — Phase 1

Agentic prototype that demonstrates AI-driven clinical trial site selection and activation. Phase 1 establishes the full-stack skeleton with mock LLM mode running end-to-end.

## Prerequisites

- Python 3.11+
- Node 20+
- [pnpm](https://pnpm.io) (install via `npm install -g pnpm`)
- [uv](https://docs.astral.sh/uv/) (install via `curl -LsSf https://astral.sh/uv/install.sh | sh`)

## Backend setup

```bash
cd backend
uv sync
cp .env.example .env
```

Generate synthetic site data (deterministic — safe to re-run):

```bash
python scripts/generate_synthetic_data.py
```

# Backend Setup Guide (NOTE: Its One Time Activity)

## 1. Create Conda Environment 

```bash
conda create -n sa_prototype_env python=3.11
```
---

## 2. Activate Environment

```bash
conda activate sa_prototype_env
```

---

## 3. Install Dependencies

```bash
pip install fastapi uvicorn pydantic-settings pyyaml langgraph langchain langchain-openai
```

---

## 4. Run FastAPI Application

```bash
uvicorn app.main:app --port 8001 --reload
```

---

## 5. Open Application

API Server:

```text
http://127.0.0.1:8001
```

Swagger UI:

```text
http://127.0.0.1:8001/docs
```

Start the backend (default port 8001):

```bash
uvicorn app.main:app --port 8001 --reload
```

The server starts in mock mode by default. No Azure credentials needed.

Verify it's running:

```bash
curl http://localhost:8001/health
# → {"status":"ok","llm_mode":"mock"}
```

## Frontend setup

In a separate terminal:

```bash
cd frontend
pnpm install
pnpm dev
```

Open [http://localhost:5173](http://localhost:5173).

## Using the app

1. Click **Load demo protocol** to pre-fill the protocol synopsis.
2. Confirm the target countries (US, DE, FR, JP, UK, BR are pre-selected).
3. Click **Start Activation**.
4. After ~3 seconds (mock latency), you'll see the 14 ranked sites in JSON on the dashboard.

## Switching to real Azure OpenAI

Edit `backend/.env`:

```
LLM_MODE=azure
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
```

Restart the backend. The same agent code will now make real API calls.

## Project structure

```
solution1_site_activation/
├── backend/
│   ├── app/
│   │   ├── agents/site_selection.py   Site Selection Agent stub
│   │   ├── data/                      Synthetic sites + demo protocol
│   │   ├── mocks/                     Pre-recorded LLM responses
│   │   ├── routers/                   FastAPI route handlers
│   │   ├── utils/
│   │   │   ├── llm_client.py          Mock/Azure LLM abstraction
│   │   │   └── data_loader.py         YAML loader
│   │   ├── config.py                  pydantic-settings config
│   │   ├── schemas.py                 Pydantic models
│   │   └── main.py                    FastAPI app entry
│   └── scripts/generate_synthetic_data.py
└── frontend/
    └── src/
        ├── components/AppChrome.tsx   Navy top bar
        ├── pages/
        │   ├── LandingPage.tsx        Protocol input + submit
        │   └── DashboardPage.tsx      Results view (Phase 1: JSON dump)
        ├── hooks/useHealthCheck.ts    Backend connectivity indicator
        └── lib/
            ├── api.ts                 Typed REST client
            └── types.ts               Shared TypeScript interfaces
```

## Running tests

```bash
cd backend
uv run pytest
```

## Phase roadmap

| Phase | Focus |
|-------|-------|
| 1 (current) | Skeleton, mock LLM, Site Selection stub |
| 2 | Site Selection Agent with real LLM reasoning |
| 3 | Supervisor + all 6 agents + WebSocket streaming |
| 4 | Contract Agent + exception flow + human-in-the-loop |
| 5 | KPI strip + Framer Motion polish |
| 6 | Demo prep + backup video |
