# Phase 1 Notes

## Architectural decisions

**Backend port 8001 instead of 8000:** Port 8000 was already occupied by another local service. The Vite proxy in `vite.config.ts` is configured to forward to port 8001. When running in production or on a clean machine, either port works — update the proxy target if 8001 conflicts.

**shadcn/ui manual setup instead of CLI init:** The latest `shadcn` CLI (v3) couldn't validate the Tailwind config in TypeScript format without a compiled JS file present. We bootstrapped Button and Card components manually from the shadcn source — the component API is identical. When additional components are needed in later phases, use `pnpm dlx shadcn@latest add <component>` from the frontend directory (the CLI add command works fine even without init).

**Vite proxy for API calls:** The frontend calls `/health`, `/activations`, and `/demo-protocol` directly (no `/api` prefix). The Vite dev server proxies all three to port 8001. This means the frontend code doesn't need to hardcode the backend URL, and CORS is a non-issue in development.

**pydantic-settings `model_config` instead of inner `Config` class:** pydantic-settings v2 replaced the inner `Config` class with `model_config = {"env_file": ".env"}`. The prompt showed the v1 pattern — we used v2 to match the installed package version.

**`/demo-protocol` returns JSON-encoded string:** FastAPI returns a JSON-encoded string (with `response_model=str`), so the frontend receives a quoted JSON string. `getDemoProtocol()` in `api.ts` uses `res.json()` which correctly unwraps this to a plain string.

## Mock mode verification

End-to-end flow confirmed working:
1. `GET /health` → `{"status": "ok", "llm_mode": "mock"}`
2. `GET /demo-protocol` → returns the 400-word Phase III synopsis
3. `POST /activations` → after 3 second mock latency, returns 14 ranked sites
4. Site #11 in the mock response is `National Cancer Center Tokyo (JP)` — correctly positioned for the Phase 4 exception trigger
5. Frontend renders at `http://localhost:5173`:
   - Navy top bar with teal connectivity dot
   - Landing page with textarea, "Load demo protocol" button, country checkboxes, "Start Activation" button
   - Clicking "Start Activation" navigates to `/dashboard/:id` showing the JSON result

## Rough edges to address in later phases

- **`DashboardPage` is a JSON dump.** Phase 3 replaces this with the full agent dashboard.
- **No error boundary on the frontend.** If the backend returns a non-200, the error state shows a text message but there's no global error boundary.
- **`noUnusedLocals`/`noUnusedParameters` TS flags** — may need to be relaxed temporarily as Phase 2 stubs are added. Clean up when agents get real implementations.
- **No `__init__.py` in `scripts/`** — not needed since scripts are run directly, not imported. Fine for now.
- **Backend port not configurable via env var.** If 8001 is taken, must edit `vite.config.ts`. Could be addressed in Phase 2 by reading from a `.env.frontend` file.
- **The `LLM_MODE` env var is read both by `config.py` (pydantic-settings) and directly by `get_llm_client()`.** Both read from the same env var — they stay in sync as long as `.env` is loaded before the client is instantiated, which FastAPI's startup ensures. If we ever need to change the mode at runtime, we'd need to add a settings reload mechanism.
