# PureShift Demo Guide

Step-by-step guide to try PureShift locally.

## Setup

### 1. Start the backend

```bash
cd backend
source .venv/bin/activate

# Create .env (pick one provider)
echo 'PURESHIFT_AI_PROVIDER=claude' > .env
# or: echo 'PURESHIFT_AI_PROVIDER=gemini' > .env
# or: echo 'PURESHIFT_AI_PROVIDER=ollama' > .env

uvicorn src.main:app --reload
```

### 2. Start the frontend

```bash
cd frontend
npm run dev
```

Open http://localhost:4321 in your browser.

---

## Demo A: Full flow via Web UI

1. Open http://localhost:4321
2. Click **"Start Solving"**
3. Enter a problem, for example:

   > Microplastic contamination in municipal drinking water supply systems serving cities with over 500,000 inhabitants. Current filtration systems fail to capture particles under 10 micrometers.

4. Click **"Generate Solution"** — wait for the AI response
5. Read the proposal (executive summary, business model, economics, etc.)
6. Click **"Scientific Verification"** to run the 3-level analysis
7. To iterate: click **"Reject & Iterate"**, enter feedback like:

   > The initial investment is too high for developing countries. Propose a solution under $20,000 that can be deployed by local communities without specialized training.

8. A new improved solution appears. Repeat until satisfied, then click **"Accept Solution"**.

---

## Demo B: Full flow via API (curl)

### Generate a solution

```bash
curl -s http://localhost:8000/api/solutions/generate \
  -H 'Content-Type: application/json' \
  -d '{"problem": "PFAS forever chemicals in groundwater near industrial sites affecting rural communities"}' \
  | python3 -m json.tool
```

Save the `solution_id` from the response.

### Reject and iterate

```bash
curl -s http://localhost:8000/api/solutions/SOLUTION_ID/feedback \
  -H 'Content-Type: application/json' \
  -d '{
    "action": "reject",
    "feedback": "Need a bioremediation approach, not chemical treatment. Budget under $100K."
  }' | python3 -m json.tool
```

### Accept a solution

```bash
curl -s http://localhost:8000/api/solutions/SOLUTION_ID/feedback \
  -H 'Content-Type: application/json' \
  -d '{"action": "accept"}' \
  | python3 -m json.tool
```

### Run scientific verification (basic)

```bash
curl -s http://localhost:8000/api/solutions/SOLUTION_ID/verify \
  -H 'Content-Type: application/json' \
  -d '{"include_protocol": true}' \
  | python3 -m json.tool
```

### Run verification with economic parameters

```bash
curl -s http://localhost:8000/api/solutions/SOLUTION_ID/verify \
  -H 'Content-Type: application/json' \
  -d '{
    "include_protocol": true,
    "cost_benefit": {
      "initial_investment": 75000,
      "annual_revenue": 120000,
      "annual_costs": 40000,
      "growth_rate": 0.15
    },
    "market_sizing": {
      "total_addressable_market": 12820000000,
      "serviceable_pct": 0.05,
      "obtainable_pct": 0.02
    },
    "technical_viability": {
      "removal_efficiency": 0.88,
      "energy_per_unit": 0.3,
      "throughput_per_hour": 2000,
      "target_daily_volume": 20000,
      "equipment_cost": 35000
    }
  }' | python3 -m json.tool
```

### Explore the API docs

Open http://localhost:8000/docs for the interactive Swagger UI.

---

## Demo C: Try different AI providers

### Switch to Claude Code

```bash
# In backend/.env
PURESHIFT_AI_PROVIDER=claude
PURESHIFT_CLAUDE_MODEL=sonnet
```

Restart the server. Requires `claude` CLI installed and authenticated.

### Switch to Ollama

```bash
# Start Ollama with a model
ollama pull llama3.1
ollama serve

# In backend/.env
PURESHIFT_AI_PROVIDER=ollama
PURESHIFT_OLLAMA_MODEL=llama3.1
```

### Switch to Gemini (free)

```bash
# In backend/.env
PURESHIFT_AI_PROVIDER=gemini
PURESHIFT_GEMINI_API_KEY=your_key_from_aistudio.google.com
```

---

## Sample problems to try

1. **Microplastics**: "Removal of microplastics under 5 micrometers from wastewater treatment plant effluent before discharge into rivers"

2. **PFAS**: "PFAS contamination in drinking water wells near military bases, affecting communities of 10,000+ people"

3. **Industrial**: "Heavy metal contamination (lead, mercury, cadmium) in agricultural irrigation water from nearby mining operations"

4. **Emerging**: "Pharmaceutical residues (antibiotics, hormones) in urban wastewater that pass through conventional treatment"

5. **Agricultural**: "Nitrate runoff from intensive farming contaminating aquifers in rural regions"
