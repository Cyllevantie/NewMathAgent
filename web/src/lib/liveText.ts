/** Longest suffix of `previous` that is also a prefix of `text` (live buffer-front truncation). */
export function suffixPrefixOverlap(previous: string, text: string): number {
  const probeLen = Math.min(64, text.length, previous.length);
  if (probeLen < 16) return 0;
  const probe = text.slice(0, probeLen);
  let index = previous.lastIndexOf(probe);
  while (index >= 0) {
    const overlap = previous.length - index;
    if (overlap >= 200 && overlap <= text.length && text.startsWith(previous.slice(index))) {
      return overlap;
    }
    index = previous.lastIndexOf(probe, index - 1);
  }
  return 0;
}
