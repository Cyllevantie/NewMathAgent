export function parseCsvPreview(text: string, limit = 161, maxCols = 60): { rows: string[][]; truncated: boolean } {
  const rows: string[][] = [];
  let cells: string[] = [];
  let colsTruncated = false;
  let start = text.charCodeAt(0) === 0xfeff ? 1 : 0;
  let quoted = false;
  function addCell(end: number) {
    if (cells.length >= maxCols) {
      colsTruncated = true;
      return;
    }
    const cell = text.slice(start, end);
    cells.push(cell.startsWith('"') && cell.endsWith('"') ? cell.slice(1, -1).replace(/""/g, '"') : cell);
  }
  for (let index = start; index < text.length; index++) {
    const char = text[index];
    if (char === '"' && (quoted || start === index)) {
      if (quoted && text[index + 1] === '"') index++;
      else quoted = !quoted;
    } else if (!quoted && (char === "," || char === "\n" || char === "\r")) {
      addCell(index);
      if (char !== ",") {
        rows.push(cells);
        cells = [];
        if (char === "\r" && text[index + 1] === "\n") index++;
        if (rows.length >= limit) return { rows, truncated: colsTruncated || index + 1 < text.length };
      }
      start = index + 1;
    }
  }
  if (start < text.length || cells.length) {
    addCell(text.length);
    rows.push(cells);
  }
  return { rows, truncated: colsTruncated };
}
