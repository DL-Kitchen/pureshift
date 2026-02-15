# Architecture

## System overview

```
                    ┌──────────────────────────┐
                    │  Frontend (Astro+Svelte)  │
                    │  :4321 dev / static prod  │
                    │  12 pages EN+ES, sitemap  │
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
- `routes/verification.py`: Scientific verification endpoint with environmental impact support
- `routes/explorer.py`: Browse/search/filter solutions, solution detail, rate solutions, aggregate stats
- `routes/dashboard.py`: Session history with solution counts
- `schemas.py`: Pydantic request/response models for all endpoints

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
- `models.py`: Financial, technical, and environmental models
  - `CostBenefitInput/Result`: NPV, ROI, payback period, cash flow projections
  - `MarketSizingInput/Result`: TAM, SAM, SOM with multi-year projection
  - `TechnicalViabilityInput/Result`: Efficiency, equipment needs, energy costs
  - `EnvironmentalImpactInput/Result`: Contaminant removed, water treated, CO2 saved, people served
- `protocols.py`: AI-generated experimental protocols + text parsing
- `scoring.py`: Integrated confidence score (35% lit + 30% econ + 35% protocol) + environmental impact

### `src/db/` — Persistence
- `models.py`: Pydantic models (Solution, Feedback, Session, Rating)
- `local.py`: SQLite CRUD + `_migrate_db()` for schema evolution
  - Solutions: with tags (JSON), verification_data (JSON)
  - Ratings: 1-5 stars with text reviews, averages
  - Sessions: list with solution counts
  - Stats: aggregate totals

## Frontend structure

### Pages (12 total — 6 EN + 6 ES)
- `index.astro`: Landing page (static, zero JS on load)
- `solve.astro`: Solution flow (loads Svelte component client-side)
- `dashboard.astro`: Session history with stats
- `explore.astro`: Solution explorer/marketplace
- `solution.astro`: Solution detail with ratings
- `terms.astro`: Terms, disclaimer, data policy
- `es/*.astro`: Spanish variants of all pages

### Svelte components
- `SolveFlow.svelte`: Full interactive flow — problem input, solution display, feedback, iteration
- `VerificationView.svelte`: Verification results — score gauge, literature, economic, technical, environmental, protocol + PDF download
- `Dashboard.svelte`: Stats row + expandable session list with solution history
- `Explorer.svelte`: Search bar, filters (status, score, sort), solution card grid, pagination
- `SolutionDetail.svelte`: Full proposal, verification data, ratings display, JSON-LD structured data
- `RatingForm.svelte`: Star selector (1-5) + review textarea + submit
- `NotificationContainer.svelte`: Toast notifications (fixed top-right, auto-dismiss)

### Support modules
- `lib/api.ts`: Typed fetch wrappers for all backend endpoints
- `lib/notifications.svelte.ts`: Svelte 5 runes notification store
- `i18n/index.ts`: `t(locale, key)` helper, `getLocaleFromUrl()`, `localePath()`
- `i18n/en.json`, `i18n/es.json`: Translation strings (~60 keys each)

### Layout
- `layouts/Layout.astro`: Nav (Solve, Dashboard, Explore), language switcher, SEO meta tags, disclaimer footer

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
  → Optional: compute_environmental_impact()
  → scoring.compute_integrated_score()
  → db.update_solution_verification()
  → VerificationResult
```

### Explorer / Marketplace
```
GET /api/explorer/solutions?search=...&status=...&min_score=...
  → db.list_solutions() with filters + pagination
  → Enriched with average ratings
  → SolutionListResponse

GET /api/explorer/solutions/{id}
  → db.get_solution() + db.get_ratings_for_solution() + db.get_average_rating()
  → SolutionDetailResponse

POST /api/explorer/solutions/{id}/rate
  → db.save_rating()
  → RatingResponse
```

## Design decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| AI abstraction | Provider pattern + singleton | Easy to swap providers without touching business logic |
| DB for dev | SQLite (synchronous) with migrations | Zero setup, schema evolution via `_migrate_db()` |
| Frontend hydration | Svelte `client:load` | Only interactive components ship JS; landing page is static |
| Paper search | OpenAlex API | Free, no API key required, 200M+ works indexed |
| Scientific scoring | Weighted formula | Transparent, reproducible, no AI needed for scoring itself |
| CSS | Tailwind v4 | Utility-first, no custom CSS to maintain, responsive built-in |
| i18n | JSON files + t() helper | Lightweight, no external library needed |
| PDF protocol | Client-side print window | Zero backend dependencies, works everywhere |
| Notifications | Svelte 5 toast + Browser API | Simple, no external dependencies |
| Marketplace | = Explorer with filters | Single implementation serves both browse and marketplace use cases |
| Environmental impact | Supplementary to verification | Doesn't affect confidence score weights |
| SEO | Meta tags + JSON-LD + sitemap | Ready for future public deployment |
