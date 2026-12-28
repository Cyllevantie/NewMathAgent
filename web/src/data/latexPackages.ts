/* Optional LaTeX packages shown in the new-session wizard (default off; backend validates the same ids). */

export interface LatexPackageOption {
  id: string;
  label: string;
  packageName: string;
  description: string;
  category: string;
  requires?: string[];
}

export const LATEX_PACKAGE_OPTIONS: LatexPackageOption[] = [
  {
    id: "microtype",
    label: "microtype 微排版",
    packageName: "microtype",
    description: "字距与标点微调，段落更匀、更少 Overfull，几乎零成本。",
    category: "版面与字体",
  },
  {
    id: "setspace",
    label: "setspace 行距控制",
    packageName: "setspace",
    description: "用 \\setstretch 统一行距；不勾选时沿用模板的基础行距设置。",
    category: "版面与字体",
  },
  {
    id: "mathtools",
    label: "mathtools 公式扩展",
    packageName: "mathtools",
    description: "dcases、mathclap 等公式排版扩展；勾选后替代基础 amsmath 加载。",
    category: "数学表达",
  },
  {
    id: "unicode-math",
    label: "unicode-math / XITS Math",
    packageName: "unicode-math",
    description: "Times 风格数学字体，与 Times New Roman 正文匹配（XeLaTeX）。",
    category: "数学表达",
  },
  {
    id: "bm",
    label: "bm 粗体向量/矩阵",
    packageName: "bm",
    description: "提供 \\bm 粗体向量；与 unicode-math 同时选中时自动映射为 \\symbf。",
    category: "数学表达",
  },
  {
    id: "siunitx",
    label: "siunitx 数字与单位",
    packageName: "siunitx",
    description: "\\qty 单位、\\num 千分位与表格 S 列小数对齐。",
    category: "数学表达",
  },
  {
    id: "empheq",
    label: "empheq 核心公式框",
    packageName: "empheq",
    description: "把核心模型公式组框成一组；自动依赖 mathtools。",
    category: "数学表达",
    requires: ["mathtools"],
  },
  {
    id: "cancel",
    label: "cancel 约去项",
    packageName: "cancel",
    description: "\\cancel / \\bcancel 在推导中划去抵消项，突出化简过程。",
    category: "数学表达",
  },
  {
    id: "makecell",
    label: "makecell 单元格换行",
    packageName: "makecell",
    description: "表头两行、局部加粗，避免列宽被挤爆。",
    category: "表格",
  },
  {
    id: "threeparttable",
    label: "threeparttable 表注",
    packageName: "threeparttable",
    description: "表注与表格同宽，放数据来源、划分比例、显著性说明。",
    category: "表格",
  },
  {
    id: "multirow",
    label: "multirow 合并行",
    packageName: "multirow",
    description: "表格中合并行分组（如模型家族）。",
    category: "表格",
  },
  {
    id: "gradbars",
    label: "gradbars 表内数据图",
    packageName: "gradbars",
    description: "在表格/正文中内嵌数据条、棒棒糖、热力格与 sparkline；适合结果对比表，按需使用。",
    category: "表格",
  },
  {
    id: "diagbox",
    label: "diagbox 斜线表头",
    packageName: "diagbox",
    description: "用 \\diagbox 生成对角线表头，适合混淆矩阵与交叉对比表。",
    category: "表格",
  },
  {
    id: "tabularray",
    label: "tabularray 现代表格",
    packageName: "tabularray",
    description: "长表格、彩色表头/行、合并单元格与更灵活列宽；适合复杂结果表，按需使用。",
    category: "表格",
  },
  {
    id: "rotating",
    label: "rotating 横排宽表/宽图",
    packageName: "rotating",
    description: "sidewaystable / sidewaysfigure 把超宽表格或图旋转 90° 排布，避免压字。",
    category: "表格",
  },
  {
    id: "algorithm2e",
    label: "algorithm2e 算法伪代码",
    packageName: "algorithm2e",
    description: "Input/Output、行号与伪代码排版。",
    category: "算法与重点框",
  },
  {
    id: "tcolorbox",
    label: "tcolorbox 强调框",
    packageName: "tcolorbox",
    description: "提供 keyfinding / limitation / reproducibility 结论、局限、复现框。",
    category: "算法与重点框",
  },
  {
    id: "natbib",
    label: "natbib 文献引用",
    packageName: "natbib",
    description: "支持 \\citep 与数字 sort&compress 引用；需与 References 配合。",
    category: "引用与导航",
  },
  {
    id: "xurl",
    label: "xurl 长 URL 断行",
    packageName: "xurl",
    description: "长链接自动折行，不冲出页边。",
    category: "引用与导航",
  },
  {
    id: "mhchem",
    label: "mhchem 化学式",
    packageName: "mhchem",
    description: "\\ce{} 化学式与反应方程式；化学/环境类题目按需使用。",
    category: "学科专用",
  },
];

export const LATEX_PACKAGE_CATEGORIES: string[] = Array.from(
  new Set(LATEX_PACKAGE_OPTIONS.map((pkg) => pkg.category)),
);

export const BASE_LATEX_PACKAGE_NOTE =
  "基础包（geometry、fontspec、amsmath、booktabs、tabularx、caption、listings、hyperref 等）始终启用；以下为可选加分/场景宏包，默认关闭。勾选只表示允许加载，不等于必须使用：模型会结合题目与全文判断是否采用，只在确实能提升排版质量或可读性时使用。";
