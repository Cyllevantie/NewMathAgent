/** Only the observed DevEco overload messages can enter the native request retry loop.
 * Leave authentication, balance errors, stream commit rules and cancellation to ZCode. */
export function nmaProviderDelay(status, message) {
  if (typeof message !== "string") return 0;
  if (status === 403 && /^DevEco Code:\s*New session request rate exceeded\b/i.test(message)) return 60000;
  if (status === 406 && /^DevEco Code:\s*The model is currently under high demand\..*position \d+ of the queue\b/i.test(message)) return 30000;
  return 0;
}

export function installProviderBackoff(source) {
  const auth = /return ([\w$]+)===401\|\|\1===403\?\{code:[\w$]+\.ProviderNotConfigured,message:([\w$]+),reason:[\w$]+\.AuthFailed,/g;
  const limited = /([\w$]+)===429\?(\{code:[\w$]+\.ModelRateLimited,message:([\w$]+),reason:[\w$]+\.RateLimited,retryReason:[\w$]+\.RateLimited,retryable:!0,retryAfterMs:([\w$]+),statusCode:\1\})/g;
  const a = [...source.matchAll(auth)], r = [...source.matchAll(limited)];
  if (a.length !== 1 || r.length !== 1 || a[0][1] !== r[0][1] || a[0][2] !== r[0][3] ||
      r[0].index < a[0].index || r[0].index - a[0].index > 1500) throw Error("Unknown provider classifier");
  const [, status, result, message, retry] = r[0];
  const delay = nmaProviderDelay.toString().replace(/\r\n/g, "\n");
  const branch = "const __nmaDelay=nmaProviderDelay(" + status + "," + message + ");" +
    "if(__nmaDelay)return" + result.replace("retryAfterMs:" + retry, "retryAfterMs:" + retry + "??__nmaDelay") + ";";
  // An OpenAI-compatible error can omit a business code. Pass just its message to the same
  // classifier when it matches, before the general HTTP fallback discards that information.
  const raw = /function [\w$]+\(([\w$]+),([\w$]+),[\w$]+\)\{let ([\w$]+)=[\w$]+\(\1\),([\w$]+)=[\w$]+\(\3\)(?=;if\(\4\)return [\w$]+\(new [\w$]+\(\{providerCode:\4\.providerCode)/g;
  const inputs = [...source.matchAll(raw)];
  if (inputs.length !== 1) throw Error("Unknown HTTP failure adapter");
  const [adapter, , httpStatus, body] = inputs[0];
  const text = "(" + body + "?.error?.message??" + body + "?.message)";
  const fallback = "??(nmaProviderDelay(" + httpStatus + "," + text + ")?{providerMessage:" + text + "}:void 0)";
  return source.replace(a[0][0], () => branch + a[0][0])
    .replace(adapter, () => delay + "\n" + adapter + fallback);
}
