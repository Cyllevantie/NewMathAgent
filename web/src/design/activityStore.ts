type ActivityEntry = { id: number; time: string; message: string };

const listeners = new Set<() => void>();
let items: ActivityEntry[] = [];
let nextId = 0;

export function recordActivity(message: string) {
  const redacted = message
    .replace(/\b(?:https?|wss?):\/\/[^\s，。]+/gi, "[接口地址]")
    .replace(/\b(?:sk-[\w-]+|Bearer\s+[^\s,;]+)\b/gi, "•••")
    .replace(/\b(?:api[_ -]?key|authorization|token|secret|password)\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)/gi, "[凭据已隐藏]")
    .replace(/[\r\n]+/g, " ")
    .slice(0, 240);
  const time = new Date().toLocaleTimeString([], { hour12: false });
  if (items[0]?.message === redacted && items[0].time === time) return;
  items = [{ id: ++nextId, time, message: redacted }, ...items.slice(0, 29)];
  for (const listener of listeners) listener();
}

export function subscribeToActivity(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

export function recentActivity() {
  return items;
}
