<script lang="ts">
  import type { VerificationResult } from '../lib/api';

  interface Props {
    data: VerificationResult;
  }

  let { data }: Props = $props();

  function scoreColor(score: number): string {
    if (score >= 70) return 'text-green-600';
    if (score >= 40) return 'text-yellow-600';
    return 'text-red-600';
  }

  function labelBg(label: string): string {
    if (label === 'HIGH') return 'bg-green-100 text-green-700';
    if (label === 'MEDIUM') return 'bg-yellow-100 text-yellow-700';
    return 'bg-red-100 text-red-700';
  }

  function barWidth(score: number): string {
    return `${Math.min(score, 100)}%`;
  }

  function barColor(score: number): string {
    if (score >= 70) return 'bg-green-500';
    if (score >= 40) return 'bg-yellow-500';
    return 'bg-red-500';
  }

  function renderMarkdown(text: string): string {
    return text
      .replace(/^### (.+)$/gm, '<h3 class="text-lg font-semibold mt-6 mb-2">$1</h3>')
      .replace(/^## (.+)$/gm, '<h2 class="text-xl font-bold mt-8 mb-3 text-primary-dark">$1</h2>')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/^- (.+)$/gm, '<li class="ml-4">$1</li>')
      .replace(/\n\n/g, '<br/><br/>')
      .replace(/\n/g, '<br/>');
  }
</script>

<div class="rounded-xl border border-gray-200 bg-white p-6 space-y-6">
  <div class="flex items-center justify-between">
    <h2 class="text-lg font-semibold text-text">Scientific Verification</h2>
    <span class="rounded-full px-3 py-1 text-xs font-bold {labelBg(data.confidence_label)}">
      {data.confidence_label}
    </span>
  </div>

  <!-- Overall score gauge -->
  <div class="text-center">
    <p class="text-5xl font-bold {scoreColor(data.confidence_score)}">
      {data.confidence_score}
    </p>
    <p class="text-sm text-text-muted mt-1">Confidence Score (0-100)</p>
    <div class="mt-3 mx-auto max-w-md h-3 rounded-full bg-gray-200">
      <div
        class="h-3 rounded-full transition-all {barColor(data.confidence_score)}"
        style="width: {barWidth(data.confidence_score)}"
      ></div>
    </div>
  </div>

  <!-- Level 1: Literature -->
  <div class="rounded-lg border border-gray-100 bg-gray-50 p-4">
    <h3 class="font-semibold text-text">Level 1: Literature Evidence</h3>
    <div class="mt-3 grid gap-3 sm:grid-cols-3 text-center">
      <div>
        <p class="text-2xl font-bold text-primary">{data.literature_details.paper_count ?? 0}</p>
        <p class="text-xs text-text-muted">Papers found</p>
      </div>
      <div>
        <p class="text-2xl font-bold text-primary">{data.literature_details.total_citations ?? 0}</p>
        <p class="text-xs text-text-muted">Total citations</p>
      </div>
      <div>
        <p class="text-2xl font-bold {scoreColor(data.literature_score)}">{data.literature_score}</p>
        <p class="text-xs text-text-muted">Literature score</p>
      </div>
    </div>
    <p class="mt-3 text-sm text-text-muted">{data.literature_details.details ?? ''}</p>
  </div>

  <!-- Level 2: Economic (if available) -->
  {#if data.economic_analysis}
    <div class="rounded-lg border border-gray-100 bg-gray-50 p-4">
      <h3 class="font-semibold text-text">Level 2: Economic Analysis</h3>
      <div class="mt-3 grid gap-3 sm:grid-cols-4 text-center">
        <div>
          <p class="text-lg font-bold {data.economic_analysis.viable ? 'text-green-600' : 'text-red-600'}">
            ${Number(data.economic_analysis.npv).toLocaleString()}
          </p>
          <p class="text-xs text-text-muted">NPV</p>
        </div>
        <div>
          <p class="text-lg font-bold text-primary">{data.economic_analysis.roi_pct}%</p>
          <p class="text-xs text-text-muted">ROI</p>
        </div>
        <div>
          <p class="text-lg font-bold text-primary">
            {data.economic_analysis.payback_years ? `${data.economic_analysis.payback_years}y` : 'N/A'}
          </p>
          <p class="text-xs text-text-muted">Payback</p>
        </div>
        <div>
          <p class="text-lg font-bold {data.economic_analysis.viable ? 'text-green-600' : 'text-red-600'}">
            {data.economic_analysis.viable ? 'Viable' : 'Not Viable'}
          </p>
          <p class="text-xs text-text-muted">Status</p>
        </div>
      </div>
      <p class="mt-3 text-sm text-text-muted">{data.economic_analysis.summary}</p>
    </div>
  {/if}

  {#if data.market_analysis}
    <div class="rounded-lg border border-gray-100 bg-gray-50 p-4">
      <h3 class="font-semibold text-text">Market Sizing</h3>
      <div class="mt-3 grid gap-3 sm:grid-cols-3 text-center">
        <div>
          <p class="text-lg font-bold text-primary">${Number(data.market_analysis.tam).toLocaleString()}</p>
          <p class="text-xs text-text-muted">TAM</p>
        </div>
        <div>
          <p class="text-lg font-bold text-primary">${Number(data.market_analysis.sam).toLocaleString()}</p>
          <p class="text-xs text-text-muted">SAM</p>
        </div>
        <div>
          <p class="text-lg font-bold text-primary">${Number(data.market_analysis.som).toLocaleString()}</p>
          <p class="text-xs text-text-muted">SOM</p>
        </div>
      </div>
    </div>
  {/if}

  {#if data.technical_analysis}
    <div class="rounded-lg border border-gray-100 bg-gray-50 p-4">
      <h3 class="font-semibold text-text">Technical Viability</h3>
      <div class="mt-3 grid gap-3 sm:grid-cols-3 text-center">
        <div>
          <p class="text-sm font-bold text-primary">{data.technical_analysis.efficiency_rating}</p>
          <p class="text-xs text-text-muted">Efficiency</p>
        </div>
        <div>
          <p class="text-sm font-bold text-primary">{data.technical_analysis.units_needed} unit(s)</p>
          <p class="text-xs text-text-muted">Equipment needed</p>
        </div>
        <div>
          <p class="text-sm font-bold text-primary">${Number(data.technical_analysis.monthly_energy_cost_est).toLocaleString()}/mo</p>
          <p class="text-xs text-text-muted">Energy cost</p>
        </div>
      </div>
      <p class="mt-3 text-sm text-text-muted">{data.technical_analysis.summary}</p>
    </div>
  {/if}

  <!-- Level 3: Protocol -->
  {#if data.protocol_report}
    <details class="rounded-lg border border-gray-100 bg-gray-50 p-4">
      <summary class="cursor-pointer font-semibold text-text">
        Level 3: Experimental Protocol
        {#if data.evidence_score_ai}
          <span class="ml-2 text-sm font-normal text-text-muted">(Evidence score: {data.evidence_score_ai}/10)</span>
        {/if}
      </summary>
      <div class="mt-4 text-sm text-text">
        {@html renderMarkdown(data.protocol_report)}
      </div>
    </details>
  {/if}

  <!-- Summary -->
  <p class="text-sm text-text-muted border-t border-gray-100 pt-4">{data.summary}</p>
</div>
