# PureShift

AI-powered platform that generates verified decontamination solutions and turns them into viable business opportunities.

## What it does

1. You describe a contamination problem (microplastics in water, PFAS, industrial pollutants, etc.)
2. AI researches scientific literature and generates a solution proposal with business model
3. You accept or reject with feedback — if rejected, AI iterates with an improved proposal
4. Run scientific verification: literature evidence, economic models, and experimental protocols

## Quick start

### Prerequisites

- Python 3.11+
- Node.js 20+
- One of: [Gemini API key](https://aistudio.google.com/apikey) (free), [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI, or [Ollama](https://ollama.ai)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Create `backend/.env` with your AI provider (pick one):

```bash
# Option A: Gemini API (free tier — default)
PURESHIFT_AI_PROVIDER=gemini
PURESHIFT_GEMINI_API_KEY=your_key_here

# Option B: Claude Code (uses your existing subscription via CLI)
PURESHIFT_AI_PROVIDER=claude
PURESHIFT_CLAUDE_MODEL=sonnet

# Option C: Ollama (free, local, offline)
PURESHIFT_AI_PROVIDER=ollama
PURESHIFT_OLLAMA_MODEL=llama3.1
```

Start the server:

```bash
uvicorn src.main:app --reload
# API at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:4321
```

The frontend proxies `/api/*` requests to the backend at `:8000`.

### 3. Run tests

```bash
cd backend
source .venv/bin/activate
pytest                    # 48 tests
ruff check src/ tests/    # lint
```

## API reference

Base URL: `http://localhost:8000`

### Generate a solution

```
POST /api/solutions/generate
```

```json
{
  "problem": "Microplastic contamination in municipal drinking water systems"
}
```

Returns a proposal with executive summary, business model, scientific basis, and adoption strategy.

### Submit feedback

```
POST /api/solutions/{solution_id}/feedback
```

```json
{
  "action": "reject",
  "feedback": "Too expensive. Need a solution under $50K initial investment."
}
```

If rejected, returns a new improved solution. Use `"action": "accept"` to accept.

### Scientific verification

```
POST /api/solutions/{solution_id}/verify
```

```json
{
  "include_protocol": true,
  "cost_benefit": {
    "initial_investment": 100000,
    "annual_revenue": 80000,
    "annual_costs": 30000
  },
  "market_sizing": {
    "total_addressable_market": 500000000
  },
  "technical_viability": {
    "removal_efficiency": 0.92,
    "throughput_per_hour": 500,
    "target_daily_volume": 5000,
    "equipment_cost": 25000
  }
}
```

All fields except `include_protocol` are optional. Returns:
- **Literature score** (0-100): based on papers found, citations, recency
- **Economic analysis**: NPV, ROI, payback period
- **Market sizing**: TAM / SAM / SOM projections
- **Technical viability**: efficiency rating, equipment needs, energy costs
- **Experimental protocol**: AI-generated step-by-step validation protocol
- **Integrated confidence score** (0-100): weighted combination of all levels

### Health check

```
GET /health
```

## Architecture

```
frontend/  (Astro + Svelte + Tailwind)
  → Static pages, PWA, proxies to backend

backend/   (Python + FastAPI)
  ├── api/routes/        → REST endpoints
  ├── core/
  │   ├── ai_engine.py   → Provider abstraction (Gemini / Claude / Ollama)
  │   ├── solution_generator.py  → Problem → solution pipeline
  │   └── prompts/       → Specialized system prompts
  ├── science/
  │   ├── literature.py  → OpenAlex paper search + scoring
  │   ├── models.py      → NPV, ROI, TAM/SAM/SOM, technical viability
  │   ├── protocols.py   → Experimental protocol generation
  │   └── scoring.py     → Integrated confidence score
  └── db/                → SQLite (dev) / Firestore (prod)
```

## AI providers

| Provider | Config | Cost | Best for |
|----------|--------|------|----------|
| Gemini API | `PURESHIFT_AI_PROVIDER=gemini` | Free (250 req/day) | Production |
| Claude Code | `PURESHIFT_AI_PROVIDER=claude` | Your existing plan | Development, highest quality |
| Ollama | `PURESHIFT_AI_PROVIDER=ollama` | Free, offline | Local dev, no internet |

## Configuration

All settings use the `PURESHIFT_` prefix and can be set via environment variables or `backend/.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `PURESHIFT_AI_PROVIDER` | `gemini` | AI provider: `gemini`, `claude`, `ollama` |
| `PURESHIFT_GEMINI_API_KEY` | | Gemini API key |
| `PURESHIFT_GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model |
| `PURESHIFT_CLAUDE_MODEL` | `sonnet` | Claude model: `sonnet`, `opus`, `haiku` |
| `PURESHIFT_OLLAMA_URL` | `http://localhost:11434` | Ollama server URL |
| `PURESHIFT_OLLAMA_MODEL` | `llama3.1` | Ollama model name |
| `PURESHIFT_OPENALEX_EMAIL` | | Email for OpenAlex polite pool (faster responses) |
| `PURESHIFT_DEBUG` | `false` | Debug mode |

## License

Apache 2.0 — see [LICENSE](LICENSE).
