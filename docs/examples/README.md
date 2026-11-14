# 问题契约示例

这里的 JSON 是**可提交的示例数据**，不是运行时输入：

- 运行时契约由 ④ 写 `reports/PROBLEM_CONTRACT.json`，`reports/` 不进 git；
- 本目录的 `PROBLEM_CONTRACT_2026A.json` 是 2026A 的示例快照，供阅读/复用；
- 检查器只读 `reports/PROBLEM_CONTRACT.json`，不会读本目录；
- 回归测试不依赖本目录（测试用 `regression/fixtures/problem_contracts/` 的合成题）。

换题时复制一份到 `reports/PROBLEM_CONTRACT.json` 再改，不要直接改这里的示例。
