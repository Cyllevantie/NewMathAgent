# Citation Check Report

来源：`<repo>/workspaces/26_a_3_20261218_051554_54791e/work/paper/references.tex`；检查器：`lib/validators/check_citations.py`。

## Summary

| 状态 | 条数 |
|---|---|
| VERIFIED | 9 |
| MISMATCH | 0 |
| NOT_FOUND | 0 |
| RETRACTED | 0 |
| UNVERIFIED | 1 |

## Entries

| bibitem key | 状态 | DOI | 证据 |
|---|---|---|---|
| `norouzi2017time` | VERIFIED | 10.1007/s11590-015-0996-y | Crossref: Modified particle swarm optimization in a time-dependent vehicle routing problem: minimizing fuel consumption (2016) |
| `ghannadpour2016multi` | VERIFIED | 10.5220/0005657900920099 | Crossref: Multi-Objective Vehicle Routing Problem with Time Windows and Fuel Consumption Minimizing (2016) |
| `barkaoui2015customer` | VERIFIED | 10.1016/j.asoc.2015.06.035 | Crossref: Customer satisfaction in dynamic vehicle routing problem with time windows (2015) |
| `kucharska2019dynamic` | VERIFIED | 10.3390/sym11040546 | Crossref: Dynamic Vehicle Routing Problem—Predictive and Unexpected Customer Availability (2019) |
| `chen2025carbon` | VERIFIED | 10.63887/jeti.2025.1.8.49 | Crossref: 碳配额交易机制下带模糊时间窗的低碳物流配送路径优化模型与算法 (2025) |
| `zhou2024coldcarbon` | VERIFIED | 10.12677/orf.2024.143351 | Crossref: Research on Cold Chain Logistics Distribution Path Optimization Considering Carbon Emission and Time Window Constraints (2024) |
| `sun2025heterogeneous` | VERIFIED | 10.12677/mos.2025.145379 | Crossref: Research on the Vehicle Routing Optimization with Heterogeneous Fleet for Simultaneous Delivery and Pickup in Cold Chain (2025) |
| `yang2025green` | VERIFIED | 10.62989/jcssr.2025.2.4.13 | Crossref: 绿色物流视角下城市配送系统优化路径研究 (2025) |
| `pang2025ga` | VERIFIED | 10.12677/mse.2025.144092 | Crossref: Logistics Vehicle Routing Optimization Model Based on Genetic Algorithm (2025) |
| `ai_tool_zcode_hy4flash_20261218` | UNVERIFIED | — | 无 DOI；打开链接/专利页人工核验 |

## 处理规则

- `VERIFIED`：Crossref 存在，标题、第一作者、年份与 `\bibitem` 原文匹配；
- `MISMATCH`/`NOT_FOUND`/`RETRACTED`：⑨ 修正或删除，不能用模型记忆补 DOI/页码；
- `UNVERIFIED`：外部源失败或条目无 DOI/网址，保留但标未核验，人工打开链接核验；
- 无 DOI 的专利、网址、标准、软件条目逐条打开链接核验，不因无 DOI 判错。
