/** Longest suffix of `previous` that is also a prefix of `text` (live buffer-front truncation).
 *  Terminates in bounded O(n) steps: `lastIndexOf(probe, -1)` still returns 0 when probe starts at 0,
 *  so index === 0 must break instead of re-searching from a negative offset. */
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
    if (index === 0) break;
    index = previous.lastIndexOf(probe, index - 1);
  }
  return 0;
}
