# ⑯ 浏览器交互探针

页面完成后，从本题已有数值结果里选一个会改变主要可见数值的控件，并写 `demo/BROWSER_PROBE_SPEC.json`。下面以输入框和两个已核验的 JSON 值为例，路径和控件按本题实际填写。

```json
{
  "schema_version": 1,
  "case": {
    "control": "#input-level",
    "event": "input",
    "value": "5",
    "output": "#visible-value",
    "expected": {
      "source": "results/demo-cases.json",
      "before": "/cases/default/value",
      "after": "/cases/level5/value",
      "atol": 0.000001
    }
  }
}
```

- `control` 和 `output` 各匹配一个可见元素。让 `output` 指向显示数值的单独元素，单位与说明放在它旁边。前后值用页面显示的单位，并按显示精度选择绝对容差。
- `event` 与页面实际绑定一致。滑块可用 `input`，只监听提交事件的选择器用 `change`，按钮用 `click`。前两种用字符串 `value` 指定非默认值，`click` 无需指定值。
- `expected.source` 指向已存在的 `results/*.json` 或 `code/outputs/*.json`（也允许子目录）。用 JSON Pointer 取实际默认状态及操作后状态，前后期望值在给定容差下应能区分。

调试可运行 `python -m lib.delivery demo-probe`，正常流水线由驱动在⑯结束时复验。执行器在带独立浏览器配置的临时副本上触发事件，读取变化前与变化后稳定的实际显示值，再用原始交付 HTML、声明、证据与探针的哈希签收 `demo/BROWSER_PROBE.json`。页面自测、逐项交互检查和截图仍各按⑯说明执行。

无法启动浏览器或看不到本次完成标记时，浏览器探针记 `UNVERIFIED`。可以观测到交互未更新或与冻结结果不符时，记 `FAIL`。无演示时记 `NOT_APPLICABLE`。正式包中声明了交互探针的 Demo，须有对当前包内 HTML 有效的 `PASS` 回执。
