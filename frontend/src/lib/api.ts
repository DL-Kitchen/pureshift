const BASE = '/api';

export interface SolutionResponse {
  solution_id: string;
  session_id: string;
  problem: string;
  proposal: string;
  scientific_references: Record<string, unknown>[];
  status: string;
  confidence_score: number | null;
}

export interface FeedbackResponse {
  message: string;
  solution_id: string;
  status: string;
  new_solution: SolutionResponse | null;
}

export interface EnvironmentalImpactResult {
  contaminant_type: string;
  contaminant_removed_kg_day: number;
  contaminant_removed_kg_year: number;
  water_treated_liters_day: number;
  water_treated_liters_year: number;
  water_treated_m3_year: number;
  co2_saved_kg_year: number;
  co2_saved_tons_year: number;
  energy_kwh_day: number;
  energy_saved_vs_baseline_kwh_year: number;
  people_served_estimate: number;
  summary: string;
}

export interface VerificationResult {
  confidence_score: number;
  confidence_label: string;
  literature_score: number;
  literature_details: Record<string, unknown>;
  economic_analysis: Record<string, unknown> | null;
  market_analysis: Record<string, unknown> | null;
  technical_analysis: Record<string, unknown> | null;
  protocol_report: string | null;
  evidence_score_ai: number | null;
  environmental_impact: EnvironmentalImpactResult | null;
  summary: string;
}

// --- Explorer / Dashboard types ---

export interface SolutionListItem {
  solution_id: string;
  session_id: string;
  problem: string;
  proposal: string;
  status: string;
  confidence_score: number | null;
  tags: string[];
  average_rating: number | null;
  rating_count: number;
  created_at: string;
}

export interface SolutionListResponse {
  solutions: SolutionListItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface SolutionDetail extends SolutionResponse {
  tags: string[];
  verification_data: Record<string, unknown> | null;
  average_rating: number | null;
  rating_count: number;
  ratings: RatingResponse[];
}

export interface RatingResponse {
  id: string;
  solution_id: string;
  score: number;
  review: string;
  created_at: string;
}

export interface SessionItem {
  id: string;
  problem: string;
  created_at: string;
  solution_count: number;
  latest_status: string;
}

export interface SessionListResponse {
  sessions: SessionItem[];
  total: number;
}

export interface StatsResponse {
  total_solutions: number;
  total_verified: number;
  average_score: number | null;
  total_sessions: number;
}

// --- Core API functions ---

export async function generateSolution(problem: string): Promise<SolutionResponse> {
  const res = await fetch(`${BASE}/solutions/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ problem }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function submitFeedback(
  solutionId: string,
  action: 'accept' | 'reject',
  feedback: string = ''
): Promise<FeedbackResponse> {
  const res = await fetch(`${BASE}/solutions/${solutionId}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, feedback }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function verifySolution(
  solutionId: string,
  params: Record<string, unknown> = {}
): Promise<VerificationResult> {
  const res = await fetch(`${BASE}/solutions/${solutionId}/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ include_protocol: true, ...params }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

// --- Explorer / Dashboard API functions ---

export async function listSolutions(
  params: Record<string, string | number> = {}
): Promise<SolutionListResponse> {
  const query = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') query.set(k, String(v));
  }
  const res = await fetch(`${BASE}/explorer/solutions?${query}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function getSolutionDetail(solutionId: string): Promise<SolutionDetail> {
  const res = await fetch(`${BASE}/explorer/solutions/${solutionId}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function rateSolution(
  solutionId: string,
  score: number,
  review: string = ''
): Promise<RatingResponse> {
  const res = await fetch(`${BASE}/explorer/solutions/${solutionId}/rate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ score, review }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function getStats(): Promise<StatsResponse> {
  const res = await fetch(`${BASE}/explorer/stats`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function listSessions(
  limit: number = 20,
  offset: number = 0
): Promise<SessionListResponse> {
  const res = await fetch(`${BASE}/dashboard/sessions?limit=${limit}&offset=${offset}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function getSessionSolutions(sessionId: string): Promise<SolutionResponse[]> {
  const res = await fetch(`${BASE}/dashboard/sessions/${sessionId}/solutions`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}
