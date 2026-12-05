# 结果引用与独立校验

配置 `config/result_contract.json` 存在，或当前结果显式声明 `experiment` 时，⑤ 结果审计与 ⑪ 成稿终审要求本协议。普通结果可登记保存的数值并独立校验；主结论或强声明需要运行事实时，使用下述 `experiment` 执行协议。输入版本变化遵守 `WORKFLOW_RELIABILITY.md` 的失效规则。

## 生产与刷新（编码、稳健性阶段）

保存机器可读输出后写 results/metric-spec.json：schema_version=1，problem_id、run_id 标识当前题与批次；inputs 列出题面、数据，scripts 列出生产脚本；metrics 每项提供 id（英文小写起头）、label、unit、scenario、source（JSON相对路径）、pointer（如 /objective）、precision（0至12）。一项指标一个稳定ID，区分训练/样本外、利润/损失、可行解/最优值。统计量及单位换算在生产代码保存，不由写作阶段心算。

运行 `python -m lib.result_contract build` 生成 `results/registry.json`，记录输入/脚本/来源哈希、原值和统一四舍五入显示值。`build` 只登记数值；独立校验用 `validate`，需要运行事实用 `execute`。生成物变化后重新登记；已启用 `experiment` 的结果须重新执行才有对应当前输入的运行回执。

写 results/validation-spec.json：schema_version=1，kind，inputs（包含全部指标输入与来源及校验器依赖），checks_required（非空检查ID列表）。

- kind=linear：另给 problem、solution JSON路径。problem含 c、lower、upper（无界项null）、integer_indices、constraints（id,a,sense=le/ge/eq,rhs）。solution含 x、objective。独立重算每条约束、整数性和目标，不调用求解器；该线性规格需按已审核模型独立整理，不从求解器状态反推“通过”。
- kind=custom：另给 script Python路径、可选timeout_seconds（1至300）。脚本从原始数据与最终解独立计算约束/残差/目标，输出 JSON {"checks":[{"id":"...","passed":true,"evidence":"实际重算值与容差"}]}。禁止只转述 solver.success 或调用原求解器的同一检查函数；外部辅助模块也列入inputs。不得修改声明输入。此程序运行不提供操作系统沙箱，使用项目信任的校验脚本。

运行 python -m lib.result_contract validate，失败保持FAIL，不把数值不一致改成通过。可行性检查不证明全局最优，也不证明模型符合题意；非收敛解的排序不证明风险或相关性机制。结果审计仍需检查统计设计、求解界和结论强度。

## 主结论与强声明的执行证据

主比较先确定读者要判断的动作或效应。在设计的共同条件下选择可实施、足以解释结果的主基线。两臂共享评估对象、目标量及单位、评估器和决策时点能取得的信息。改变信息预算本身时，按每一预算内的共同条件比较，跨预算差异另标情景。每个主比较保留一个会使原解释失败的反例或边界，只有确实会改变题面决策时才增加情景轴。

闭合/重构、预测外测、干预效果分别由各自证据支持。仿真和固定超参留出结果保留它们的实际对象、条件和拟合边界。拥有共同评估回执也要核对评估结果支持的是哪一种主张。

在指标规格的 `experiment` 中声明设计，再由 `execute` 运行生产与共同评估器。范围限于 `importance=primary|strong`；普通描述沿用数值登记。支持 CSV 和由对象行组成的 JSON 数组、一个共同的 `kind=custom` 校验器。

各方案使用独立的参数、指标规格、校验规格和输出路径。先保留基线，再运行候选；候选不得覆盖基线依赖的输入、规格或输出，否则基线回执失效。

```bash
python -m lib.result_contract execute --spec results/base-metric-spec.json --registry results/baseline-registry.json
python -m lib.result_contract execute --spec results/candidate-metric-spec.json --registry results/registry.json
python -m lib.result_contract audit
```

指标规格保留前述顶层字段，并加入以下 `experiment`。`producer` 的首项是已列入顶层 `scripts` 的 Python 文件；参数文件是 JSON 对象。相对路径以项目根解析。

```json
{
  "experiment": {
    "schema_version": 1,
    "importance": "primary",
    "time_mode": "temporal",
    "parameters": "code/candidate-params.json",
    "producer": [
      "code/producer.py", "--fit", "{partition:fit}",
      "--select", "{partition:select}", "--parameters", "{parameters}",
      "--out", "{metric:score}"
    ],
    "validation_spec": "results/candidate-validation-spec.json",
    "decision_at": 5,
    "partitions": {
      "fit": {
        "source": "data/history.csv", "role": "fit",
        "time_column": "time", "case_column": "case_id", "start": 1, "end": 3
      },
      "select": {
        "source": "data/history.csv", "role": "select",
        "time_column": "time", "case_column": "case_id", "start": 4, "end": 5
      },
      "evaluation": {
        "source": "data/evaluation.csv", "role": "evaluate",
        "time_column": "time", "case_column": "case_id", "start": 6, "end": 7
      }
    },
    "evaluator": {
      "partition": "evaluation",
      "argv": ["--evaluation", "{partition:evaluation}", "--result", "{metric:score}"]
    },
    "experimental_unit": "case_id",
    "resampling_unit": "day",
    "source_kind": "predicted",
    "comparison": {
      "baseline_registry": "results/baseline-registry.json",
      "allowed_changes": ["alpha"],
      "held_fixed": ["capacity"]
    }
  }
}
```

