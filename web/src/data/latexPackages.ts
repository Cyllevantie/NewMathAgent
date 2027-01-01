/* Optional LaTeX packages shown in the new-session wizard and workspace settings (backend validates the same ids). */

export interface LatexPackageOption {
  id: string;
  label: string;
  packageName: string;
  description: string;
  category: string;
  requires?: string[];
  /** When in real paper writing this package fits the content. */
  when?: string;
  /** Exact command / wrapper signature for writers and in-app display. */
  usage?: string;
  /** Scope quota limit. */
  limits?: string;
}

export const LATEX_PACKAGE_OPTIONS: LatexPackageOption[] = [
  {
    id: "microtype", label: "microtype 微排版", packageName: "microtype",
    description: "字距与标点微调，段落更匀、更少 Overfull，几乎零成本。",
    category: "版面与字体", when: "所有论文自动受益，正文无需改写任何命令。",
    usage: "加载即生效，正文无需写任何 microtype 命令。", limits: "自动生效",
  },
  {
    id: "setspace", label: "setspace 行距控制", packageName: "setspace",
    description: "统一行距宏包；美赛 MCM 控制整体 1.25 倍行距，亚太 APMCM 与中文国赛保持各自官方标准行距。",
    category: "版面与字体", when: "美赛 MCM 需要规整 1.25 倍行距时自动生效；APMCM（1.38 倍）与国赛（刚性行距）均保留模板校准。",
    usage: "中文赛自动保留模板刚性行距，禁止在正文写 \\setstretch。", limits: "禁正文内改行距",
  },
  {
    id: "mathtools", label: "mathtools 公式扩展", packageName: "mathtools",
    description: "dcases 条件公式、声明式算子、aligned 等式组与跨行对齐扩展；自动替代基础 amsmath。",
    category: "数学表达", when: "分段函数（分段电价/惩罚/目标函数）、带条件注记的公式、多行大括号约束组。",
    usage: "\\begin{dcases} ... \\end{dcases}", limits: "分段函数优先",
  },
  {
    id: "unicode-math", label: "unicode-math 数学字体", packageName: "unicode-math",
    description: "统一 Times 风格数学字体（TeX Gyre Termes Math），让斜体变量与 Times 正文协调。",
    category: "数学表达", when: "追求正文字体与公式字母字形一致的数学类论文；向量粗体配合 bm。",
    usage: "仅选本包用 \\symbf{\\theta}。同选 bm 可用 \\bm{\\theta}，模板会自动映射。", limits: "按当前选项统一向量字形",
  },
  {
    id: "bm", label: "bm 粗体向量/矩阵", packageName: "bm",
    description: "用 \\bm{} 统一表示粗斜体向量与矩阵，对希腊字母（如 \\bm{\\theta}）同样有效。",
    category: "数学表达", when: "出现向量、参数向量、状态向量、雅可比/协方差矩阵、梯度向量时。",
    usage: "\\bm{x}、\\bm{\\theta}、\\bm{\\Sigma}（全文统一，不与 \\mathbf 混用）", limits: "全文向量记号统一",
  },
  {
    id: "siunitx", label: "siunitx 数字与单位", packageName: "siunitx",
    description: "\\qty 标准单位、\\num 千分位与科学计数法、表格 S 列小数点对齐。",
    category: "数学表达", when: "正文或表格给出带物理单位的结果或多位小数精度对比表。",
    usage: "\\qty{12.5}{\\meter\\per\\second}、\\qty{95.2}{\\%}、\\num{1284500}", limits: "表头已注明单位勿重复",
  },
  {
    id: "empheq", label: "empheq 核心模型框", packageName: "empheq",
    description: "用学术细线框把“目标函数 + s.t. 约束组”整体框成核心模型；自动依赖 mathtools。",
    category: "数学表达", requires: ["mathtools"],
    when: "每问只有 1 个最核心的“目标函数 + 约束组”模型总式值得框出（formulation 节点）。",
    usage: "项目封装宏 \\corebox{多行 align 内容}（细线框，每问 ≤1 个）", limits: "每问 ≤1 个，全篇 ≤4 个",
  },
  {
    id: "cancel", label: "cancel 约去项", packageName: "cancel",
    description: "\\cancel / \\bcancel 在推导中划去抵消项，直观展示化简过程。",
    category: "数学表达", when: "推导中确有对称项抵消且能一句话说清抵消原因时。",
    usage: "\\cancel{x}", limits: "全篇 ≤3 处",
  },
  {
    id: "makecell", label: "makecell 单元格换行", packageName: "makecell",
    description: "表头两行或单元格局部换行/居中，避免列宽被长标题挤爆。",
    category: "表格", when: "表头文字较长导致三线表超出右边距时。",
    usage: "\\makecell{平均耗时\\\\(s)}", limits: "表头/短标签专用",
  },
  {
    id: "threeparttable", label: "threeparttable 表注", packageName: "threeparttable",
    description: "表注与表格同宽，放置数据来源、样本划分、显著性符号与异常口径说明。",
    category: "表格", when: "结果表、参数表有“上标 a/b 含义、样本区间、显著性说明、来源”需要脚注时。",
    usage: "项目封装宏 \\notedtable{表题}{tab:label}{列格式}{表头}{表体}{表注}（6 参）", limits: "注释 1–3 行",
  },
  {
    id: "multirow", label: "multirow 合并行", packageName: "multirow",
    description: "表格中合并行分组（如模型家族、场景类别跨多行指标）。",
    category: "表格", when: "同一分类标签连续占 2–4 行，重复写标签冗余时。",
    usage: "\\multirow{2}{*}{场景一} 配合 \\cmidrule(lr){...}", limits: "跨行 ≤4 行",
  },
  {
    id: "gradbars", label: "gradbars 表内数据条", packageName: "gradbars",
    description: "在结果对比表的数值单元格内嵌紧凑单色数据条，帮助评委一眼看出优劣梯度（缺包时自动走纯 LaTeX 兜底）。",
    category: "表格", when: "仅用于同量纲模型对比表中的某一个核心指标列。",
    usage: "项目封装宏 \\scorebar{数值}{最大值}（自动打印条与数字）", limits: "全篇 ≤2 张表，单指标列",
  },
  {
    id: "diagbox", label: "diagbox 斜线表头", packageName: "diagbox",
    description: "用 \\diagbox 生成对角线表头，适合交叉对比表与参数灵敏度矩阵。",
    category: "表格", when: "左上角同时表示“行维度”和“列维度”的双维交叉表。",
    usage: "\\diagbox{行维}{列维}", limits: "仅双维交叉表头",
  },
  {
    id: "tabularray", label: "tabularray 现代表格", packageName: "tabularray",
    description: "用 tblr 环境做合并单元格、强调行底色与精确列宽；兼容三线样式与门禁检查。",
    category: "表格", when: "表格需要复杂合并单元格或高亮行背景时；普通三线表优先基础宏。",
    usage: "\\begin{tblr}{colspec={...}, hline{1,Z}={1pt}} ... \\end{tblr}（禁竖线）", limits: "禁竖线，三线风格",
  },
  {
    id: "rotating", label: "rotating 横排宽表/宽图", packageName: "rotating",
    description: "sidewaystable / sidewaysfigure 把超宽表格或图旋转 90° 排布，避免压字。",
    category: "表格", when: "列数 ≥8 的宽表在纵向版心排不开且精简后仍超宽时。",
    usage: "\\begin{sidewaystable} ... \\end{sidewaystable}", limits: "全篇 ≤1 处",
  },
  {
    id: "algorithm2e", label: "algorithm2e 算法伪代码", packageName: "algorithm2e",
    description: "输入/输出（中文赛自动中文化）、行号与伪代码排版。",
    category: "算法与重点框", when: "求解算法/迭代流程需展示 ≥5 步的明确执行逻辑且文字不够清楚时。",
    usage: "\\begin{algorithm}[htbp]\\caption{...}\\label{alg:...}\\KwIn{...}\\KwOut{...} ...\\; \\end{algorithm}", limits: "8–20 行/个",
  },
  {
    id: "tcolorbox", label: "tcolorbox 强调框", packageName: "tcolorbox",
    description: "提供 keyfinding / limitation / reproducibility 结论、局限、复现三个轻量框（中文标题）。",
    category: "算法与重点框", when: "只框“核心答案收口”“模型真实局限边界”“复现关键参数”三类高信息密度内容。",
    usage: "\\begin{keyfinding} ... \\end{keyfinding}、limitation、reproducibility", limits: "全篇合计 ≤4 个",
  },
  {
    id: "natbib", label: "natbib 文献引用", packageName: "natbib",
    description: "支持 \\citep 括号引用、\\citet 作者叙述引用与数字 sort&compress 连号压缩。",
    category: "引用与导航", when: "文中常出现“XXX 等指出……”作者主语引用，或连续文献连号压缩。",
    usage: "\\cite{key}、\\citep[第 3 章]{key}（\\citet 仅限 \\bibitem[作者(年份)] 带标签条目）", limits: "bibitem 照常定义",
  },
  {
    id: "xurl", label: "xurl 长 URL 断行", packageName: "xurl",
    description: "长链接自动折行，不冲出页边。",
    category: "引用与导航", when: "参考文献或附录含长 URL/DOI 链接时自动受益。",
    usage: "加载后自动生效", limits: "自动生效",
  },
  {
    id: "mhchem", label: "mhchem 化学式", packageName: "mhchem",
    description: "\\ce{} 化学式与反应方程式；化学、化工、环境类题目按需使用。",
    category: "学科专用", when: "题目涉及化学反应、烟气脱硫、溶液浓度/反应计量式时。",
    usage: "\\ce{CO2}、\\ce{2H2 + O2 -> 2H2O}", limits: "仅涉化学题使用",
  },
  {
    id: "adjustbox", label: "adjustbox 防超宽自适应", packageName: "adjustbox",
    description: "用 max width=\\linewidth 约束超宽公式或宽表不超出右边距（只收缩超宽部分）。",
    category: "版面与字体", when: "长矩阵或宽表出现 Overfull 溢出且正常折行无法消除时应急使用。",
    usage: "\\begin{adjustbox}{max width=\\linewidth}...\\end{adjustbox}", limits: "仅消除超宽溢出",
  },
  {
    id: "colortbl", label: "colortbl 重点行底色", packageName: "colortbl",
    description: "为三线表的最优解/本文方法行加一层极浅底色（black!5）突出对比基准。",
    category: "表格", when: "结果对比表中“本文模型/最优方案”整行需要从多行基线中跳出来时。",
    usage: "\\rowcolor{black!5} 本文模型 & ... \\\\（在 \\midrule 后）", limits: "每表 ≤1 行，全篇 ≤3 张",
  },
];

