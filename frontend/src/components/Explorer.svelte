<script lang="ts">
  import { listSolutions, type SolutionListItem } from '../lib/api';
  import { t, type Locale } from '../i18n';

  interface Props { lang?: Locale }
  let { lang = 'en' }: Props = $props();

  let search = $state('');
  let statusFilter = $state('');
  let sortBy = $state('created_at');
  let solutions: SolutionListItem[] = $state([]);
  let total = $state(0);
  let loading = $state(true);
  let offset = $state(0);
  const PAGE_SIZE = 12;

  let searchTimeout: ReturnType<typeof setTimeout>;

  $effect(() => {
    loadSolutions();
  });

  async function loadSolutions(append = false) {
    loading = true;
    try {
      const params: Record<string, string | number> = {
        limit: PAGE_SIZE,
        offset: append ? offset : 0,
        sort_by: sortBy,
        sort_order: sortBy === 'confidence_score' ? 'desc' : 'desc',
      };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      if (sortBy === 'confidence_score') params.min_score = 0;

      const data = await listSolutions(params);
      if (append) {
        solutions = [...solutions, ...data.solutions];
      } else {
        solutions = data.solutions;
        offset = 0;
      }
      total = data.total;
    } catch {
      // ignore
    } finally {
      loading = false;
    }
  }

  function handleSearch(e: Event) {
    const val = (e.target as HTMLInputElement).value;
    search = val;
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => loadSolutions(), 300);
  }

  function handleFilterChange() {
    loadSolutions();
  }

  function loadMore() {
    offset += PAGE_SIZE;
    loadSolutions(true);
  }

  function scoreColor(score: number | null): string {
    if (score === null) return 'text-gray-400';
    if (score >= 70) return 'text-green-600';
    if (score >= 40) return 'text-yellow-600';
    return 'text-red-600';
  }

  function renderStars(rating: number | null): string {
    if (rating === null) return '—';
    const full = Math.round(rating);
    return '★'.repeat(full) + '☆'.repeat(5 - full);
  }
</script>

<div class="space-y-6">
  <h1 class="text-2xl font-bold text-text">{t(lang, 'explore.title')}</h1>

  <!-- Search and filters -->
  <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
    <input
      type="text"
      value={search}
      oninput={handleSearch}
      placeholder={t(lang, 'explore.search')}
      class="flex-1 rounded-lg border border-gray-300 px-4 py-2 text-sm focus:border-primary focus:outline-none"
    />
    <select
      bind:value={statusFilter}
      onchange={handleFilterChange}
      class="rounded-lg border border-gray-300 px-3 py-2 text-sm"
    >
      <option value="">{t(lang, 'explore.filter.all')}</option>
      <option value="accepted">{t(lang, 'explore.filter.accepted')}</option>
    </select>
    <select
      bind:value={sortBy}
      onchange={handleFilterChange}
      class="rounded-lg border border-gray-300 px-3 py-2 text-sm"
    >
      <option value="created_at">{t(lang, 'explore.sort.newest')}</option>
      <option value="confidence_score">{t(lang, 'explore.sort.score')}</option>
    </select>
  </div>

  <!-- Solution grid -->
  {#if loading && solutions.length === 0}
    <p class="text-text-muted">Loading...</p>
  {:else if solutions.length === 0}
    <p class="text-text-muted">{t(lang, 'explore.empty')}</p>
  {:else}
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {#each solutions as sol (sol.solution_id)}
        <a
          href="/solution?id={sol.solution_id}"
          class="rounded-xl border border-gray-200 bg-white p-4 hover:shadow-md transition-shadow block"
        >
          <div class="flex items-start justify-between">
            <p class="text-sm font-medium text-text line-clamp-2">{sol.problem}</p>
            {#if sol.confidence_score !== null}
              <span class="ml-2 text-lg font-bold {scoreColor(sol.confidence_score)}">{sol.confidence_score}</span>
            {/if}
          </div>
          <p class="mt-2 text-xs text-text-muted line-clamp-3">{sol.proposal}</p>
          <div class="mt-3 flex items-center justify-between text-xs">
            <span class="text-text-muted">{new Date(sol.created_at).toLocaleDateString(lang)}</span>
            <div class="flex items-center gap-2">
              {#if sol.rating_count > 0}
                <span class="text-yellow-500">{renderStars(sol.average_rating)}</span>
                <span class="text-text-muted">({sol.rating_count})</span>
              {/if}
              <span class="rounded-full px-2 py-0.5 text-xs font-semibold
                {sol.status === 'accepted' ? 'bg-green-100 text-green-700' :
                 sol.status === 'rejected' ? 'bg-red-100 text-red-700' :
                 'bg-gray-100 text-gray-700'}">
                {sol.status}
              </span>
            </div>
          </div>
          {#if sol.tags.length > 0}
            <div class="mt-2 flex flex-wrap gap-1">
              {#each sol.tags as tag}
                <span class="rounded bg-teal-50 px-2 py-0.5 text-xs text-teal-700">{tag}</span>
              {/each}
            </div>
          {/if}
        </a>
      {/each}
    </div>

    {#if solutions.length < total}
      <div class="text-center">
        <button
          onclick={loadMore}
          class="rounded-lg border border-gray-300 px-6 py-2 text-sm font-medium text-text hover:bg-gray-50"
          disabled={loading}
        >
          {t(lang, 'explore.loadmore')}
        </button>
      </div>
    {/if}
  {/if}
</div>
