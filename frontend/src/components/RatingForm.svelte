<script lang="ts">
  import { rateSolution } from '../lib/api';
  import { notify } from '../lib/notifications.svelte';
  import { t, type Locale } from '../i18n';

  interface Props {
    solutionId: string;
    lang?: Locale;
    onrated?: () => void;
  }
  let { solutionId, lang = 'en', onrated }: Props = $props();

  let score = $state(0);
  let hoverScore = $state(0);
  let review = $state('');
  let submitting = $state(false);
  let submitted = $state(false);

  async function handleSubmit() {
    if (score === 0) return;
    submitting = true;
    try {
      await rateSolution(solutionId, score, review);
      submitted = true;
      notify(t(lang, 'notify.rated'), 'success');
      onrated?.();
    } catch {
      notify(t(lang, 'notify.error'), 'error');
    } finally {
      submitting = false;
    }
  }
</script>

{#if submitted}
  <p class="text-sm text-green-600 font-medium">Thank you for your rating!</p>
{:else}
  <div class="space-y-3">
    <div class="flex gap-1">
      {#each [1, 2, 3, 4, 5] as star}
        <button
          class="text-2xl transition-colors {star <= (hoverScore || score) ? 'text-yellow-400' : 'text-gray-300'}"
          onmouseenter={() => hoverScore = star}
          onmouseleave={() => hoverScore = 0}
          onclick={() => score = star}
        >
          ★
        </button>
      {/each}
    </div>
    <textarea
      bind:value={review}
      placeholder={t(lang, 'rating.placeholder')}
      rows="2"
      class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary focus:outline-none"
    ></textarea>
    <button
      onclick={handleSubmit}
      disabled={score === 0 || submitting}
      class="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-dark disabled:opacity-50"
    >
      {t(lang, 'rating.submit')}
    </button>
  </div>
{/if}
