# Architecture

## System overview

```
                    ┌──────────────────────────┐
                    │  Frontend (Astro+Svelte)  │
                    │  :4321 dev / static prod  │
                    └────────────┬─────────────┘
                                 │ /api/*
                                 v
                    ┌──────────────────────────┐
                    │  Backend (FastAPI)        │
                    │  :8000                    │
                    └──┬────────┬────────┬─────┘
                       │        │        │
              ┌────────┘   ┌────┘   ┌────┘
              v            v        v
        ┌──────────┐ ┌─────────┐ ┌──────────────┐
        │ AI Engine│ │ Science │ │   Database    │
        │          │ │ Module  │ │   (SQLite)    │
        └────┬─────┘ └────┬────┘ └──────────────┘
             │             │
     ┌───────┼───────┐     │
     v       v       v     v
  Gemini  Claude  Ollama  OpenAlex API
```

## Backend modules

### `src/api/` — REST layer
- `routes/solutions.py`: Generate, get, and provide feedback on solutions
- `routes/verification.py`: Scientific verification endpoint
- `schemas.py`: Pydantic request/response models

### `src/core/` — Business logic
- `ai_engine.py`: Provider-agnostic AI interface (singleton pattern)
- `solution_generator.py`: Orchestrates paper search + AI generation
- `feedback_processor.py`: Handles accept/reject + builds conversation history
- `prompts/system.py`: Three specialized system prompts (generator, feedback, verifier)
- `providers/`: AI provider implementations
  - `base.py`: Abstract base class (`generate`, `generate_with_history`)
  - `gemini.py`: Google Gemini API via `google-genai` SDK
  - `claude_code.py`: Claude Code CLI via `asyncio.create_subprocess_exec`
  - `ollama.py`: Ollama HTTP API

### `src/science/` — Scientific analysis
- `literature.py`: OpenAlex API integration + literature confidence scoring
- `models.py`: Financial and technical models
  - `CostBenefitInput/Result`: NPV, ROI, payback period, cash flow projections
  - `MarketSizingInput/Result`: TAM, SAM, SOM with multi-year projection
  - `TechnicalViabilityInput/Result`: Efficiency, equipment needs, energy costs
- `protocols.py`: AI-generated experimental protocols + text parsing
- `scoring.py`: Integrated confidence score (35% lit + 30% econ + 35% protocol)

### `src/db/` — Persistence
- `models.py`: Pydantic models (Solution, Feedback, Session)
- `local.py`: SQLite CRUD operations

## Frontend structure

### Pages
- `index.astro`: Landing page (static, zero JS on load)
- `solve.astro`: Solution flow (loads Svelte component client-side)

### Svelte components
- `SolveFlow.svelte`: Full interactive flow — problem input, solution display, feedback, iteration
- `VerificationView.svelte`: Renders verification results — score gauge, literature, economic, technical, protocol

### API client
- `lib/api.ts`: Typed fetch wrappers for all backend endpoints

## Data flow

### Generate solution
```
User input → POST /api/solutions/generate
  → solution_generator.generate_solution()
    → literature.search_papers() → OpenAlex API
    → ai_engine.generate() → AI Provider
  → db.save_session() + db.save_solution()
  → SolutionResponse
```

### Reject + iterate
```
User feedback → POST /api/solutions/{id}/feedback (action=reject)
  → feedback_processor.process_rejection() → db.save_feedback()
  → solution_generator.iterate_solution()
    → literature.search_papers() (refined query)
    → ai_engine.generate() with FEEDBACK_PROCESSOR prompt
  → db.save_solution()
  → FeedbackResponse with new_solution
```

### Scientific verification
```
POST /api/solutions/{id}/verify
  → Level 1: literature.search_papers() + compute_literature_score()
  → Level 2: compute_cost_benefit() + compute_market_sizing() + compute_technical_viability()
  → Level 3: protocols.generate_protocol() → AI Provider
  → scoring.compute_integrated_score()
  → VerificationResult
```

## Design decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| AI abstraction | Provider pattern + singleton | Easy to swap providers without touching business logic |
| DB for dev | SQLite (synchronous) | Zero setup, no server needed, good enough for dev |
| Frontend hydration | Svelte `client:load` | Only interactive components ship JS; landing page is static |
| Paper search | OpenAlex API | Free, no API key required, 200M+ works indexed |
| Scientific scoring | Weighted formula | Transparent, reproducible, no AI needed for scoring itself |
| CSS | Tailwind v4 | Utility-first, no custom CSS to maintain, responsive built-in |