基线省略 `comparison`；候选用它引用保留的基线登记。`allowed_changes` 与 `held_fixed` 是参数 JSON 的顶层键，二者互斥；实际新增、删除或改值的键必须属于 `allowed_changes`，`held_fixed` 的键须在两份参数中存在且值相同。

显式声明 `time_mode=temporal|static`。时序模式 `temporal` 的分区使用闭区间 `[start,end]` 选择实际行；时间使用一致的数值尺度或 ISO 时间，`decision_at` 是问题的决策/回放时点。运行器计算实际行的时间上下界，要求拟合与选参分区的实际最大时间均不晚于 `decision_at`；评估分区可以位于之后。

静态模式 `static` 提供每份源文件的全部行，分区只需 `source`、`role`、`case_column`；不填写 `decision_at` 或分区的 `time_column/start/end`。例如 `"evaluation":{"source":"data/cases.csv","role":"evaluate","case_column":"case_id"}`。需要拟合/选参分区时，提供已实际拆分的 CSV/JSON 文件；该模式不提供随机划分器，也不认证未来信息边界。

两种模式的 `experimental_unit`、`resampling_unit` 都必须是在每个分区实际存在且非空的列。

`producer` 必须通过完整 argv 项接收 `{parameters}` 及每个拟合、选参分区的 `{partition:名称}`；共同评估器通过 `evaluator.argv` 接收评估分区和全部指标来源。`{metric:指标ID}` 解析为该指标的输出文件。同一 argv 项只支持一个完整占位符。运行器把实际选中的行和参数副本写入临时文件，并把这些路径传给相应进程。

共同评估器沿用 `validation-spec.json` 的 `script`、`inputs`、`checks_required` 与超时规则；`inputs` 列齐原始数据、最终解及校验依赖。校验结果随实际 argv 和快照嵌入同一 `registry.execution`，不另建运行台账。默认生产超时为 120 秒，`experiment.timeout_seconds` 可设为 1 至 300 秒。

### 运行事实与设计声明

运行器生成 `execution_id`、墙钟起止时间、实际 argv、输入/脚本/参数哈希、解析后的参数值、实际分区行数、case ID 多重集/顺序摘要、重复数量及共同评估器回执；时序模式另记录实际分区上下界。agent 只声明设计；规格内自填的运行 ID、时间戳或拟合截止值不替代这些事实。

`workflow_run_id`、阶段和题目输入摘要来自驱动传入的上下文；`execution_id` 标识一次实际生产执行。续跑产生新的 workflow ID 时，输入、程序和输出均未变化的执行回执仍可使用。`build` 仅保留已有回执，不刷新其 ID、时间或观察结果。

可比性检查核对基线当前有效、题目标识及适用模式一致、时序模式的决策时点一致、实际共同评估器哈希/argv 模板/评估输入版本一致、实际评估行与 case ID 重复次数一致、实验/重抽样单位一致，同名指标的单位一致，以及参数变化符合声明。相同行数或自报同名评估器不能替代这些证据。

拟合与选参分区使用相同的稳定名称，逐分区核对角色、实际行数、行内容摘要、case ID 多重集与顺序、实际时间上下界及单位。请求窗口写法不同但提供的数据完全相同时仍可比较。当前比较协议只允许声明的参数键变化；改变实际拟合/选参数据的实验另行报告，不认证为同条件比较。

`source_kind=observed|allocated|fitted|predicted|oracle` 表示设计声明的来源语义。回执只证明实际提供了哪些文件与分区，不认证观测数据真伪，也不证明脚本只读取这些文件；执行使用项目信任的脚本，不提供操作系统沙箱。拟合/选参规则、评估器独立性和结论解释仍由领域审查核对。

### 覆盖与复用

`audit` 的现有 report/gate 输出包含 `result_execution` 覆盖状态：无 `experiment` 的记录为 `NOT_APPLICABLE`；启用但缺回执或版本不支持为 `UNVERIFIED`；已证实的输入、时间、配对或参数不一致为 `FAIL`；当前运行事实与声明相符才为 `PASS`。不支持的强声明保持未验证。独立数值或校验已失败时，整体结果保持 `FAIL`，不会被执行项的 `UNVERIFIED` 降级。

生产进程失败、校验失败或输入/输出在执行中改变时，不发布新的通过回执。保留的执行记录只认证它原来对应的输入；输入、参数、程序、分区或结果改变后，重新 `build` 不恢复认证，须按设计重新执行。

在 `reports/CLAIMS.json` 既有 `evidence_refs` 中引用登记文件、指标 ID 与对应 `execution_id`，保留图数据的 bundle/字段引用。`DATA_MANIFEST` 沿用既有 `sources`、`statistics` 引用登记结果，报告沿用 `RESULTS_REPORT`/稳健性结果；运行事实只保存在 `registry.execution`。审查逐条核对主结论引用是否落到该次执行，文件引用本身不证明结论成立。

## 写作与审查

写作运行 python -m lib.result_contract export，生成 paper/result-values.tex 与 result-values.json。在导言区引入 result-values.tex，并用 \ResultValue{指标ID} 引用核心数值。单位及情景须与registry一致。缺ID报错，修改引用文件会使审计失败。正文所有手写数值仍需人工对照；文件一致性不证明每处正文已使用宏。

结果审计只读运行 python -m lib.result_contract audit；⑪ 成稿终审另加 --rendered。检查来源哈希、覆盖范围、校验结果及引用文件；审查不替编码阶段补登记。所有检查仍需领域审核：自定义校验器独立性和覆盖是否充分不能单凭JSON证明。
