# CLAUDE.md — PureShift

## Project overview

PureShift is an AI-powered platform that generates scientifically verified decontamination solutions as business opportunities. Initial focus: water contamination ($652B+ market).

## Repository layout

```
backend/          Python 3.11+ FastAPI application
  src/main.py     App entry point (uvicorn src.main:app)
  src/config.py   Pydantic settings, all env vars prefixed PURESHIFT_
  src/api/        REST endpoints (solutions, verification)
  src/core/       AI engine, solution generator, feedback processor, prompts
  src/core/providers/  AI provider implementations (Gemini, Claude Code, Ollama)
  src/science/    Literature search (OpenAlex), math models, protocol generator, scoring
  src/db/         SQLite persistence layer (models.py, local.py)
  tests/          pytest tests (48 tests)

frontend/         Astro 5 + Svelte 5 + Tailwind CSS 4
  src/pages/      index.astro (landing), solve.astro (main flow)
  src/components/ SolveFlow.svelte, VerificationView.svelte
  src/lib/api.ts  TypeScript API client
  public/         Static assets, PWA manifest, service worker
```

## Key commands

```bash
# Backend
cd backend
source .venv/bin/activate
uvicorn src.main:app --reload          # start dev server on :8000
pytest                                  # run tests (48)
ruff check src/ tests/                  # lint

# Frontend
cd frontend
npm run dev                             # start dev server on :4321
npm run build                           # production build → dist/
```

## How the code works

### Solution generation flow
1. User sends problem via `POST /api/solutions/generate`
2. `solution_generator.py` searches OpenAlex for relevant papers
3. Papers + problem are sent to AI (via `ai_engine.py` → configured provider)
4. AI generates structured proposal (8 sections: summary, analysis, solution, business model, economics, science, adoption, next steps)
5. Solution + references stored in SQLite, returned to user

### Feedback iteration
1. User rejects via `POST /api/solutions/{id}/feedback` with feedback text
2. `feedback_processor.py` stores feedback, marks solution as rejected
3. `solution_generator.iterate_solution()` searches for new papers using feedback
4. AI generates improved solution addressing feedback
5. New solution stored, returned

### Scientific verification
1. `POST /api/solutions/{id}/verify` triggers 3 levels:
   - **Level 1**: OpenAlex paper search → literature confidence score (0-100)
   - **Level 2**: Math models (if params provided) — NPV/ROI/payback, TAM/SAM/SOM, technical viability
   - **Level 3**: AI generates experimental protocol with evidence score
2. `scoring.py` combines: 35% literature + 30% economic + 35% protocol → integrated score

### AI provider abstraction
- `ai_engine.py` is the single entry point (`generate()`, `generate_with_history()`)
- Providers in `core/providers/`: `gemini.py`, `claude_code.py` (subprocess `claude -p`), `ollama.py`
- Configured via `PURESHIFT_AI_PROVIDER` env var
- Singleton pattern with `reset_provider()` for testing

## Conventions

- **Python**: ruff for linting, line length 100, Python 3.11+ type hints
- **Tests**: pytest with `asyncio_mode=auto`, mocks for external APIs (respx for httpx, unittest.mock for AI)
- **Frontend**: TypeScript strict, Svelte 5 runes (`$state`, `$props`), Tailwind utility classes
- **Config**: All env vars use `PURESHIFT_` prefix, loaded via pydantic-settings from `.env`
- **DB**: SQLite for local dev, Firestore planned for production

## Dependencies

Backend: FastAPI, google-genai, httpx, pydantic, numpy, scipy, aiosqlite
Frontend: Astro 5, Svelte 5, Tailwind CSS 4, TypeScript 5

## Current state

- Phases 1-3 complete (core engine, scientific verification, frontend)
- Phase 4 (production deploy) not started
- Phase 5 (community features) not started
- See PLAN.md for full roadmap and progress
