<script lang="ts">
  import { getSolutionDetail, type SolutionDetail } from '../lib/api';
  import VerificationView from './VerificationView.svelte';
  import RatingForm from './RatingForm.svelte';
  import { t, type Locale } from '../i18n';

  interface Props { lang?: Locale }
  let { lang = 'en' }: Props = $props();

  let solution: SolutionDetail | null = $state(null);
  let loading = $state(true);
  let error = $state('');

  $effect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (id) loadSolution(id);
    else error = 'No solution ID provided.';
  });

  async function loadSolution(id: string) {
    loading = true;
    try {
      solution = await getSolutionDetail(id);
    } catch {
      error = 'Solution not found.';
    } finally {
      loading = false;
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

  function reload() {
    if (solution) loadSolution(solution.solution_id);
  }
</script>

<div class="space-y-6">
  <a href={lang === 'en' ? '/explore' : '/es/explore'} class="text-sm text-primary hover:underline">
    &larr; {t(lang, 'solution.back')}
  </a>

  {#if loading}
    <p class="text-text-muted">Loading...</p>
  {:else if error}
    <p class="text-red-600">{error}</p>
  {:else if solution}
    <!-- Header -->
    <div class="rounded-xl border border-gray-200 bg-white p-6">
      <div class="flex items-start justify-between">
        <h1 class="text-xl font-bold text-text">{solution.problem}</h1>
        <div class="flex items-center gap-2">
          {#if solution.confidence_score !== null}
            <span class="text-2xl font-bold
              {solution.confidence_score >= 70 ? 'text-green-600' :
               solution.confidence_score >= 40 ? 'text-yellow-600' : 'text-red-600'}">
              {solution.confidence_score}
            </span>
          {/if}
          <span class="rounded-full px-3 py-1 text-xs font-semibold
            {solution.status === 'accepted' ? 'bg-green-100 text-green-700' :
             solution.status === 'rejected' ? 'bg-red-100 text-red-700' :
             'bg-gray-100 text-gray-700'}">
            {solution.status}
          </span>
        </div>
      </div>

      <!-- Proposal -->
      <div class="mt-4 text-sm text-text">
        {@html renderMarkdown(solution.proposal)}
      </div>

      {#if solution.tags.length > 0}
        <div class="mt-4 flex flex-wrap gap-1">
          {#each solution.tags as tag}
            <span class="rounded bg-teal-50 px-2 py-1 text-xs text-teal-700">{tag}</span>
          {/each}
        </div>
      {/if}
    </div>

    <!-- Verification data -->
    {#if solution.verification_data}
      <VerificationView data={solution.verification_data as any} {lang} />
    {/if}

    <!-- Rating section -->
    <div class="rounded-xl border border-gray-200 bg-white p-6 space-y-4">
      <h2 class="text-lg font-semibold text-text">{t(lang, 'solution.rate')}</h2>

      {#if solution.average_rating !== null}
        <p class="text-yellow-500 text-xl">
          {'★'.repeat(Math.round(solution.average_rating))}{'☆'.repeat(5 - Math.round(solution.average_rating))}
          <span class="text-sm text-text-muted ml-2">({solution.rating_count})</span>
        </p>
      {/if}

      <RatingForm solutionId={solution.solution_id} {lang} onrated={reload} />

      {#if solution.ratings.length > 0}
        <div class="mt-4 space-y-3">
          <h3 class="font-semibold text-text">{t(lang, 'solution.reviews')}</h3>
          {#each solution.ratings as rating}
            <div class="rounded border border-gray-100 p-3">
              <div class="flex items-center gap-2">
                <span class="text-yellow-400">{'★'.repeat(rating.score)}{'☆'.repeat(5 - rating.score)}</span>
                <span class="text-xs text-text-muted">{new Date(rating.created_at).toLocaleDateString(lang)}</span>
              </div>
              {#if rating.review}
                <p class="mt-1 text-sm text-text">{rating.review}</p>
              {/if}
            </div>
          {/each}
        </div>
      {:else}
        <p class="text-sm text-text-muted">{t(lang, 'solution.noreviews')}</p>
      {/if}
    </div>

    <!-- JSON-LD structured data for SEO -->
    {@html `<script type="application/ld+json">${JSON.stringify({
      "@context": "https://schema.org",
      "@type": "Article",
      "headline": "Decontamination Solution: " + solution.problem,
      "description": solution.proposal.slice(0, 200),
      "publisher": { "@type": "Organization", "name": "PureShift" }
    })}</script>`}
  {/if}
</div>
