<script lang="ts">
  import { listSessions, getSessionSolutions, getStats, type SessionItem, type StatsResponse, type SolutionResponse } from '../lib/api';
  import { t, type Locale } from '../i18n';

  interface Props { lang?: Locale }
  let { lang = 'en' }: Props = $props();

  let stats: StatsResponse | null = $state(null);
  let sessions: SessionItem[] = $state([]);
  let total = $state(0);
  let loading = $state(true);
  let expandedSession: string | null = $state(null);
  let sessionSolutions: Record<string, SolutionResponse[]> = $state({});

  $effect(() => {
    loadData();
  });

  async function loadData() {
    loading = true;
    try {
      const [statsData, sessionsData] = await Promise.all([
        getStats(),
        listSessions(),
      ]);
      stats = statsData;
      sessions = sessionsData.sessions;
      total = sessionsData.total;
    } catch {
      // ignore
    } finally {
      loading = false;
    }
  }

  async function toggleSession(id: string) {
    if (expandedSession === id) {
      expandedSession = null;
      return;
    }
    expandedSession = id;
    if (!sessionSolutions[id]) {
      const sols = await getSessionSolutions(id);
      sessionSolutions[id] = sols;
    }
  }

  function statusColor(status: string): string {
    if (status === 'accepted') return 'text-green-600';
    if (status === 'rejected') return 'text-red-600';
    if (status === 'iterating') return 'text-yellow-600';
    return 'text-gray-600';
  }
</script>

<div class="space-y-6">
  <h1 class="text-2xl font-bold text-text">{t(lang, 'dashboard.title')}</h1>

  {#if loading}
    <p class="text-text-muted">Loading...</p>
  {:else}
    <!-- Stats row -->
    {#if stats}
      <div class="grid gap-4 sm:grid-cols-4">
        <div class="rounded-lg border border-gray-200 bg-white p-4 text-center">
          <p class="text-2xl font-bold text-primary">{stats.total_solutions}</p>
          <p class="text-xs text-text-muted">{t(lang, 'stats.solutions')}</p>
        </div>
        <div class="rounded-lg border border-gray-200 bg-white p-4 text-center">
          <p class="text-2xl font-bold text-primary">{stats.total_verified}</p>
          <p class="text-xs text-text-muted">{t(lang, 'stats.verified')}</p>
        </div>
        <div class="rounded-lg border border-gray-200 bg-white p-4 text-center">
          <p class="text-2xl font-bold text-primary">{stats.average_score ?? '—'}</p>
          <p class="text-xs text-text-muted">{t(lang, 'stats.avgscore')}</p>
        </div>
        <div class="rounded-lg border border-gray-200 bg-white p-4 text-center">
          <p class="text-2xl font-bold text-primary">{stats.total_sessions}</p>
          <p class="text-xs text-text-muted">{t(lang, 'stats.sessions')}</p>
        </div>
      </div>
    {/if}

    <!-- Session list -->
    {#if sessions.length === 0}
      <p class="text-text-muted">{t(lang, 'dashboard.empty')}</p>
    {:else}
      <div class="space-y-3">
        {#each sessions as session (session.id)}
          <div class="rounded-lg border border-gray-200 bg-white">
            <button
              class="w-full px-4 py-3 text-left flex items-center justify-between hover:bg-gray-50"
              onclick={() => toggleSession(session.id)}
            >
              <div>
                <p class="font-medium text-text">{session.problem}</p>
                <p class="text-xs text-text-muted mt-1">
                  {new Date(session.created_at).toLocaleDateString(lang)} · {session.solution_count} {t(lang, 'dashboard.solutions')}
                </p>
              </div>
              <span class="text-xs font-semibold {statusColor(session.latest_status)}">{session.latest_status}</span>
            </button>

            {#if expandedSession === session.id && sessionSolutions[session.id]}
              <div class="border-t border-gray-100 px-4 py-3 space-y-2">
                {#each sessionSolutions[session.id] as sol}
                  <a
                    href="/solution?id={sol.solution_id}"
                    class="block rounded border border-gray-100 p-3 hover:bg-gray-50"
                  >
                    <div class="flex justify-between items-center">
                      <span class="text-sm font-medium {statusColor(sol.status)}">{sol.status}</span>
                      {#if sol.confidence_score}
                        <span class="text-xs font-bold text-primary">{sol.confidence_score}/100</span>
                      {/if}
                    </div>
                    <p class="text-xs text-text-muted mt-1 line-clamp-2">{sol.proposal.slice(0, 200)}...</p>
                  </a>
                {/each}
              </div>
            {/if}
          </div>
        {/each}
      </div>
    {/if}
  {/if}
</div>
