// 「🛠 手工修复」面板真跑：⑤ 的 7 条契约缺口、图 spec、soft 建议都必须逐条显示。
// 纯字符串哨兵只能证明“某个函数还在”，钉不住“打开面板后到底渲染了什么” ——
// 2026-10-28 用户看到的正是“只有一条摘要，让去 IMPLEMENTATION_AUDIT.json 里看”。
const fs = require('fs');
const path = require('path');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'lib/web/static/index.html'), 'utf8');

function extract(name) {
  let i = HTML.indexOf('async function ' + name + '(');
  if (i < 0) i = HTML.indexOf('function ' + name + '(');
  if (i < 0) throw new Error('找不到函数 ' + name);
  let depth = 0, started = false;
  for (let j = i; j < HTML.length; j++) {
    if (HTML[j] === '{') { depth++; started = true; }
    else if (HTML[j] === '}') { depth--; if (started && depth === 0) return HTML.slice(i, j + 1); }
  }
  throw new Error('大括号不配平：' + name);
}
function extractConst(name) {
  const s = 'const ' + name + '=';
  const i = HTML.indexOf(s);
  if (i < 0) throw new Error('找不到常量 ' + name);
  const end = HTML.indexOf('\n', i);
  return HTML.slice(i, end < 0 ? HTML.length : end);
}

const nodes = {};
function node(id) {
  return nodes[id] || (nodes[id] = {
    id, style: {}, textContent: '', innerHTML: '',
    querySelectorAll: () => [],
  });
}
global.$ = (id) => node(id);
global.STAGE_NAME = {};
global.openFile = () => {};

const gaps = Array.from({length: 7}, (_, i) => ({
  id: 'GAP-' + (i + 1), evidence: '证据 ' + (i + 1), target: 'code',
  kind: 'GAP', fix: '补契约，不改代码',
}));
const verdictIssues = [
  {id: 'implementation_fidelity_gaps', severity: 'hard', category: 'implementation',
   evidence: '7 条缺口', fix: '补契约'},
  {id: 'figure_spec_scope', severity: 'hard', category: 'data_integrity',
   evidence: '图 spec 量名错', fix: '重出 spec'},
  {id: 'claim_m10_05_sample_in', severity: 'soft', category: 'claim',
   evidence: '样本内未标注', fix: '写作时限定'},
];
let mode = 'old';

global.fetch = async (url) => {
  const u = String(url);
  let body = null;
  if (u.startsWith('/api/hil')) {
    const impl = mode === 'new'
      ? {id: 'implementation_fidelity_gaps', severity: 'hard', category: 'implementation',
         evidence: '7 条缺口', fix: '补契约', details: gaps}
      : {id: 'implementation_fidelity', severity: 'hard', category: 'implementation',
         evidence: '摘要', fix: '按 IMPLEMENTATION_AUDIT.json 的 FAIL 项'};
    body = {stage: 'audit', stage_name: '结果可信度审计', reason: 'implementation_fidelity_failed',
            report: 'RESULT_AUDIT_REPORT.md', attest_default: null,
            issues: mode === 'new' ? [impl, verdictIssues[1]] : [impl]};
  } else if (u.includes('IMPLEMENTATION_AUDIT.json')) {
    body = {text: JSON.stringify({gaps})};
  } else if (u.includes('RESULT_AUDIT_REPORT.verdict.json')) {
    body = {text: JSON.stringify({issues: verdictIssues})};
  }
  return {ok: body !== null, json: async () => body};
};

const code = [extractConst('_esc'), extract('_readReportJson'), extract('_reportRel'),
              extract('openHil')].join('\n');
eval(code);

(async () => {
  for (const m of ['old', 'new']) {
    mode = m;
    nodes.hil_body = undefined;             // 每次都重新取节点，避免上一轮 innerHTML 残留
    await openHil();
    const h = nodes.hil_body.innerHTML;
    for (const w of ['逐条明细', 'GAP-1', 'GAP-7', 'figure_spec_scope',
                     'claim_m10_05_sample_in']) {
      if (!h.includes(w)) throw new Error(m + ' 模式缺少 ' + w);
    }
  }
  console.log('HIL 逐条明细 OK（old 摘要 / new details 两种驱动都过）');
})().catch(e => { console.error(e); process.exit(1); });
