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
  summary: string;
}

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