export const LATEX_PACKAGE_CATEGORIES: string[] = Array.from(
  new Set(LATEX_PACKAGE_OPTIONS.map((pkg) => pkg.category)),
);

export interface LatexPackagePreset {
  id: string;
  label: string;
  description: string;
  packages: string[];
}

export const LATEX_PACKAGE_PRESETS: LatexPackagePreset[] = [
  {
    id: "clean_academic",
    label: "基础清爽",
    description: "只开微排版与数学粗体向量，零学习负担、最稳。",
    packages: ["microtype", "bm"],
  },
  {
    id: "modeling_core",
    label: "建模竞赛推荐",
    description: "分段函数、核心模型框、向量粗体、单位规范化、算法伪代码与少量强调框，适合建模/优化/机理题。",
    packages: ["microtype", "mathtools", "bm", "siunitx", "empheq", "makecell", "threeparttable", "algorithm2e", "tcolorbox", "xurl"],
  },
  {
    id: "data_prediction",
    label: "数据/预测推荐",
    description: "多指标表格对比增强、最优行底色、表注与表内数据条，适合预测、评价与统计检验题。",
    packages: ["microtype", "mathtools", "bm", "siunitx", "makecell", "threeparttable", "multirow", "colortbl", "gradbars", "xurl"],
  },
  {
    id: "typography_full",
    label: "数学精排增强",
    description: "Times 风格数学字体 + 全套公式/表格增强，适合理论推导较重且符号密集的论文。",
    packages: ["microtype", "mathtools", "unicode-math", "bm", "siunitx", "empheq", "cancel", "makecell", "threeparttable", "adjustbox"],
  },
];

export const BASE_LATEX_PACKAGE_NOTE =
  "基础包（ctex/fontspec、amsmath、booktabs、tabularx、caption、graphicx、hyperref 等）始终启用。勾选可选宏包后，系统会把「适用内容场景 → 精确宏签名 → 配额上限」自动写进论文写作提示词与 work/config/latex_packages.md，引导模型在对应内容处自然使用项目封装宏，而不是盲目堆包。";
