const fs = require('fs');
const path = require('path');
const HTML = fs.readFileSync(path.join(__dirname, '..', 'lib', 'web', 'static', 'index.html'), 'utf8');

function extract(name) {
  const i = HTML.indexOf('function ' + name + '(');
  if (i < 0) throw new Error('missing ' + name);
  let depth = 0;
  for (let j = i; j < HTML.length; j++) {
    if (HTML[j] === '{') depth++;
    else if (HTML[j] === '}' && --depth === 0) return HTML.slice(i, j + 1);
  }
  throw new Error('unbalanced ' + name);
}

if (!HTML.includes('stageUsageBadge((st&&st.cost_by_stage?st.cost_by_stage[id]:null)||null)')) {
  throw new Error('renderStages does not use per-stage usage data');
}

const stageUsageBadge = new Function(extract('stageUsageBadge') + '; return stageUsageBadge;')();
const mixed = stageUsageBadge({
  calls: 3, cost_reported_calls: 2, tokens_reported_calls: 2,
  priced_cost_calls: 2, cost_usd_total: 0.123456,
  total_tokens: 1290, input_tokens: 1234, output_tokens: 56,
});
if (!mixed.includes('估算费用 $0.1235 · 2/3')) throw new Error('partial cost coverage is not visible');
if (!mixed.includes('按价格表估算费用 2 次')) throw new Error('price-table estimates are not explained');
if (!mixed.includes('Token 用量已知 2/3 次')) throw new Error('token coverage is not visible');
if (!mixed.includes('总量 1,290 token，输入 1,234 token，输出 56 token')) {
  throw new Error('token totals are missing');
}

const unpriced = stageUsageBadge({
  calls: 1, cost_reported_calls: 0, tokens_reported_calls: 1,
  total_tokens: 700, input_tokens: 0, output_tokens: 0,
});
if (!unpriced.includes('费用未估算 · 0/1')) throw new Error('missing price data is not identified');
if (!unpriced.includes('总量 700 token')) throw new Error('available aggregate tokens are missing');
if (stageUsageBadge(null) !== '') throw new Error('stages without calls should not show a badge');

console.log('stage cost badge reports source, partial and missing cost data');
