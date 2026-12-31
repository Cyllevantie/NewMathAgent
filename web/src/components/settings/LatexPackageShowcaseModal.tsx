import { useModalA11y } from "../../hooks/useModalA11y";
/* Per-package LaTeX effect showcase modal: preview the selected optional package and toggle it in place. */

import { useMemo } from "react";
import { createPortal } from "react-dom";
import katex from "katex";
import type { LatexPackageOption } from "../../data/latexPackages";
import { Icon } from "../common/Icon";

export interface LatexPackageShowcaseModalProps {
  option: LatexPackageOption | null;
  checked: boolean;
  onToggle: (id: string) => void;
  onClose: () => void;
}

const SHOWCASE_META: Record<string, { highlights: string[]; note?: string }> = {
  microtype: {
    highlights: ["正文字距与标点微调，段落右缘更整齐", "减少 Overfull hbox，几乎不改变版式与页数"],
  },
  setspace: {
    highlights: ["英文赛统一 1.25 倍行距；中文赛保留模板刚性行距不被覆盖", "正文禁止写 \\setstretch 改行距，避免页数与摘要溢出"],
  },
  mathtools: {
    highlights: ["dcases 让分段函数保持行间公式的字号", "mathclap 压缩宽公式下标，避免公式溢出页边"],
  },
  "unicode-math": {
    highlights: ["Times 风格数学字体，与 Times New Roman 正文协调", "希腊字母、求和积分与黑板体风格统一"],
  },
  bm: {
    highlights: ["\\bm 输出粗体向量与矩阵", "与 unicode-math 同选时自动映射为 \\symbf，避免冲突"],
  },
  siunitx: {
    highlights: ["\\qty 统一数字与单位排版", "表格 S 列按小数点对齐，读数更快"],
  },
  empheq: {
    highlights: ["把核心模型公式组框成一组", "自动依赖 mathtools；适合突出约束方程组"],
  },
  cancel: {
    highlights: ["\\cancel / \\bcancel 在推导中划去抵消项", "突出约分与化简步骤，读者一眼看懂"],
  },
  makecell: {
    highlights: ["表头两行排布，避免列宽被长标题挤爆", "局部加粗与换行，保持三线表整洁"],
  },
  threeparttable: {
    highlights: ["表注与表格同宽", "适合放数据来源、划分比例与显著性说明"],
  },
  multirow: {
    highlights: ["表格纵向合并同组行", "适合模型家族、指标层级等分组展示"],
  },
  gradbars: {
    highlights: ["项目封装宏 \\scorebar{数值}{最大值} 打印单色细条与数值", "只在 1–2 张结果对比表的单一指标列使用，比基线梯度一眼可辨"],
  },
  diagbox: {
    highlights: ["\\diagbox 生成对角线表头", "适合混淆矩阵、预测/真实交叉对比表"],
  },
  tabularray: {
    highlights: ["longtblr / tblr 长表格自动分页与更灵活列宽", "彩色表头、整行高亮与合并单元格，适合复杂结果表；按需使用"],
  },
  rotating: {
    highlights: ["sidewaystable / sidewaysfigure 横排超宽表或宽图", "避免窄栏强塞导致压字，适合宽对比表与长表头"],
  },
  algorithm2e: {
    highlights: ["Input/Output、行号与伪代码排版", "适合展示求解步骤、迭代流程与停止条件"],
  },
  tcolorbox: {
    highlights: ["keyfinding / limitation / reproducibility 强调框", "突出核心结论、适用边界与复现说明"],
  },
  natbib: {
    highlights: ["\\citep 数字引用，sort&compress 自动合并连续区间", "与 References 配合实现正文—文献双向闭环"],
  },
  xurl: {
    highlights: ["长 URL 自动折行，不冲出页边", "适合数据来源、代码仓库与在线文献链接"],
  },
  mhchem: {
    highlights: ["\\ce{} 化学式与反应方程式", "仅化学、环境、材料等题目按需使用"],
  },
  adjustbox: {
    highlights: ["用 max width=\\linewidth 约束超宽矩阵/宽表不越界", "只收缩超宽部分，正常公式的字号完全不变"],
  },
  colortbl: {
    highlights: ["\\rowcolor{black!5} 给最优/本文方法行加极浅底色", "黑白打印依然清晰，突出对比基准且每表最多高亮 1 行"],
  },
};

