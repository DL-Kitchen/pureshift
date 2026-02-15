<script lang="ts">
  import { getNotifications } from '../lib/notifications.svelte';

  const notifications = getNotifications();

  function bgColor(type: string): string {
    if (type === 'success') return 'bg-green-600';
    if (type === 'error') return 'bg-red-600';
    return 'bg-primary';
  }
</script>

<div class="fixed top-4 right-4 z-50 flex flex-col gap-2">
  {#each notifications as notif (notif.id)}
    <div
      class="rounded-lg px-4 py-3 text-sm text-white shadow-lg transition-all {bgColor(notif.type)}"
    >
      {notif.message}
    </div>
  {/each}
</div>
