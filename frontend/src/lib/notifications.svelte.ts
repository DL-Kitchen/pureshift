let items = $state<{ id: string; message: string; type: string }[]>([]);

export function getNotifications() {
  return items;
}

export function notify(message: string, type: string = 'info') {
  const id = crypto.randomUUID();
  items.push({ id, message, type });
  setTimeout(() => {
    const idx = items.findIndex((n) => n.id === id);
    if (idx >= 0) items.splice(idx, 1);
  }, 5000);
}
