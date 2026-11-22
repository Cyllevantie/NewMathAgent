# 稳健性标量图来源

④ 预声明 supporting claim 的字段授权，⑥执行并验证，⑦只读认证后的值。
本协议只接入 `lib.result_contract.execute` 已登记的有限实数标量，不接入未登记数组、
新主claim或任意JSON，不替代数据科学意义和模型正确性的审查。

## ④ 预授权

使用 `studio.save_claims` 在已有 supporting claim 中写局部 `robustness` 块。
该块显式验证、透传，不手工绕过写入器。

```json
{
  "schema_version": 1,
  "outputs": [{
    "id": "ROB1",
    "source": "results/robust.json",
    "registry": "results/robust-registry.json",
    "fields": {
      "effect": {"pointer": "/effect", "metric_id": "effect", "unit": "h"}
    }
  }]
}
```

把最终 `reports/CLAIMS.json` 作为已有④ v2数据锁的来源之一：
`studio.save_data(..., sources=["reports/CLAIMS.json", ...])`。
锁中保存的真实SHA证明授权已经存在；当前CLAIMS追加授权、当前manifest追加来源或仅填写
owner，均不能补成预授权。④原bundle、manifest与lock在⑥⑦保持只读。

source和registry限定为 `results/` 下相对JSON路径；字段必须声明JSON pointer、
metric_id和单位。primary claim、未知局部版本和未知声明字段均拒绝。

## ⑥ 运行与交付

按 `docs/RESULT_CONTRACT.md` 使用实际 `execute` 运行器。metric必须绑定授权的同一
source、pointer和unit；运行器产出的receipt须属于 `robustness` 阶段，包含实际producer、
共同evaluator、输入与参数快照及通过的validation。不要由agent填写一份替代receipt。

复用 `reports/ROBUSTNESS_OUTPUTS.json`：

```json
{
  "schema_version": 1,
  "outputs": [{
    "id": "ROB1", "kind": "new_result", "claim_id": "R1",
    "source": "results/robust.json", "registry": "results/robust-registry.json",
    "fields": ["effect"]
  }]
}
```

复用 `reports/ROBUSTNESS_EVIDENCE.json`：

```json
{
  "schema_version": 1,
  "measurements": [{
    "claim_id": "R1", "output_id": "ROB1", "field": "effect", "value": 4.0,
    "source": "results/robust.json", "execution_id": "实际execute产生的execution_id"
  }]
}
```

measurement可保留已有baseline、intervention等说明；认证核对value、source和实际execution_id，
不将说明性字段视为独立证据。id和字段登记必须唯一并符合④授权。

## 冻结与适用范围

现有 `DATA_FREEZE` 校验器支持 `robustness_outputs/evidence` 的文件哈希；这些节在一般
工作区仍可不适用。图中实际启用本协议时，使用同一份 `figures/DATA_FREEZE.json`，
`schema_version: 1`、owner为 `6Robustness`，并登记对应claim：

| 现有节 | 必须登记的文件 |
|---|---|
| `source_hash` | `reports/CLAIMS.json`及原数据依赖 |
| `robustness_outputs` | ROBUSTNESS_OUTPUTS、输出JSON、对应registry |
| `robustness_evidence` | ROBUSTNESS_EVIDENCE |

源、输出、registry及冻结依赖均须哈希一致。重新冻结被修改的结果不能修复过期的execute
receipt；重新填写owner也不能替代实际执行和④预授权。

`check_data_freeze.py` 根据figure_map/spec中的实际来源类型，检查可选节是否应启用。
它不新增一层freeze；语义与执行认证由 `lib.visualization.robustness_source` 完成。
其他⑥结果可继续作为报告材料，不因文件存在就自动获得本协议认证。

## ⑦ 绑定

在既有typed empirical literal中使用显式来源类型：

```json
{
  "literal": 4.0, "literal_kind": "empirical", "unit": "h",
  "source": {"source_type": "robustness", "output_id": "ROB1", "field": "effect"}
}
```

来源检查同时核④锁定授权、⑥交付记录、全部冻结依赖、实际execute/validation、当前指标
及measurement。调用方literal的值、形状和单位仍由现有provenance检查核对。
custom面板可把多个分别认证的标量组合成绘图数组；不因此开放一个未登记数组来源。

⑦无权自行批准来源或补签④数据锁。该通道证明授权、运行和交付的一致性，不宣称数据
观测真实性、评价器独立性或科学结论已由哈希证明。
