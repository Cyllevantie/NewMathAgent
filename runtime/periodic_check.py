"""NewMathAgent Web 驱动 · 只读巡检脚本（单次快照）。

用法：
    python runtime/periodic_check.py            # 打印一次完整快照（阶段/控制台/串题残留/产物时间戳）
    python runtime/periodic_check.py --line     # 只打一行紧凑快照（供每分钟 cron/loop tick 用）

用途：手动查一下"现在跑到哪、在干嘛"，或作为定时巡检的被调方。
输出读取服务器 /api/state（127.0.0.1:8901，端口可 --port 改），不改任何东西。

「串题残留」检查：把整段流水线日志（所有阶段 agent 的工具/思考/报告文本）按词表粗扫，
看是否泄漏了【上一个/其它赛题】的领域词 —— 换题回归纪律的 cheap 哨兵。
注意：
  * 词表住在 config/leak_words.json（{"leak_words": [...]}），只在换题后更新：
    把"刚跑完的上一题"的领域词追加进去；**当前题自己的领域词绝不加入**，
    否则每次巡检都会把合法的本题讨论报成串题。
  * 是启发式关键词命中，不是语义判断；真串题可能绕开词表，仅作第一道快筛。
"""
import argparse, json, time, datetime, os, urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LEAK_WORDS_REL = "config/leak_words.json"


def load_leak_words(root=PROJECT_ROOT):
    """读 config/leak_words.json 的 leak_words；缺失/不可读时返回空表。

    只放**历史旧题**的领域词。当前题自己的领域词绝不加入 —— 否则本题的合法讨论
    会被每次巡检报成串题（与子串误报同类）。
    """
    try:
        data = json.loads((Path(root) / LEAK_WORDS_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return []
    words = data.get("leak_words") if isinstance(data, dict) else None
    if not isinstance(words, list):
        return []
    return [w for w in words if isinstance(w, str) and w.strip()]


def fetch(port):
    url = f"http://127.0.0.1:{port}/api/state"
    with urllib.request.urlopen(url, timeout=8) as r:
        return json.load(r)

def snapshot(port=8901, line_only=False):
    try:
        d = fetch(port)
    except Exception as e:
        print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] ERR 服务器不可达: {e}")
        return
    now = datetime.datetime.now().strftime("%H:%M:%S")
    cur = d.get("cur"); run = d.get("running"); el = d.get("elapsed_total")
    st = {k: v for k, v in d["stages"].items() if v not in ("idle",)}
    log = d.get("log") or []
    logtxt = "\n".join(log)
    hits = [w for w in load_leak_words() if w in logtxt]
    last = log[-2:] if log else []
    if line_only:
        act = (last[-1][:90] if last else "")
        resid = ("有:" + ",".join(hits)) if hits else "无"
        print(f"[{now}] cur={cur} running={run} elapsed_s={el} | {act} | 串题残留:{resid}")
        return
    print(f"time: {now}   running: {run} | cur: {cur} | elapsed_s: {el}")
    print("stages:", st)
    print("log最近2:")
    for l in last:
        print("  ", l[:200])
    print("串题残留词:", hits if hits else "无")
    # 关键产物时间戳（存在才列）
    root = str(PROJECT_ROOT)  # 项目根 = new math agent
    for rel in ("paper/main.pdf", "reports/FORMAT_REPORT.md", "MATH_PROOF_REPORT.md",
                "reports/VERIFY_REPORT.md", "reports/DEMO_REPORT.md"):
        p = os.path.join(root, *rel.split("/"))
        if os.path.exists(p):
            mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%m-%d %H:%M")
            print(f"  产物 {rel}: {os.path.getsize(p)}B  {mt}")
        else:
            print(f"  产物 {rel}: (未出)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8901)
    ap.add_argument("--line", action="store_true", help="只打一行紧凑快照（供定时巡检用）")
    a = ap.parse_args()
    snapshot(a.port, line_only=a.line)
