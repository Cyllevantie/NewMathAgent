/** Route Read through the bundled page renderer when the model accepts images but not PDF files. */
import { readFile, writeFile } from "node:fs/promises";

const path = process.argv[2];
const source = await readFile(path, "utf8");
// Capture the minifier's local names and fail the build if upstream changes the Read contract.
const support = /function ([\w$]+)\((\w+)\)\{return \2\.model\?\.properties\.inputFormat\.supportsPdf===!0\}/g;
const dispatch = /if\(([\w$]+)\((\w+)\)&&([\w$]+)\((\w+)\)\)return await ([\w$]+)\(\{filePath:\2,pages:(\w+)\},\4\);/g;
const render = /(\w+)\.pages===void 0\?await ([\w$]+)\(\1\.filePath,(\w+)\.sizeBytes,(\w+),(\w+)\):await ([\w$]+)\(\1\.filePath,\1\.pages,\3\.sizeBytes,\4,\5\)/g;
const errors = /return ([\w$]+)\(([\w$]+)\.PDF_CONFIGURATION_ERROR,"FileSystemPort is not configured for Read tool\."\)/g;
function unique(pattern) {
  const matches = [...source.matchAll(pattern)];
  if (matches.length !== 1) throw Error("Expected one match for " + pattern + ", got " + matches.length);
  return matches[0];
}
const [, supports, param] = unique(support);
const [, isPdf, file, check, ctx] = unique(dispatch);
const [, input, , stat, trace, context, pages] = unique(render);
const [, fail, code] = unique(errors);
if (supports !== check) throw Error("Read capability check changed");
const unsupported = fail + "(" + code + '.PDF_CONFIGURATION_ERROR,"Use an extracted text source or reports/TASK_CONTRACT.json for this PDF.")';
const format = param + ".model?.properties.inputFormat";
// Keep the normal file checks, page parser, cancellation and size limits. Never silently
// truncate a long problem statement to the first page or mistake PDF bytes for text.
async function renderSmallPdf(read, stat, trace, context, renderPages, error, codes) {
  const invalid = message => error(codes.PDF_INVALID, message);
  if (stat.sizeBytes > 104857600) return invalid("PDF exceeds the 100 MB page renderer limit.");
  const count = await context.pdfDocumentPort?.getPageCount(
    { filePath: read.filePath, trace }, { signal: context.abortSignal },
  );
  if (!Number.isInteger(count) || count < 1 || count > 5) {
    const size = count > 0 ? "This PDF has " + count + " pages." : "Page count unavailable.";
    return invalid(size + ' Read explicit page ranges using pages, e.g. "1-3", or extract text locally.');
  }
  return renderPages(read.filePath, "1-" + count, stat.sizeBytes, trace, context);
}
const fallback = "await (" + renderSmallPdf.toString() + ")(" +
  [input, stat, trace, context, pages, fail, code].join(",") + ")";
const patched = source
  .replace(support, () => "function " + supports + "(" + param + "){return " + format + ".supportsPdf===!0||" + format + ".supportsImage===!0}")
  .replace(dispatch, match => "if(" + isPdf + "(" + file + ")&&!" + check + "(" + ctx + "))return " + unsupported + ";" + match)
  .replace(render, match =>
    context + ".model?.properties.inputFormat.supportsPdf!==!0&&" + input + ".pages===void 0?" +
    fallback + ":" + match);
await writeFile(path, patched, "utf8");
