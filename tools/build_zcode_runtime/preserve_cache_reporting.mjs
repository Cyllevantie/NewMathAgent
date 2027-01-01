/** Preserve field presence before per-request usage is summed into turn totals. */
import { readFile, writeFile } from "node:fs/promises";

const path = process.argv[2];
if (!path) throw new Error("Expected a bundle path.");
const source = await readFile(path, "utf8");
const conversion = /cacheReadTokens:([\w$]+)\.inputTokens\.cacheRead,cacheWriteTokens:\1\.inputTokens\.cacheWrite/g;
const matches = [...source.matchAll(conversion)];
if (matches.length !== 1) {
  throw new Error(`Expected one usage conversion, found ${matches.length}.`);
}

// Provider adapters can synthesize zeros. At this point raw still identifies explicitly reported fields.
function reported(usage, kind, fields) {
  const count = `${usage}.inputTokens.${kind}`;
  const present = fields.map(field => `typeof ${usage}.raw?.${field}==="number"`).join("||");
  return `${count}!==0||${present}?${count}:void 0`;
}

const [, usage] = matches[0];
const read = reported(usage, "cacheRead", [
  "cache_read_input_tokens", "prompt_tokens_details?.cached_tokens", "prompt_cache_hit_tokens",
  "input_tokens_details?.cached_tokens", "cachedContentTokenCount", "total_cached_tokens",
]);
const write = reported(usage, "cacheWrite", ["cache_creation_input_tokens"]);
// Keep explicit prompt cache hits through schema parsing and normalize them to the same token totals.
const details = /prompt_tokens_details:([\w$]+)\.object\(\{cached_tokens:/g;
const fallback = /(\w+)\.prompt_tokens_details\)==null\?void 0:(\w+)\.cached_tokens\)!=null\?(\w+):0/g;
if (!details.test(source) || !fallback.test(source)) {
  throw new Error("Chat completions usage adapter missing.");
}
const patched = source
  .replace(details, "prompt_cache_hit_tokens:$1.number().nullish(),$&")
  .replace(fallback, "$1.prompt_tokens_details)==null?void 0:$2.cached_tokens)!=null?$3:($1.prompt_cache_hit_tokens??0)")
  .replace(conversion, () => `cacheReadTokens:${read},cacheWriteTokens:${write}`);
await writeFile(path, patched, "utf8");
