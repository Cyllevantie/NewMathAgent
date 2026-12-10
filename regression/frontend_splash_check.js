// 把 index.html 的整段 <script> 放到桩 DOM 里**真跑一遍**，验三件事：
//   ① 配置齐了 ⇒ 走 boot 模式，过渡动画之后**才**建 EventSource（主界面起来）
//   ② 没配好  ⇒ 停在 config 模式，**不建** EventSource、**不起**轮询
//      （否则主界面会在配置页后面偷跑：轮询照打、日志照刷，"没配好"就只是个摆设）
//   ③ 配置表单只保留 ZCode provider 档案，测试和保存都采用当前表单值
// 手法：setTimeout/setInterval 换成"收集回调、由测试手动触发" ⇒ "过渡之后"是可测的。
const fs = require('fs');
const path = require('path');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'lib', 'web', 'static', 'index.html'), 'utf8');
// ★ 取**最后一段** <script>：2026-10-16 起 `<head>` 里还有一行主题预绘脚本，
//   主脚本永远是最后一段（同 frontend_id_order_check.js 的处置）。
const SCRIPT = [...HTML.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
const tick = () => new Promise((r) => setImmediate(r));

function makeEnv() {
  const els = {}; let esCount = 0; const intervals = []; const timers = []; const fetches = []; const requests = [];
  const node = (id) => els[id] || (els[id] = {
    id, style: {}, dataset: {}, children: [null], innerHTML: '', textContent: '', value: '',
    className: '', placeholder: '', checked: false, disabled: false,
    _ls: {}, addEventListener(ev, fn) { (this._ls[ev] = this._ls[ev] || []).push(fn); }, focus() {},
    classList: { add() {}, remove() {}, contains: () => false },
  });
  global.document = { getElementById: (id) => (id ? node(id) : null), querySelector: () => null,
                      querySelectorAll: () => [], addEventListener() {} };
  global.window = { open() {} };
  // 浏览器里 `addEventListener(...)` 解析到的是**全局**那个（window 上的）——
  //   桩里必须补上，否则页面上任何顶层 `addEventListener` 都会 "is not defined"
  //   并把整段脚本炸掉（例如 GitHub 标识浮层的 Esc 关闭那个监听器）。
  global.addEventListener = () => {};
  global.EventSource = function () { esCount++; this.onmessage = null; };
  global.setInterval = (fn, ms) => { intervals.push([fn, ms]); return 1; };
  global.setTimeout = (fn, ms) => { timers.push([fn, ms || 0]); return timers.length; };
  global.confirm = () => false;
  global.prompt = () => null;
  global.esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  global.fetch = async (url, options = {}) => {
    fetches.push(String(url));
    requests.push({url:String(url), options});
    const u = String(url);
    if (ENV.failConfig && u.startsWith('/api/model_config') && !u.includes('/test'))
      throw new Error('boom');
    if (u.startsWith('/api/model_config/test'))
      return { ok: true, json: async () => ({ ok: true, ms: 123, reply: '可以', proxy: '🌐 策略=auto' }) };
    if (u.startsWith('/api/model_config'))
      return { ok: true, json: async () => Object.assign({ ok: true }, ENV.cfg) };
    if (u.startsWith('/api/model_profile'))
      return { ok: true, json: async () => ENV.profile };
    if (u.startsWith('/api/browse'))
      return { ok: true, json: async () => ({ ok: true, path: 'C:\\repo', parent: 'C:\\',
                                              dirs: ['a', 'b'], truncated: false }) };
    return { ok: true, json: async () => ({}) };
  };
  global.__runTimers = () => {                    // 跑光所有排队的定时器（含它们新排的）
    for (let i = 0; i < 40 && timers.length; i++) timers.shift()[0]();
  };
  global.__state = () => ({ esCount, intervals, fetches, requests, els, get: node });
  return global.__state;
}

const ENV = { cfg: {}, profile: {} };
let bad = 0;

async function runCase(label, cfg, expectMain, failConfig) {
  ENV.profile = cfg.profile || {};
  ENV.cfg = cfg; ENV.failConfig = !!failConfig;
  const state = makeEnv();
  try {
    new Function(SCRIPT)();
  } catch (e) {
    console.log('✗ [' + label + '] 脚本抛错：' + e.message); bad++; return;
  }
  await tick();                    // 让 boot() 里的 `await fetch(...)` 落地
  await tick();
  global.__runTimers();            // 再跑过渡动画的定时器
  const s = state();
  const mode = s.get('splash').dataset.mode;
  const started = s.esCount > 0;
  // 只看**4000ms 那个状态轮询**：页面上还有个 1 秒的计时器跳字，
  //   它一直都在跑，拿 '有没有 setInterval' 判会永远为真 —— 那就成了摆设。
  const polling = s.intervals.some(([, ms]) => ms === 4000);
  const ok = (started === expectMain) && (mode === (expectMain ? 'boot' : 'config')) && (polling === expectMain);
  console.log((ok ? '✓' : '✗') + ' ' + label.padEnd(12) +
    ' splash.mode=' + String(mode).padEnd(7) + ' 建SSE=' + String(started).padEnd(5) +
    ' 状态轮询=' + (polling ? '有' : '无').padEnd(3) +
    ' 模型框=' + JSON.stringify(s.get('cf_model').value).padEnd(20) +
    ' provider=' + JSON.stringify(s.get('cf_zcode_base').value).padEnd(35) +
    ' 直接进入按钮=' + (s.get('cf_back').style.display||'none'));
  if (!ok) bad++;
  return s;
}

(async () => {
  const profile={ model: 'qwen-test', provider_base_url: 'https://provider.test/v1',
    provider_id: 'provider-test', provider_name: 'Provider Test', api_type: 'openai-chat-completions',
    context_window: 500000, api_key_present: true, api_key_env: 'ZCODE_API_KEY' };
  await runCase('ZCode 已配置', { configured: true, source: 'model_profile', profile }, true);
  await runCase('ZCode 未配置', { configured: false, missing: ['model_profile.json 的 provider.baseUrl'], profile: {} }, false);
  const zcode = await runCase('开屏读取配置', { configured: false, missing: ['凭据'], profile }, false);
  const zcodeFields = zcode
    && zcode.get('cf_model').value === 'qwen-test'
    && zcode.get('cf_zcode_base').value === 'https://provider.test/v1'
    && zcode.get('cf_zcode_api_type').value === 'openai-chat-completions';
  console.log((zcodeFields?'✓':'✗')+' ZCode 配置页显示 provider 档案');
  if(!zcodeFields) bad++;
  const splashScript=SCRIPT.slice(SCRIPT.indexOf('// 开屏页'),SCRIPT.indexOf('// SSE 只负责实时推送'));
  const noLegacy= !splashScript.includes('_cfgKernel')
    && !/Claude|claude|ANTHROPIC|cf_anthropic|cf_base|cf_key|cf_1m/.test(splashScript)
    && !/ANTHROPIC_(BASE_URL|AUTH_TOKEN|MODEL)/.test(HTML);
  console.log((noLegacy?'✓':'✗')+' 开屏只包含 ZCode provider 配置');
  if(!noLegacy) bad++;
  if(zcode){
    zcode.get('cf_model').value='unsaved-qwen';
    zcode.get('cf_zcode_base').value='https://unsaved.provider.test/v1';
    zcode.get('cf_zcode_key').value='unsaved-secret';
    zcode.get('cf_ctx').value='';
    await zcode.get('cf_test').onclick();
    const call=zcode.requests.find(x=>x.url==='/api/model_config/test');
    let body={}; try{ body=JSON.parse(call.options.body); }catch(e){}
    const ok=body.model==='unsaved-qwen'
      &&body.provider_base_url==='https://unsaved.provider.test/v1'
      &&body.provider_id==='provider-test'
      &&body.provider_name==='Provider Test'
      &&body.api_type==='openai-chat-completions'
      &&body.api_key==='unsaved-secret'
      &&body.context_window===null;
    console.log((ok?'✓':'✗')+' ZCode 测试使用未保存表单值并发送默认上下文');
    if(!ok) bad++;
    zcode.get('cf_model').value='saved-qwen';
    zcode.get('cf_zcode_base').value='https://saved.provider.test/v1';
    zcode.get('cf_zcode_api_type').value='anthropic-messages';
    zcode.get('cf_zcode_key').value='saved-secret';
    zcode.get('cf_ctx').value='500000';
    await zcode.get('cf_save').onclick();
    const save=zcode.requests.find(x=>x.url==='/api/model_profile'&&x.options.method==='POST');
    let savedBody={}; try{ savedBody=JSON.parse(save.options.body); }catch(e){}
    const saved=savedBody.model==='saved-qwen'
      &&savedBody.provider_base_url==='https://saved.provider.test/v1'
      &&savedBody.provider_id==='provider-test'
      &&savedBody.api_type==='anthropic-messages'
      &&savedBody.api_key==='saved-secret'
      &&savedBody.context_window===500000;
    console.log((saved?'✓':'✗')+' ZCode 保存发送 provider 档案表单值');
    if(!saved) bad++;

    zcode.get('cf_model').value='';
    zcode.get('cf_zcode_base').value='';
    const testsBefore=zcode.requests.filter(x=>x.url==='/api/model_config/test').length;
    await zcode.get('cf_test').onclick();
    const blankRejected=zcode.requests.filter(x=>x.url==='/api/model_config/test').length===testsBefore
      &&zcode.get('cf_msg').textContent.includes('都要填写');
    console.log((blankRejected?'✓':'✗')+' 空模型或端点时不发送测试请求');
    if(!blankRejected) bad++;
  }
  const s = await runCase('配置端点挂了', {configured:false}, false, true);
  // 配置页上「直接进入」常驻（按钮文案就叫这个）—— 也覆盖"读不到配置状态"那条路
  const notLocked = s && s.get('cf_back').style.display === 'inline-block';
  console.log((notLocked?'✓':'✗') + ' 配置页上"直接进入"常驻：' + (s?s.get('cf_back').style.display:'?'));
  if(!notLocked) bad++;

  // 配置缺失时点击开跑必须返回 provider 配置页，不能向 /api/start 发起调用。
  {
    const state=makeEnv(); ENV.failConfig=false; ENV.cfg={configured:false,missing:['模型密钥']};
    new Function(SCRIPT)();
    await tick(); await tick();
    await state().get('start').onclick();
    const blocked=state().get('splash').dataset.mode==='config'
      &&!state().requests.some(x=>x.url==='/api/start')
      &&state().get('cf_msg').textContent.includes('请先填写 provider 配置');
    console.log((blocked?'✓':'✗')+' 缺少 ZCode 配置时不启动建模链');
    if(!blocked) bad++;
  }

  // boot 模式（配好了直接进）下不该显示「直接进入」—— 那时没有配置页
  {
    const s2 = makeEnv(); ENV.failConfig = false;
    ENV.cfg = { configured:true };
    new Function(SCRIPT)();
    await tick(); await tick();
    const shown = s2().get('cf_back').style.display || 'none';
    const ok2 = shown === 'none';
    console.log((ok2?'✓':'✗') + ' boot 模式下不显示「直接进入」：' + shown);
    if (!ok2) bad++;
  }
  console.log(bad ? ('★ ' + bad + ' 例不符') : 'ZCode 配置、测试和启动门控符合预期（含不锁死）');
  process.exit(bad ? 1 : 0);
})();