function Tex({ src, display = false }: { src: string; display?: boolean }) {
  const html = useMemo(
    () =>
      katex.renderToString(src, {
        displayMode: display,
        throwOnError: false,
        strict: false,
      }),
    [src, display],
  );
  return (
    <span
      className={display ? "lpk-tex lpk-tex-display" : "lpk-tex"}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

function PaperHeader({ label, tag }: { label: string; tag: string }) {
  return (
    <div className="lpk-paper-head">
      <span>{label}</span>
      <span className="lpk-paper-tag">{tag}</span>
    </div>
  );
}

function MicrotypePreview() {
  const sample =
    "在需求波动 ±20% 的区间内，调度成本仅变化 1.8%。模型在保证服务水平不低于 96% 的前提下，把平均等待时间压缩至 4.2 分钟，较基准方案下降 12.5%。";
  return (
    <div className="lpk-mt">
      <div className="lpk-mt-col">
        <span className="lpk-mt-caption">未启用</span>
        <p className="lpk-mt-before">{sample}</p>
      </div>
      <div className="lpk-mt-col is-on">
        <span className="lpk-mt-caption">启用 microtype</span>
        <p className="lpk-mt-after">{sample}</p>
      </div>
      <div className="lpk-mt-foot">
        <span>标点微调</span>
        <span>字距更匀</span>
        <span>Overfull ↓</span>
      </div>
    </div>
  );
}

function SetspacePreview() {
  const text =
    "模型先在基准需求下求得最优调度方案，再逐项改变需求、成本与容量参数。结果显示，三项指标的变化方向一致，方案在给定区间内保持可行。";
  return (
    <div className="lpk-setspace">
      <div className="lpk-setspace-col">
        <span className="lpk-mt-caption">紧凑行距</span>
        <p style={{ lineHeight: 1.3 }}>{text}</p>
      </div>
      <div className="lpk-setspace-col is-on">
        <span className="lpk-mt-caption">setspace 统一行距</span>
        <p style={{ lineHeight: 1.9 }}>{text}</p>
      </div>
    </div>
  );
}

function MathtoolsPreview() {
  return (
    <div className="lpk-math-sheet">
      <div className="lpk-math-row">
        <Tex
          display
          src={String.raw`\min_{x\in\mathbb{R}^{n}}\ \sum_{i=1}^{n} c_i x_i \quad \text{s.t.}\quad \begin{cases}\sum_{j=1}^{m} a_{ij}x_j \le b_i, & i=1,\dots,n,\\ x_j \ge 0, & j=1,\dots,m.\end{cases}`}
        />
        <span className="lpk-eq-no">(1)</span>
      </div>
      <div className="lpk-mathclap-row">
        <span className="lpk-pill">mathclap</span>
        <span className="lpk-mathclap-formula">
          <Tex src={String.raw`\sum_{j=1}^{m} a_{ij}x_j \le b_i`} />
        </span>
        <span className="lpk-mathclap-note">压缩宽下标，公式不越界</span>
      </div>
    </div>
  );
}

function UnicodeMathPreview() {
  return (
    <div className="lpk-unicode">
      <div className="lpk-glyph-row">
        <Tex src={String.raw`\alpha\ \beta\ \gamma\ \Delta\ \Theta\ \Lambda`} />
        <Tex src={String.raw`\sum_{i=1}^{n}\ \int_{0}^{T}\ \partial_t\ \nabla`} />
        <Tex src={String.raw`\mathbb{R}^{n}\ \mathcal{L}\ \mathbf{X}\ \boldsymbol{\Sigma}`} />
      </div>
      <div className="lpk-unicode-formula">
        <Tex display src={String.raw`\mathcal{L}(\theta)=\sum_{i=1}^{n}\left(y_i-\hat{y}_i\right)^2+\lambda\left\|\theta\right\|_2^2`} />
      </div>
      <div className="lpk-font-pair">
        <span className="lpk-font-body">正文 Times New Roman</span>
        <span className="lpk-font-math">数学字体 XITS / Termes Math</span>
      </div>
    </div>
  );
}

function BmPreview() {
  return (
    <div className="lpk-bm">
      <div className="lpk-bm-formula">
        <Tex display src={String.raw`\boldsymbol{x}_{t+1}=\boldsymbol{A}\boldsymbol{x}_t+\boldsymbol{B}\boldsymbol{u}_t+\boldsymbol{w}_t`} />
      </div>
      <div className="lpk-bm-strip">
        <span><Tex src={String.raw`\boldsymbol{x}\in\mathbb{R}^n`} /></span>
        <span><Tex src={String.raw`\boldsymbol{A}\in\mathbb{R}^{n\times n}`} /></span>
        <span><Tex src={String.raw`\boldsymbol{\Sigma}=\boldsymbol{X}^{\top}\boldsymbol{X}`} /></span>
      </div>
      <div className="lpk-inline-note">粗体向量/矩阵与标量、斜体变量一眼区分</div>
    </div>
  );
}

function SiunitxPreview() {
  return (
    <div className="lpk-siunitx">
      <div className="lpk-siu-head">
        <span>物理量</span>
        <span>数值与单位</span>
      </div>
      <div className="lpk-siu-grid">
        <span>速度</span>
        <span><code className="lpk-qty-src">\qty{"{12.50}"}{"{\\meter\\per\\second}"}</code><em>→ 12.50 m s⁻¹</em></span>
        <span>功率</span>
        <span><code className="lpk-qty-src">\qty{"{2.480}"}{"{\\kilo\\watt}"}</code><em>→ 2.480 kW</em></span>
        <span>误差</span>
        <span><code className="lpk-qty-src">\qty{"{0.8}"}{"{\\percent}"}</code><em>→ 0.8%</em></span>
      </div>
      <div className="lpk-scroll-x">
        <table className="lpk-siu-table">
          <caption>不同模型的误差对比</caption>
          <thead>
            <tr><th>模型</th><th>RMSE</th><th>MAE</th><th>耗时 / s</th></tr>
          </thead>
          <tbody>
            <tr><td>基线</td><td>1.842</td><td>1.215</td><td>12.40</td></tr>
            <tr className="is-best"><td>本文模型</td><td>1.236</td><td>0.874</td><td>9.80</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}

function EmpheqPreview() {
  return (
    <div className="lpk-empheq">
      <div className="lpk-empheq-box">
        <span className="lpk-empheq-label">核心模型</span>
        <Tex
          display
          src={String.raw`\left\{\begin{aligned}\min\ & f(x)=\sum_{i=1}^{n} c_i x_i\\ \text{s.t.}\ & \sum_{j=1}^{m} a_{ij}x_j\le b_i,\quad x_j\ge 0\end{aligned}\right.`}
        />
      </div>
      <div className="lpk-inline-note">框内公式组共享编号，正文引用更集中</div>
    </div>
  );
}

function CancelPreview() {
  return (
    <div className="lpk-cancel">
      <div className="lpk-cancel-formula">
        <Tex display src={String.raw`\frac{x^2-1}{x-1}=\frac{\cancel{(x-1)}(x+1)}{\cancel{(x-1)}}=x+1`} />
      </div>
      <div className="lpk-cancel-steps">
        <span>提取公因式</span>
        <span>约去公因子</span>
        <span>化简结果</span>
      </div>
      <div className="lpk-inline-note">划去抵消项后，化简过程与依据一眼可见</div>
    </div>
  );
}

function MakecellPreview() {
  return (
    <div className="lpk-table-sheet">
      <div className="lpk-table-caption">表 1　不同策略的误差与成本对比</div>
      <div className="lpk-scroll-x">
        <table className="lpk-paper-table lpk-makecell">
          <thead>
            <tr>
              <th><span>策略</span></th>
              <th><span>预测误差</span><span className="lpk-tiny">RMSE</span></th>
              <th><span>调度成本</span><span className="lpk-tiny">万元 / 日</span></th>
              <th><span>求解耗时</span><span className="lpk-tiny">s</span></th>
            </tr>
          </thead>
          <tbody>
            <tr><td>历史均值</td><td>2.41</td><td>18.62</td><td>0.8</td></tr>
            <tr><td className="lpk-cell-bold">本文模型</td><td className="lpk-cell-bold">1.36</td><td className="lpk-cell-bold">16.40</td><td>2.1</td></tr>
          </tbody>
        </table>
      </div>
      <div className="lpk-inline-note">两行表头把“指标 + 单位”拆开，列宽更可控</div>
    </div>
  );
}

function ThreeparttablePreview() {
  return (
    <div className="lpk-table-sheet">
      <div className="lpk-table-caption">表 2　不同划分比例下的预测误差</div>
      <div className="lpk-scroll-x">
        <table className="lpk-paper-table lpk-tpt">
          <thead>
            <tr><th>训练 / 验证</th><th>RMSE<sup>a</sup></th><th>MAPE / %<sup>b</sup></th></tr>
          </thead>
          <tbody>
            <tr><td>7 : 3</td><td>1.86</td><td>4.2</td></tr>
            <tr><td>8 : 2</td><td>1.52</td><td>3.6</td></tr>
            <tr><td>9 : 1</td><td>1.64</td><td>3.9</td></tr>
          </tbody>
        </table>
      </div>
      <div className="lpk-tpt-notes">
        <div><sup>a</sup> 五折交叉验证均值；<sup>b</sup> 括号内为 95% 置信区间。</div>
        <div>数据来源：附件 1 预处理后的逐日需求序列。</div>
      </div>
    </div>
  );
}

function MultirowPreview() {
  return (
    <div className="lpk-table-sheet">
      <div className="lpk-table-caption">表 3　三类模型的预测效果</div>
      <div className="lpk-scroll-x">
        <table className="lpk-paper-table lpk-multirow">
          <thead>
            <tr><th>模型族</th><th>模型</th><th>RMSE</th><th>MAE</th></tr>
          </thead>
          <tbody>
            <tr><td rowSpan={2} className="lpk-rowgroup">线性模型</td><td>线性回归</td><td>2.18</td><td>1.64</td></tr>
            <tr><td>岭回归</td><td>2.02</td><td>1.51</td></tr>
            <tr><td rowSpan={2} className="lpk-rowgroup">树模型</td><td>随机森林</td><td>1.58</td><td>1.12</td></tr>
            <tr><td>梯度提升</td><td className="lpk-cell-bold">1.36</td><td className="lpk-cell-bold">0.94</td></tr>
          </tbody>
        </table>
      </div>
      <div className="lpk-inline-note">同族模型合并行，对比维度更清楚</div>
    </div>
  );
}

function GradbarsPreview() {
  const rows = [
    { name: "历史均值", value: 0.562, width: "56.2%" },
    { name: "岭回归", value: 0.704, width: "70.4%" },
    { name: "随机森林", value: 0.836, width: "83.6%" },
    { name: "本文模型", value: 0.942, width: "94.2%", best: true },
  ];
  return (
    <div className="lpk-gradbars">
      <div className="lpk-table-caption">表 4　模型综合得分对比</div>
      <div className="lpk-gb-table">
        <div className="lpk-gb-row lpk-gb-head">
          <span>模型</span><span>综合得分</span><span>提升</span>
        </div>
        {rows.map((row, idx) => (
          <div key={row.name} className={`lpk-gb-row${row.best ? " is-best" : ""}`}>
            <span className="lpk-gb-name">{row.name}</span>
            <span className="lpk-gb-bar-cell">
              <span className="lpk-gb-track"><span className="lpk-gb-fill" style={{ width: row.width }} /></span>
              <b>{row.value.toFixed(3)}</b>
            </span>
            <span className="lpk-gb-delta">{idx === 0 ? "基线" : `+${Math.round((row.value - 0.562) * 100)}%`}</span>
          </div>
        ))}
      </div>
            <div className="lpk-inline-note">项目封装宏 \scorebar{"{0.94}{1}"} 同时打印单色细条与数值，全篇限 1–2 张对比表</div>
    </div>
  );
}

function DiagboxPreview() {
  return (
    <div className="lpk-table-sheet">
      <div className="lpk-table-caption">表 5　分类结果混淆矩阵</div>
      <div className="lpk-scroll-x">
        <table className="lpk-paper-table lpk-diagbox-table">
          <thead>
            <tr>
              <th className="lpk-diag-cell">
                <svg className="lpk-diag-svg" viewBox="0 0 100 50" preserveAspectRatio="none" aria-hidden="true">
                  <line x1="0" y1="0" x2="100" y2="50" />
                </svg>
                <span className="lpk-diag-top">预测</span>
                <span className="lpk-diag-bottom">真实</span>
              </th>
              <th>正常</th>
              <th>异常</th>
            </tr>
          </thead>
          <tbody>
            <tr><td className="lpk-rowgroup">正常</td><td className="lpk-best-cell">184</td><td>12</td></tr>
            <tr><td className="lpk-rowgroup">异常</td><td>9</td><td className="lpk-best-cell">95</td></tr>
          </tbody>
        </table>
      </div>
      <div className="lpk-inline-note">斜线表头把“真实 / 预测”压进一格，矩阵不再臃肿</div>
    </div>
  );
}

function TabularrayPreview() {
  const rows = [
    ["历史均值", "2.41", "18.62", "0.8", "—"],
    ["岭回归", "2.02", "17.40", "1.2", "0.721"],
    ["随机森林", "1.58", "16.92", "1.8", "0.884"],
    ["本文模型", "1.36", "16.40", "2.1", "0.942"],
  ];
  return (
    <div className="lpk-tabularray">
      <div className="lpk-table-caption">表 7　多模型多指标对比（tblr）</div>
      <div className="lpk-tr-table">
        <div className="lpk-tr-row lpk-tr-head">
          <span>模型</span><span>RMSE</span><span>成本 / 万元</span><span>耗时 / s</span><span>R²</span>
        </div>
        {rows.map((row, idx) => (
          <div key={row[0]} className={`lpk-tr-row${idx === rows.length - 1 ? " is-best" : ""}`}>
            {row.map((cell, c) => <span key={c}>{cell}</span>)}
          </div>
        ))}
        <div className="lpk-tr-row lpk-tr-sum">
          <span>均值</span><span>1.843</span><span>17.335</span><span>1.475</span><span>0.849</span>
        </div>
      </div>
      <div className="lpk-inline-note">彩色表头、整行高亮与跨页长表统一样式，无需拼多张表</div>
    </div>
  );
}

function RotatingPreview() {
  return (
    <div className="lpk-rotating">
      <div className="lpk-rot-panel is-bad">
        <div className="lpk-rot-label">普通排版</div>
        <div className="lpk-rot-portrait">
          <div className="lpk-rot-mini-head">表 6　多模型多指标对比</div>
          <div className="lpk-rot-cramped">
            <span>模型</span><span>RMSE</span><span>MAE</span><span>R²</span>
            <span>本文</span><span>1.236</span><span>0.874</span><span>0.942</span>
          </div>
          <div className="lpk-rot-warn">列宽不足，表头挤压</div>
        </div>
      </div>
      <div className="lpk-rot-panel is-good">
        <div className="lpk-rot-label">rotating 横排</div>
        <div className="lpk-rot-landscape">
          <div className="lpk-rot-mini-head">表 6　多模型多指标对比（sidewaystable）</div>
          <div className="lpk-rot-wide">
            <span>模型</span><span>RMSE</span><span>MAE</span><span>MAPE / %</span><span>R²</span><span>耗时 / s</span>
            <span>本文模型</span><span>1.236</span><span>0.874</span><span>3.60</span><span>0.942</span><span>9.80</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function AlgorithmPreview() {
  return (
    <div className="lpk-algorithm">
      <div className="lpk-alg-title"><strong>Algorithm 1</strong> 需求响应调度</div>
      <div className="lpk-alg-rule" />
      <div className="lpk-alg-body">
        <div className="lpk-alg-line"><span className="lpk-alg-no">1</span><span><b>Input:</b> 需求 <Tex src={String.raw`d_t`} />，机组参数 <Tex src={String.raw`c_i`} />，容量 <Tex src={String.raw`U`} /></span></div>
        <div className="lpk-alg-line"><span className="lpk-alg-no">2</span><span><b>Output:</b> 最优调度方案 <Tex src={String.raw`x_t^\star`} /></span></div>
        <div className="lpk-alg-line"><span className="lpk-alg-no">3</span><span><b>Initialize</b> <Tex src={String.raw`x^{(0)}\leftarrow 0`} />，迭代次数 <Tex src={String.raw`k\leftarrow 0`} /></span></div>
        <div className="lpk-alg-line"><span className="lpk-alg-no">4</span><span><b>while</b> 未达到终止条件 <b>do</b></span></div>
        <div className="lpk-alg-line is-indent"><span className="lpk-alg-no">5</span><span>求解子问题，更新 <Tex src={String.raw`x^{(k+1)}`} /> 与目标值</span></div>
        <div className="lpk-alg-line is-indent"><span className="lpk-alg-no">6</span><span><Tex src={String.raw`k\leftarrow k+1`} />；记录收敛曲线</span></div>
        <div className="lpk-alg-line"><span className="lpk-alg-no">7</span><span><b>end while</b>；<b>return</b> <Tex src={String.raw`x_t^\star`} /></span></div>
      </div>
      <div className="lpk-alg-rule" />
    </div>
  );
}

function TcolorboxPreview() {
  return (
    <div className="lpk-tcolorbox">
      <div className="lpk-tcb lpk-tcb-key">
        <div className="lpk-tcb-title">关键发现</div>
        <div className="lpk-tcb-body">在 ±20% 扰动下，目标值仅变化 <strong>1.8%</strong>，推荐方案保持可行。</div>
      </div>
      <div className="lpk-tcb lpk-tcb-limit">
        <div className="lpk-tcb-title">适用边界</div>
        <div className="lpk-tcb-body">当需求超过供给上限时，线性费用关系不再成立，需要引入缺口变量。</div>
      </div>
    </div>
  );
}

function NatbibPreview() {
  return (
    <div className="lpk-natbib">
      <p className="lpk-cite-text">
        现有研究已在相同约束下比较了多类调度模型<Tex src={String.raw`^{[1\text{--}3]}`} />，并指出需求扰动会显著改变最优方案<Tex src={String.raw`^{[4]}`} />。
      </p>
      <div className="lpk-ref-list">
        <div><span>[1]</span> Smith A. Dispatch Optimization[J]. Operations Research, 2023.</div>
        <div><span>[2]</span> 李四. 线性规划灵敏度分析[J]. 应用数学, 2023.</div>
        <div><span>[3]</span> 王五. 调度模型综述[J]. 管理科学, 2022.</div>
        <div><span>[4]</span> 张三. 单资源调度研究[J]. 运筹学报, 2024.</div>
      </div>
      <div className="lpk-inline-note">sort&amp;compress 自动把连续引用合并为 [1–3]</div>
    </div>
  );
}

function XurlPreview() {
  return (
    <div className="lpk-xurl">
      <div className="lpk-xurl-label">数据来源链接</div>
      <div className="lpk-xurl-box">
        <span className="lpk-xurl-line">https://example.org/datasets/2026/cumcm/</span>
        <span className="lpk-xurl-line">problem-a/attachments/demand_forecast_</span>
        <span className="lpk-xurl-line">hourly_v3.csv</span>
        <span className="lpk-xurl-edge" aria-hidden="true" />
      </div>
      <div className="lpk-inline-note">长链接在页边前自动折行，不再冲出右边距</div>
    </div>
  );
}

function MhchemPreview() {
  return (
    <div className="lpk-mhchem">
      <div className="lpk-chem-title">反应方程式</div>
      <div className="lpk-chem-equation">
        <span>CO<sub>2</sub></span>
        <span className="lpk-chem-op">+</span>
        <span>H<sub>2</sub>O</span>
        <span className="lpk-chem-arrow">⇌</span>
        <span>H<sub>2</sub>CO<sub>3</sub></span>
      </div>
      <div className="lpk-chem-code">\ce{"{CO2 + H2O <=> H2CO3}"}</div>
      <div className="lpk-chem-note">电荷、上下标、反应箭头与状态符号自动排齐</div>
    </div>
  );
}

function AdjustboxPreview() {
  return (
    <div className="lpk-math-sheet">
      <div className="lpk-paper-tag">超宽矩阵自适应（不越右边距）</div>
      <Tex display src="\mathbf{A}=\begin{bmatrix} a_{11} & a_{12} & a_{13} & a_{14} & a_{15} & a_{16} \\ a_{21} & a_{22} & a_{23} & a_{24} & a_{25} & a_{26} \end{bmatrix}" />
      <div className="lpk-inline-note">\begin{"{adjustbox}"}{"{max width=\\linewidth}"} ... \end{"{adjustbox}"} 仅把超出栏宽的内容等比缩回栏宽以内</div>
    </div>
  );
}

function ColortblPreview() {
  const rows = [
    { name: "基线 A", v: "12.8", best: false },
    { name: "基线 B", v: "10.4", best: false },
    { name: "本文模型", v: "7.2", best: true },
  ];
  return (
    <div>
      <div className="lpk-table-caption">表 8　本文方法行浅底色强调</div>
      <div className="lpk-gb-table" style={{ display: "block" }}>
        {rows.map((r) => (
          <div
            key={r.name}
            style={{
              display: "grid", gridTemplateColumns: "2fr 1fr", padding: "5px 8px",
              background: r.best ? "rgba(0,0,0,0.05)" : "transparent",
              fontWeight: r.best ? 700 : 400,
            }}
          >
            <span>{r.name}</span><span className="mono">{r.v}%</span>
          </div>
        ))}
      </div>
      <div className="lpk-inline-note">\rowcolor{"{black!5}"} 写在 \\midrule 之后的目标行首，整行淡灰不刺眼</div>
    </div>
  );
}

function PreviewFor({ id }: { id: string }) {
  switch (id) {
    case "microtype":
      return <MicrotypePreview />;
    case "setspace":
      return <SetspacePreview />;
    case "mathtools":
      return <MathtoolsPreview />;
    case "unicode-math":
      return <UnicodeMathPreview />;
    case "bm":
      return <BmPreview />;
    case "siunitx":
      return <SiunitxPreview />;
    case "empheq":
      return <EmpheqPreview />;
    case "cancel":
      return <CancelPreview />;
    case "makecell":
      return <MakecellPreview />;
    case "threeparttable":
      return <ThreeparttablePreview />;
    case "multirow":
      return <MultirowPreview />;
    case "gradbars":
      return <GradbarsPreview />;
    case "diagbox":
      return <DiagboxPreview />;
    case "tabularray":
      return <TabularrayPreview />;
    case "rotating":
      return <RotatingPreview />;
    case "algorithm2e":
      return <AlgorithmPreview />;
    case "tcolorbox":
      return <TcolorboxPreview />;
    case "natbib":
      return <NatbibPreview />;
    case "xurl":
      return <XurlPreview />;
    case "mhchem":
      return <MhchemPreview />;
    case "adjustbox":
      return <AdjustboxPreview />;
    case "colortbl":
      return <ColortblPreview />;
    default:
      return <div className="lpk-inline-note">此宏包将在编译时按选项加载。</div>;
  }
}

export function LatexPackageShowcaseModal({
  option,
  checked,
  onToggle,
  onClose,
}: LatexPackageShowcaseModalProps) {
  const ref = useModalA11y(Boolean(option), onClose);

  if (!option) return null;
  const meta = SHOWCASE_META[option.id] || { highlights: [option.description] };

  return createPortal(
    <div
      className="modal-backdrop latex-pkg-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={`${option.label} 效果展示`}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div ref={ref} className="modal-card latex-pkg-modal" tabIndex={-1}>
        <div className="latex-pkg-modal-head">
          <div style={{ minWidth: 0 }}>
            <div className="muted latex-pkg-modal-kicker">
              {option.category} · 可选宏包效果预览
            </div>
            <div className="latex-pkg-modal-title">
              <strong>{option.label}</strong>
              <span className="badge badge-gray">{option.packageName}</span>
              {option.requires?.length ? (
                <span className="muted latex-pkg-dep">依赖 {option.requires.join("、")}</span>
              ) : null}
            </div>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label="关闭效果展示">
            <Icon name="x" size={12} />
          </button>
        </div>

        <div className="latex-pkg-modal-body">
          <div className="latex-pkg-preview-shell">
            <div className="latex-pkg-preview-head">
              <span>启用后的排版效果</span>
              <span className={`badge ${checked ? "badge-brand" : "badge-gray"}`}>
                {checked ? "当前已开启" : "当前未开启"}
              </span>
            </div>
            <div className="latex-pkg-paper">
              <PaperHeader label="LaTeX 效果示例" tag="paper preview" />
              <PreviewFor id={option.id} />
            </div>
          </div>

          <div className="latex-pkg-info">
            <p className="latex-pkg-desc">{option.description}</p>
            <ul className="latex-pkg-highlights">
              {meta.highlights.map((item) => (
                <li key={item}><Icon name="check" size={12} /> <span>{item}</span></li>
              ))}
            </ul>
            {option.when ? (
              <div className="latex-pkg-when" style={{ marginTop: 10, fontSize: 11.5, lineHeight: 1.5 }}>
                <strong>适用内容场景：</strong>
                <span className="muted">{option.when}</span>
              </div>
            ) : null}
            {option.usage ? (
              <div className="latex-pkg-usage" style={{ marginTop: 6, fontSize: 11, lineHeight: 1.5 }}>
                <strong>推荐写法：</strong>
                <code className="mono" style={{ wordBreak: "break-all" }}>{option.usage}</code>
              </div>
            ) : null}
            {option.limits ? (
              <div className="muted" style={{ marginTop: 4, fontSize: 11 }}>
                使用配额：{option.limits}
              </div>
            ) : null}
            <div className="latex-pkg-sync-note">
              勾选后，系统会把「内容场景 → 精确宏签名 → 配额」写入写作提示词与 work/config/latex_packages.md；模型只在遇到对应内容时使用，未勾选宏包的专属命令会被机械门禁直接拦下。
            </div>
          </div>
        </div>

        <div className="latex-pkg-modal-foot">
          <button type="button" className="btn btn-sm" onClick={onClose}>
            关闭
          </button>
          <button
            type="button"
            role="switch"
            aria-checked={checked}
            className={`latex-pkg-switch${checked ? " is-on" : ""}`}
            onClick={() => onToggle(option.id)}
          >
            <span className="latex-pkg-switch-track" aria-hidden="true">
              <span className="latex-pkg-switch-thumb" />
            </span>
            <span>{checked ? "已开启此宏包" : "开启此宏包"}</span>
          </button>
        </div>
      </div>
    </div>,
    document.body,
  );
}
