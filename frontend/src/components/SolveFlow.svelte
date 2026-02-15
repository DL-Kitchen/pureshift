<script lang="ts">
  import { generateSolution, submitFeedback, verifySolution } from '../lib/api';
  import type { SolutionResponse, VerificationResult } from '../lib/api';
  import VerificationView from './VerificationView.svelte';

  let problem = $state('');
  let loading = $state(false);
  let error = $state('');
  let solution: SolutionResponse | null = $state(null);
  let feedbackText = $state('');
  let showFeedback = $state(false);
  let verification: VerificationResult | null = $state(null);
  let verifying = $state(false);
  let iterationCount = $state(0);

  async function handleGenerate() {
    if (problem.trim().length < 10) {
      error = 'Please describe the problem in at least 10 characters.';
      return;
    }
    error = '';
    loading = true;
    solution = null;
    verification = null;
    showFeedback = false;
    iterationCount = 0;
    try {
      solution = await generateSolution(problem);
    } catch (e: any) {
      error = `Failed to generate solution: ${e.message}`;
    } finally {
      loading = false;
    }
  }

  async function handleAccept() {
    if (!solution) return;
    loading = true;
    try {
      await submitFeedback(solution.solution_id, 'accept');
      solution = { ...solution, status: 'accepted' };
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  }

  async function handleReject() {
    if (!solution || !feedbackText.trim()) return;
    loading = true;
    error = '';
    try {
      const res = await submitFeedback(solution.solution_id, 'reject', feedbackText);
      if (res.new_solution) {
        solution = res.new_solution;
        iterationCount++;
        feedbackText = '';
        showFeedback = false;
        verification = null;
      }
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  }

  async function handleVerify() {
    if (!solution) return;
    verifying = true;
    error = '';
    try {
      verification = await verifySolution(solution.solution_id);
    } catch (e: any) {
      error = `Verification failed: ${e.message}`;
    } finally {
      verifying = false;
    }
  }

  function renderMarkdown(text: string): string {
    return text
      .replace(/^### (.+)$/gm, '<h3 class="text-lg font-semibold mt-6 mb-2">$1</h3>')
      .replace(/^## (.+)$/gm, '<h2 class="text-xl font-bold mt-8 mb-3 text-primary-dark">$2</h2>')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/^- (.+)$/gm, '<li class="ml-4">$1</li>')
      .replace(/\n\n/g, '<br/><br/>')
      .replace(/\n/g, '<br/>');
  }
</script>

<div class="space-y-8">
  <!-- Problem input -->
  <div class="rounded-xl border border-gray-200 bg-white p-6">
    <h2 class="text-lg font-semibold text-text">Describe a contamination problem</h2>
    <p class="mt-1 text-sm text-text-muted">
      Be specific: what contaminant, where, who is affected, what scale.
    </p>
    <textarea
      bind:value={problem}
      placeholder="e.g., Microplastic contamination in municipal drinking water systems affecting cities with populations over 100,000..."
      class="mt-4 w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
      rows="4"
      disabled={loading}
    ></textarea>
    <button
      onclick={handleGenerate}
      disabled={loading || problem.trim().length < 10}
      class="mt-4 rounded-lg bg-primary px-6 py-2.5 text-sm font-semibold text-white shadow hover:bg-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {loading && !solution ? 'Generating...' : 'Generate Solution'}
    </button>
  </div>

  {#if error}
    <div class="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {error}
    </div>
  {/if}

  <!-- Solution display -->
  {#if solution}
    <div class="rounded-xl border border-gray-200 bg-white p-6">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-semibold text-text">
          Proposed Solution
          {#if iterationCount > 0}
            <span class="ml-2 text-xs font-normal text-text-muted">(iteration {iterationCount + 1})</span>
          {/if}
        </h2>
        <span class="rounded-full px-3 py-1 text-xs font-medium
          {solution.status === 'accepted' ? 'bg-green-100 text-green-700' :
           solution.status === 'rejected' ? 'bg-red-100 text-red-700' :
           'bg-blue-100 text-blue-700'}">
          {solution.status}
        </span>
      </div>

      <div class="prose prose-sm mt-4 max-w-none text-text">
        {@html renderMarkdown(solution.proposal)}
      </div>

      {#if solution.scientific_references.length > 0}
        <details class="mt-6">
          <summary class="cursor-pointer text-sm font-medium text-primary">
            {solution.scientific_references.length} scientific references
          </summary>
          <ul class="mt-2 space-y-2">
            {#each solution.scientific_references as ref}
              <li class="rounded-lg bg-gray-50 p-3 text-sm">
                <p class="font-medium">{ref.title || 'Untitled'}</p>
                <p class="text-text-muted">
                  {ref.authors?.join?.(', ') || ''} ({ref.year || 'N/A'}) &mdash; {ref.citations_count || 0} citations
                </p>
              </li>
            {/each}
          </ul>
        </details>
      {/if}

      <!-- Actions -->
      {#if solution.status === 'proposed' || solution.status === 'iterating'}
        <div class="mt-6 flex flex-wrap gap-3">
          <button
            onclick={handleAccept}
            disabled={loading}
            class="rounded-lg bg-green-600 px-5 py-2 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-50"
          >
            Accept Solution
          </button>
          <button
            onclick={() => showFeedback = !showFeedback}
            disabled={loading}
            class="rounded-lg border border-red-300 px-5 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50"
          >
            Reject &amp; Iterate
          </button>
          <button
            onclick={handleVerify}
            disabled={verifying}
            class="rounded-lg border border-primary px-5 py-2 text-sm font-semibold text-primary hover:bg-teal-50 disabled:opacity-50"
          >
            {verifying ? 'Verifying...' : 'Scientific Verification'}
          </button>
        </div>

        {#if showFeedback}
          <div class="mt-4 space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-4">
            <label class="block text-sm font-medium text-text" for="feedback">
              Why are you rejecting this solution? What should change?
            </label>
            <textarea
              id="feedback"
              bind:value={feedbackText}
              placeholder="e.g., Too expensive for small municipalities. Need a solution under $50K initial investment..."
              class="w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
              rows="3"
            ></textarea>
            <button
              onclick={handleReject}
              disabled={loading || !feedbackText.trim()}
              class="rounded-lg bg-red-600 px-5 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Generating new solution...' : 'Submit Feedback & Generate New'}
            </button>
          </div>
        {/if}
      {/if}

      {#if solution.status === 'accepted'}
        <div class="mt-6 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
          Solution accepted! You can still run scientific verification below.
          <button
            onclick={handleVerify}
            disabled={verifying}
            class="ml-3 rounded bg-green-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-green-700 disabled:opacity-50"
          >
            {verifying ? 'Verifying...' : 'Run Verification'}
          </button>
        </div>
      {/if}
    </div>
  {/if}

  <!-- Verification results -->
  {#if verification}
    <VerificationView data={verification} />
  {/if}
</div>
