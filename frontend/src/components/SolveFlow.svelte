<script lang="ts">
  import { generateSolution, submitFeedback, verifySolution } from '../lib/api';
  import type { SolutionResponse, VerificationResult } from '../lib/api';
  import VerificationView from './VerificationView.svelte';
  import { notify } from '../lib/notifications.svelte';
  import { t, type Locale } from '../i18n';

  interface Props { lang?: Locale }
  let { lang = 'en' }: Props = $props();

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
      notify(t(lang, 'solve.accepted'), 'success');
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
      notify(t(lang, 'notify.verified'), 'success');
      // Browser notification
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('PureShift', { body: t(lang, 'notify.verified') });
      } else if ('Notification' in window && Notification.permission !== 'denied') {
        Notification.requestPermission();
      }
    } catch (e: any) {
      error = `Verification failed: ${e.message}`;
      notify(t(lang, 'notify.error'), 'error');
    } finally {
      verifying = false;
    }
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

<div class="space-y-8">
  <!-- Problem input -->
  <div class="rounded-xl border border-gray-200 bg-white p-6">
    <h2 class="text-lg font-semibold text-text">{t(lang, 'solve.title')}</h2>
    <p class="mt-1 text-sm text-text-muted">{t(lang, 'solve.desc')}</p>
    <textarea
      bind:value={problem}
      placeholder={t(lang, 'solve.placeholder')}
      class="mt-4 w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
      rows="4"
      disabled={loading}
    ></textarea>
    <button
      onclick={handleGenerate}
      disabled={loading || problem.trim().length < 10}
      class="mt-4 rounded-lg bg-primary px-6 py-2.5 text-sm font-semibold text-white shadow hover:bg-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {loading && !solution ? t(lang, 'solve.generating') : t(lang, 'solve.generate')}
    </button>
  </div>

  {#if error}
    <div class="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>
  {/if}

  <!-- Solution display -->
  {#if solution}
    <div class="rounded-xl border border-gray-200 bg-white p-6">
      <div class="flex items-center justify-between">
        <h2 class="text-lg font-semibold text-text">
          Proposed Solution
          {#if iterationCount > 0}
            <span class="ml-2 text-xs font-normal text-text-muted">({t(lang, 'solve.iteration')} {iterationCount + 1})</span>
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
            {solution.scientific_references.length} {t(lang, 'solve.references').toLowerCase()}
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
          <button onclick={handleAccept} disabled={loading}
            class="rounded-lg bg-green-600 px-5 py-2 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-50">
            {t(lang, 'solve.accept')}
          </button>
          <button onclick={() => showFeedback = !showFeedback} disabled={loading}
            class="rounded-lg border border-red-300 px-5 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50">
            {t(lang, 'solve.reject')}
          </button>
          <button onclick={handleVerify} disabled={verifying}
            class="rounded-lg border border-primary px-5 py-2 text-sm font-semibold text-primary hover:bg-teal-50 disabled:opacity-50">
            {verifying ? t(lang, 'solve.verifying') : t(lang, 'solve.verify')}
          </button>
        </div>

        {#if showFeedback}
          <div class="mt-4 space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-4">
            <textarea
              bind:value={feedbackText}
              placeholder={t(lang, 'solve.feedback.placeholder')}
              class="w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
              rows="3"
            ></textarea>
            <button onclick={handleReject} disabled={loading || !feedbackText.trim()}
              class="rounded-lg bg-red-600 px-5 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed">
              {loading ? t(lang, 'solve.generating') : t(lang, 'solve.feedback.submit')}
            </button>
          </div>
        {/if}
      {/if}

      {#if solution.status === 'accepted'}
        <div class="mt-6 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
          {t(lang, 'solve.accepted')}
          <button onclick={handleVerify} disabled={verifying}
            class="ml-3 rounded bg-green-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-green-700 disabled:opacity-50">
            {verifying ? t(lang, 'solve.verifying') : t(lang, 'solve.verify')}
          </button>
        </div>
      {/if}
    </div>
  {/if}

  {#if verification}
    <VerificationView data={verification} {lang} />
  {/if}
</div>
