## 13. 独立《AI工具使用详情.pdf》统一生成规范（CUMCM 中文 / APMCM 英文）

当赛事模板要求独立 AI 使用说明（`ai_statement_mode="standalone_pdf"`，即 CUMCM 的 `paper/ai_tools/AI工具使用详情.pdf` 与 APMCM 的 `paper/ai_tools/<problem><team>ai.pdf`）时，**禁止手写简陋一页 `.tex` 应付**——必须先编写结构化事实源 `reports/AI_TOOL_USAGE.json`，再调用统一生成器编译产出六节三线表 PDF：

```bash
python -m lib.validators.make_ai_tools_pdf --root <work目录>
# 英文赛（APMCM）：
python -m lib.validators.make_ai_tools_pdf --root <work目录> --language en
```

### `reports/AI_TOOL_USAGE.json` 结构规范（与 `AI_USAGE_FACTS.json` 严格一致）

```json
{
  "competition": "全国大学生数学建模竞赛（2026 年）",
  "problem": "A 题：<题目名称>",
  "use_date": "2026-09-05 至 2026-09-08",
  "tools": [
    {
      "name": "DeepSeek",
      "version": "DeepSeek-V4.1-Flash-1214",
      "developer": "深度求索（DeepSeek）",
      "access": "命令行与编辑器插件",
      "purpose": "文献题录核对、公式与表格排版、代码框架调试、图表文字与语言润色"
    }
  ],
  "records": [
    {
      "title": "LaTeX 公式排版与符号校核",
      "prompt": "请将推导好的光学效率链方程转为 LaTeX 公式代码，保持原有符号和上下标不变。",
      "equation": "\\eta = \\eta_{\\mathrm{sb}}\\eta_{\\cos}\\eta_{\\mathrm{at}}\\eta_{\\mathrm{trunc}}\\eta_{\\mathrm{ref}}",
      "ai": "输出对应 LaTeX 公式代码并给出变量对齐建议。",
      "member": "逐符号核对下标、单位与推导一致性，修正括号后写入正文。方程本身由队员推导。",
      "adoption": "约 80%",
      "check": "偏导、上下标、括号及量纲与队员手工推导逐项一致"
    }
  ],
  "code_rows": [
    {"part": "数据读取与预处理", "ai": "AI 给出读表框架；队员确认字段与边界处理后固化"},
    {"part": "核心建模与求解器", "ai": "由队员主导建模、算法设计与参数选择；AI 仅辅助调试"},
    {"part": "论文文字与图表", "ai": "队员撰写并逐项核对结果数值；AI 仅辅助排版与语言润色"}
  ],
  "manual_note": "除上述辅助环节外，选题、模型建立、算法设计、参数选择、结果分析与结论均由队员完成，并对每处数值与结果文件逐项核对。"
}
```

### 强校验口径（生成器退出码 2 拦截，交付门禁同步核验）

1. **六节完整结构**：一、基本信息（竞赛与题目表 + 工具/访问/用途表 + 可选使用日期）→ 二、使用原则与范围 → 三、具体使用记录（3–5 条典型记录，固定 `提示词：` / `AI：` / `队员：` 三段）→ 四、采纳与人工核验（`longtable`）→ 五、代码与数据说明（`longtable`）→ 六、人工主导说明。
2. **真实模型披露**：对照 `config/AI_USAGE_FACTS.json` 填写实际模型名称、版本号与底层厂商，**严禁把宿主客户端 `ZCode` 写成工具名或开发机构**。
3. **禁用语拦截**：普通文本字段禁止出现“我”“本参赛队”“使用起止时间”“未保留完整聊天截图”“问题重述”；提示词须写“请……”形式的真实请求而非概述，`队员：` 写人工核对/修改/舍弃。
4. **交付闭环**：`make_ai_tools_pdf` 生成并写入 `paper/ai_tools/AI工具使用详情.pdf`（英文赛为 `paper/ai_tools/<problem><team>ai.pdf` 或 `AI_Usage_Statement.pdf`）；U5 须在收尾阶段将其登记入 `reports/SUBMISSION_MANIFEST.json`，随后由 `lib.delivery` 打包至 `产物/AI使用说明/`。
