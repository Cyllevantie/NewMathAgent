# U2 推导账本（DERIVATION LEDGER）

每条核心公式有唯一 `eq_id`。推导块给出公式、推导步骤、单位与边界；核验结果由 `mcp_nma_U2_verify_derivation`、`mcp_nma_U2_check_dimensions`、`mcp_nma_U2_check_property` 以同一 `eq_id` 自动登记到 `DERIVATION_INDEX.json`，本文件不手填核验结论。修改任一公式后必须重跑对应工具。

## 共享层

### eq:shared:demand 订单缺失填补与客户需求聚合

**公式**

$$
\hat w_o=\begin{cases}
w_o, & w_o\ \text{已观测}\\
\operatorname{med}\{w_{o'}:o'\in\mathcal O_i,\ w_{o'}\ \text{已观测}\}, & \text{否则且同客户有观测}\\
w^{\rm glob}, & \text{否则}
\end{cases}
$$

$$
W_i=\sum_{o\in\mathcal O_i}\hat w_o,\qquad V_i=\sum_{o\in\mathcal O_i}\hat v_o .
$$

**推导**

1. 订单表按目标客户编号分组得 $\mathcal O_i$；全表 2169 条中重量缺失 14 条、体积缺失 16 条，涉及 25 户。
2. 对缺失项，先取同客户其余订单的中位数，避免跨客户量级差异；同客户全缺失时退到全表中位数，保证每条订单都有非空填补值。
3. 组内求和得客户级需求；无订单客户 $\mathcal O_i=\varnothing$，空和定义为 0，对应 A2。
4. 体积填补与重量同构，仅单位不同。

**单位与边界**：$W_i$ 为 kg，$V_i$ 为 m³，均非负；填补比例小于 1%，估计部分占比记入探针。

### eq:shared:greenzone 绿色配送区空间判定

**公式**

$$
\zeta_i=\mathbf 1\Big[\sqrt{(x_i-0)^2+(y_i-0)^2}\le R\Big]=\mathbf 1\big[x_i^2+y_i^2\le R^2\big].
$$

**推导**

1. 圆心为 $(0,0)$，半径 $R=10$ km，节点到圆心的欧氏距离为 $\sqrt{x_i^2+y_i^2}$。
2. 距离与半径均非负，故两边平方保持不等号方向，得等价式 $x_i^2+y_i^2\le R^2$。
3. 对 99 个节点逐一判定，区内客户 15 户（编号 1–15），其中 1、14、15 无订单；按补充说明取 15 户而非正文 30 户。

**单位与边界**：$x_i^2+y_i^2$ 为 km²，$\sqrt{x_i^2+y_i^2}$ 为 km，$\zeta_i$ 无量纲 0/1。

### eq:shared:speed 时段车速与覆盖延拓

**公式**

$$
\bar v(t)=\mu_{\phi(t)},\qquad
\phi(t)=\begin{cases}
\text{拥堵}, & t\in[8,9)\cup[11.5,13)\ \text{或}\ t<8\\
\text{顺畅}, & t\in[9,10)\cup[13,15)\\
\text{一般}, & t\in[10,11.5)\cup[15,17)\ \text{或}\ t\ge 17
\end{cases}
$$

$$
\mu_{\text{顺畅}}=55.3,\quad \mu_{\text{一般}}=35.4,\quad \mu_{\text{拥堵}}=9.8\quad (\mathrm{km/h}).
$$

**推导**

1. 补充说明表 1 给出三个时段及其分布 $N(\mu_p,\sigma_p^2)$，括号内为方差，故标准差为 0.1、5.2、4.7 km/h。
2. 主口径取均值，得到确定性 $\bar v(t)$；抽样口径只作稳健性对照并固定种子。
3. 表 1 覆盖 08:00–17:00；41 户时间窗结束晚于 17:00，故按 A5 把 $t\ge17$ 归入一般段（35.4），$t<8$ 归入拥堵段（9.8），并对该延拓做 $\pm20\%$ 灵敏度。

**单位与边界**：$\bar v(t)$ 为 km/h，取值在 $[9.8,55.3]$，恒正，保证行程时间积分有意义。

### eq:shared:traveltime 时变弧行程时间

**公式**

$$
\tau_{ij}(t_0)=\min\Big\{\Delta\ge 0:\int_{t_0}^{t_0+\Delta}\bar v(s)\,ds=d_{ij}\Big\}.
$$

**推导**

1. 以出发时刻 $t_0$ 为起点，沿弧累计里程 $D(\Delta)=\int_{t_0}^{t_0+\Delta}\bar v(s)ds$，由 $\bar v(s)>0$ 知 $D$ 严格递增，故满足 $D(\Delta)=d_{ij}$ 的 $\Delta$ 存在且唯一。
2. 若弧全程落在单一时段 $p$，$\bar v(s)\equiv\mu_p$，积分化为 $\mu_p\Delta=d_{ij}$，闭式 $\tau_{ij}(t_0)=d_{ij}/\mu_p$。
3. 跨时段时按分段常数逐段积分：先消耗当前时段剩余里程，再进入下一时段，直至累计达 $d_{ij}$。
4. 设弧依次经过时段 $1,\dots,m$，其中 $m$ 是到位时刻所在时段。对已被时钟边界固定的时段 $q<m$，其行驶时长 $\Delta_q$ 不随 $\mu_q$ 变化；到位时段 $\Delta_m=\tau_{ij}-\sum_{q<m}\Delta_q$ 依赖各段车速。距离约束为 $d_{ij}=\sum_{q<m}\mu_q\Delta_q+\mu_m\big(\tau_{ij}-\sum_{q<m}\Delta_q\big)$。对非到位时段 $p<m$ 隐函数求导得 $0=\Delta_p+\mu_m\,\partial\tau_{ij}/\partial\mu_p$，故
   $$
   \frac{\partial\tau_{ij}}{\partial\mu_p}=-\frac{\Delta_p}{\mu_m}=-\frac{\ell_{ij,p}}{\mu_p\,\mu_{p_{\rm end}}},\qquad \mu_{p_{\rm end}}=\bar v(t_0+\tau_{ij})=\mu_m .
   $$
   对到位时段 $p=m$ 求导则得 $\partial\tau_{ij}/\partial\mu_m=-\Delta_m/\mu_m=-\ell_{ij,m}/\mu_m^2$。因此 $-\ell_{ij,p}/\mu_p^2$ 只在 $p$ 为到位时段时成立；非到位时段误用它会高估敏感度（数值算例见 MODEL_PROBES.json）。对弧实际经过的时段有 $\ell_{ij,p}>0$，配合各段车速为正得 $\partial\tau_{ij}/\partial\mu_p<0$；弧未经过的时段 $\ell_{ij,p}=0$、导数为 $0$。故行程时间对任一时段车速单调不增，仅对弧实际经过的时段严格下降，与 500 点非正采样及 $d/v$ 单调核验口径一致。
5. 弧在时段 $p$ 内行驶的里程为 $\ell_{ij,p}$，$\sum_p\ell_{ij,p}=d_{ij}$；能耗按 $\ell_{ij,p}$ 分段积分，不再定义弧平均速度 $d_{ij}/\tau_{ij}$ 代入凸能耗函数，理由见 `eq:shared:energy` 与 A11。

**单位与边界**：$d_{ij}$ 为 km，$\bar v$ 为 km/h，$\tau$ 为 h；$d_{ij}=0$ 时 $\tau=0$；弧长按给定道路距离，不做三角闭合（A4）。

### eq:shared:arrival 原始到位、等待与服务回放

**公式**

$$
t_j^k=t_i^{{\rm dep},k}+\tau_{ij}\big(t_i^{{\rm dep},k}\big),\qquad
w_j^k=\max(0,a_j-t_j^k),\qquad \delta_j^k=\max(0,t_j^k-b_j),
$$
$$
t_j^{s,k}=t_j^k+w_j^k=\max(a_j,t_j^k),\qquad t_j^{{\rm dep},k}=t_j^{s,k}+s,\qquad 8\le t_j^k\le 21 .
$$

**推导**

1. 车辆 $k$ 在客户 $i$ 于出发时刻 $t_i^{{\rm dep},k}=t_i^{s,k}+s$ 驶离，经行程时间 $\tau_{ij}$ 到达 $j$；该时刻 $t_j^k$ 是**原始到位时刻**，不含等待，行程时间以出发时刻求值。
2. 软时间窗按原始到位时刻判定（A6）：早到量取正部得等待 $w_j^k=\max(0,a_j-t_j^k)$，晚到量取正部得惩罚 $\delta_j^k=\max(0,t_j^k-b_j)$。
3. 服务开始时刻 $t_j^{s,k}=t_j^k+w_j^k=\max(a_j,t_j^k)$，服务时长 $s=1/3$ h 后于 $t_j^{{\rm dep},k}=t_j^{s,k}+s$ 出发驶向下一站。
4. $w_j^k$ 严格以原始到位时刻定义，故早到时 $w_j^k>0$ 不被压成 0；$\delta_j^k$ 与 $w_j^k$ 不会同时为正。
5. 由于 $a_j\le20.15<21$ 且 $t_j^k\le21$，有 $t_j^{s,k}\le21$；配合 $\tau_{\max}\approx14.37$ 与 $t_j^k\ge8$ 得 Big-M 所需上界（见 `eq:q1:twlink`）。

**单位与边界**：$t_j^k,t_j^{s,k},t_j^{{\rm dep},k},a_j,b_j,s,w_j^k,\delta_j^k,\tau$ 均为 h（绝对钟点）；$t_j^k\in[8,21]$，$w_j^k\delta_j^k=0$。

### eq:shared:twcost 软时间窗等待与惩罚成本

**公式**

$$
w_i^k=\max(0,a_i-t_i^k),\qquad \delta_i^k=\max(0,t_i^k-b_i),\qquad c_i^{{\rm tw},k}=c_ww_i^k+c_p\delta_i^k .
$$

**推导**

1. 早到量为 $a_i-t_i^k$，若为负则不等待，故取正部得 $w_i^k$；晚到量为 $t_i^k-b_i$，取正部得 $\delta_i^k$。此处 $t_i^k$ 是 `eq:shared:arrival` 定义的**原始到位时刻**，不是等待后的服务开始时刻。
2. 由于题面时间窗满足 $a_i\le b_i$，对同一原始到位时刻 $w_i^k$ 与 $\delta_i^k$ 不可能同时为正，二者互补。
3. 按题面单价 $c_w=20$ 元/h、$c_p=50$ 元/h 折算，得该客户时间窗成本 $c_i^{\rm tw}$。

**单位与边界**：$w_i,\delta_i$ 为 h，$c_w,c_p$ 为元/h，$c_i^{\rm tw}$ 为元且非负；早到不会同时被罚。

### eq:shared:fpk 燃油车油耗二次式

**公式**

$$
\mathrm{FPK}(v)=0.0025v^2-0.2554v+31.75\quad (\mathrm{L}/100\mathrm{km}).
$$

**推导**

1. 题面给出 U 型油耗—车速关系，按原图逐位核对系数得上式。
2. 求导：$\mathrm{FPK}'(v)=0.005v-0.2554$，驻点 $v^*=51.08$ km/h。
3. 二阶导 $\mathrm{FPK}''(v)=0.005>0$，故为凸函数，$v^*$ 是全局最小点。
4. 代入 $\mathrm{FPK}(v^*)\approx25.23>0$，故在 $[5,60]$ km/h 上恒正；题面三时段车速 9.8–55.3 km/h 全部落在稳健区间。

**单位与边界**：$v$ 为 km/h，FPK 为 L/100km；核算时除以 100 转为 L/km。

### eq:shared:epk 新能源车电耗二次式

**公式**

$$
\mathrm{EPK}(v)=0.0014v^2-0.12v+36.19\quad (\mathrm{kWh}/100\mathrm{km}).
$$

**推导**

1. 题面给出 U 型电耗—车速关系，系数按原图核对。
2. 求导：$\mathrm{EPK}'(v)=0.0028v-0.12$，驻点 $v^*=42.86$ km/h。
3. 二阶导 $\mathrm{EPK}''(v)=0.0028>0$，凸函数，$v^*$ 为全局最小点。
4. 代入 $\mathrm{EPK}(v^*)\approx33.62>0$，故在 $[5,60]$ km/h 上恒正。

**单位与边界**：$v$ 为 km/h，EPK 为 kWh/100km；核算时除以 100 转为 kWh/km。

### eq:shared:loadratio 等效装载率

**公式**

$$
\rho_k=\max\Big(\frac{\sum_i q_i^k}{Q_{t(k)}},\ \frac{\sum_i g_i^k}{\Pi_{t(k)}}\Big)\in[0,1].
$$

**推导**

1. 题面只给满载相对空载的单一能耗增幅，需把二维装载压缩为一个等效装载率。
2. 重量装载率 $\sum_i q_i^k/Q_{t(k)}$ 与容积装载率 $\sum_i g_i^k/\Pi_{t(k)}$ 分别度量两种容量的占用。
3. 取较大者作为等效装载率，反映"较紧约束"：只要任一维满载即视为满载，避免重载轻抛货被低估能耗。
4. 由容量约束 $\sum_i q_i^k\le Q_{t(k)}z_k\le Q_{t(k)}$、$\sum_i g_i^k\le \Pi_{t(k)}z_k\le \Pi_{t(k)}$，两项比值均不超过 1，故 $\rho_k\le1$；非负显然。

**单位与边界**：分子分母同单位，$\rho_k$ 无量纲；空车 $\rho_k=0$，满载 $\rho_k=1$。

### eq:shared:loadfactor 装载率能耗修正因子

**公式**

$$
\kappa_k=1+\alpha_k\rho_k,\qquad \alpha_F=0.40,\ \alpha_E=0.35 .
$$

**推导**

1. 题面给定满载能耗比空载高：燃油车 40%、新能源车 35%，即 $\rho_k=1$ 时 $\kappa_k=1+\alpha_k$。
2. 题面未给中间装载率的曲线，采用最简线性插值连接 $(0,1)$ 与 $(1,1+\alpha_k)$。
3. 因 $\alpha_k>0$，$\kappa_k$ 对 $\rho_k$ 严格单调上升；空车 $\kappa_k=1$，满载 $\kappa_k=1.40$ 或 $1.35$。

**单位与边界**：$\alpha_k$ 与 $\kappa_k$ 均无量纲，$\kappa_k\in[1,1.40]$。

### eq:shared:energy 弧能耗核算

**公式**

$$
F_{ij}^k=\frac{\kappa_k}{100}\sum_{p\in\mathcal P}\mathrm{FPK}(\mu_p)\,\ell_{ij,p}\quad(\mathrm L),\qquad
E_{ij}^k=\frac{\kappa_k}{100}\sum_{p\in\mathcal P}\mathrm{EPK}(\mu_p)\,\ell_{ij,p}\quad(\mathrm{kWh}),
$$
$$
\sum_{p\in\mathcal P}\ell_{ij,p}=d_{ij},\qquad \ell_{ij,p}\ge0 .
$$

**推导**

1. $\mathrm{FPK},\mathrm{EPK}$ 单位为每 100 km，除以 100 得单位里程能耗；乘该时段内行驶里程 $\ell_{ij,p}$（km）得该时段的分段能耗。
2. 对整条弧的分段能耗求和，再乘装载修正因子 $\kappa_k$，把空载能耗放大到实际装载状态；电耗同理。
3. 时段里程 $\ell_{ij,p}$ 由 `eq:shared:traveltime` 的分段积分自然给出：从出发时刻起逐段消耗 $d_{ij}$，每段消耗的里程即 $\ell_{ij,p}$。
4. 若改用弧平均速度 $d_{ij}/\tau_{ij}$ 代入二次式，会把变速弧压缩为单一速度，产生系统性偏差；偏差方向取决于时段组合，不能由 FPK 凸性单独断定。样本弧（08:00 出发 60 km，跨拥堵与顺畅两段）在 MODEL_PROBES.json 中给出两种口径的实测差值，主模型采用分段积分。

**单位与边界**：$\ell_{ij,p}$ 为 km，$F_{ij}^k$ 为 L，$E_{ij}^k$ 为 kWh，均非负；$d_{ij}=0$ 时各 $\ell_{ij,p}=0$，能耗为 0。

### eq:shared:carbon 碳排放折算

**公式**

$$
E^{\rm CO_2}_k=\eta F_k+\gamma E_k,\qquad F_k=\sum_{i,j}x_{ij}^kF_{ij}^k,\quad E_k=\sum_{i,j}x_{ij}^kE_{ij}^k .
$$

**推导**

1. 弧油耗与电耗按启用弧求和得单车全程能耗 $F_k$（L）与 $E_k$（kWh）。
2. 题面给碳转换系数 $\eta=2.547$ kg/L、$\gamma=0.501$ kg/kWh，线性折算得碳排。
3. 系数与能耗均非负，故 $E^{\rm CO_2}_k\ge0$。

**单位与边界**：$E^{\rm CO_2}_k$ 为 kg；折算对燃油车与新能源车分别适用各自能耗项。

## Q1 层

### eq:q1:objective 总配送成本

**公式**

$$
\min C^{\rm tot}=c_0\sum_{k\in\mathcal K}z_k+\sum_{k\in\mathcal K}\big(p_fF_k+p_eE_k+p_cE^{\rm CO_2}_k\big)+\sum_{k\in\mathcal K}\sum_{i\in\mathcal C}\big(c_ww_i^k+c_p\delta_i^k\big).
$$

**推导**

1. 启动成本：启用车辆数为 $\sum_k z_k$，每辆 400 元，得 $c_0\sum_k z_k$。
2. 能源费：燃油车油耗乘油价 $p_f=7.61$ 元/L，新能源车电耗乘电价 $p_e=1.64$ 元/kWh。
3. 碳成本：碳排 $E^{\rm CO_2}_k$ 乘 $p_c=0.65$ 元/kg。
4. 时间窗成本：早到等待与晚到惩罚分别乘 $c_w,c_p$，逐客户逐车求和。
5. 五项合成统一目标，Q2/Q3 原样继承，保证跨问可比。

**单位与边界**：各项均为元，$C^{\rm tot}\ge0$；拆单不额外计启动成本（A3）。

### eq:q1:capacity 载重与容积容量约束

**公式**

$$
\sum_{i\in\mathcal C}q_i^k\le Q_{t(k)}z_k,\qquad \sum_{i\in\mathcal C}g_i^k\le \Pi_{t(k)}z_k,\qquad \forall k\in\mathcal K .
$$

**推导**

1. 未启用车辆 $z_k=0$ 时右端为 0，强制 $q_i^k=g_i^k=0$；启用时右端为车型容量。
2. Big-M 采用物理紧界 $Q_{t(k)}$、$\Pi_{t(k)}$，不引入任意大数。
3. 等价改写 $Q_{t(k)}z_k=Q_{t(k)}-Q_{t(k)}(1-z_k)$，便于分支定界处理。

**单位与边界**：重量约束两端为 kg，容积约束两端为 m³；$z_k\in\{0,1\}$。

### eq:q1:split 拆单需求平衡

**公式**

$$
\sum_{k\in\mathcal K}q_i^k=W_i,\qquad \sum_{k\in\mathcal K}g_i^k=V_i,\qquad 0\le q_i^k\le W_iy_i^k,\quad 0\le g_i^k\le V_iy_i^k .
$$

**推导**

1. 客户 $i$ 的总交付量等于其需求，允许由多辆车分担，故对 $k$ 求和取等号。
2. 若 $y_i^k=0$（车辆 $k$ 不服务 $i$），上界为 0，强制该车辆不向 $i$ 交付。
3. 由于 $\max_i W_i=12197.65$ kg $>3000$ kg，单车型无法独立服务，拆单是可行性前提。

**单位与边界**：$q_i^k,W_i$ 为 kg，$g_i^k,V_i$ 为 m³，均非负；$\mathcal C^{+}$ 之外需求为 0。

### eq:q1:flow 路径流平衡与中心进出

**公式**

$$
\sum_{j\in\mathcal N}x_{ij}^k=y_i^k,\quad \sum_{j\in\mathcal N}x_{ji}^k=y_i^k\quad(\forall i\in\mathcal C),
$$
$$
\sum_{j\in\mathcal C^{+}}x_{0j}^k=\sum_{j\in\mathcal C^{+}}x_{j0}^k=z_k .
$$

**推导**

1. 对每个被服务客户，入弧数等于出弧数等于 1，保证恰好一次进入与离开。
2. 配送中心是每辆启用车的起终点，出弧数等于入弧数等于 $z_k$。
3. 未启用车辆 $z_k=0$ 时无中心出入弧；$x_{ij}^k$ 为 0/1，和为整数。

**单位与边界**：$x,y,z$ 均无量纲 0/1；逐点一次进出仍可能产生孤立小环，由 `eq:q1:subtour` 消除。

### eq:q1:subtour 子回路消除

**公式**

$$
\sum_{j\in\mathcal N}f_{ji}^k-\sum_{j\in\mathcal N}f_{ij}^k=q_i^k\quad(i\in\mathcal C^{+}),\qquad 0\le f_{ij}^k\le U_kx_{ij}^k,\quad U_k=\sum_{i\in\mathcal C^{+}}q_i^k .
$$

等价的时间顺序变量（MTZ）形式为

$$
u_j^k\ge u_i^k+1-M_{\rm sub}\big(1-x_{ij}^k\big),\qquad M_{\rm sub}=|\mathcal C^{+}|.
$$

**推导**

1. 单商品流从中心携带 $U_k$ 出发，每服务一个客户卸载 $q_i^k$，故净流入等于该客户需求。
2. 若存在不含中心的孤立环，对该环所有节点求和，左边因环内弧相互抵消为 0，右边为 $\sum_{i\in\text{环}}q_i^k>0$，矛盾，故孤立环被排除。
3. $f_{ij}^k\le U_kx_{ij}^k$ 保证只有选中弧才能载流。
4. MTZ 替换把 $u_j^k-u_i^k\ge1-M_{\rm sub}(1-x_{ij}^k)$ 展开为 $u_j^k-u_i^k-1+M_{\rm sub}-M_{\rm sub}x_{ij}^k$，代数等价；$M_{\rm sub}$ 取客户数而非任意大数。

**单位与边界**：$f,U,q$ 为 kg，$u$ 为顺序序号无量纲，$M_{\rm sub}$ 无量纲。

### eq:q1:twlink 时间窗约束线性化

**公式**

$$
t_j^k\ \ge\ t_i^{s,k}+s+\tau_{ij}\big(t_i^{s,k}+s\big)-M_{\rm tw}\big(1-x_{ij}^k\big),
$$
$$
t_j^k\ \le\ t_i^{s,k}+s+\tau_{ij}\big(t_i^{s,k}+s\big)+M_{\rm tw}\big(1-x_{ij}^k\big),
$$
$$
w_j^k\ge a_j-t_j^k,\qquad \delta_j^k\ge t_j^k-b_j,\qquad 8\le t_i^k\le 21,\qquad t_0^{{\rm dep},k}=8,\qquad M_{\rm tw}=28\ \mathrm h .
$$

**推导**

1. 当 $x_{ij}^k=1$ 时两条不等式同时收紧为等式 $t_j^k=t_i^{s,k}+s+\tau_{ij}(t_i^{s,k}+s)$，把原始到位时刻**锁定**，求解器不能通过上推 $t_j^k$ 到 $a_j$ 来抹掉等待成本。对于 $i=0$ 的出库弧，取 $t_0^{{\rm dep},k}=8$，故首客原始到位时刻同样被锁定。
2. 下界失效需 $M_{\rm tw}\ge\max\big(t_i^{s,k}+s+\tau_{ij}-t_j^k\big)$：上界 $t_i^{s,k}\le21$、$s=1/3$、$\tau_{\max}=140.851/9.8\approx14.37$、$t_j^k\ge8$，得 $M_{\rm tw}\ge27.70$。
3. 上界失效需 $M_{\rm tw}\ge\max\big(t_j^k-t_i^{s,k}-s-\tau_{ij}\big)$：$t_j^k\le21$、$t_i^{s,k}\ge8$、$\tau_{ij}\ge0$，得 $M_{\rm tw}\ge12.67$。两向取大并向上取整为 28 h。
4. 单纯取 $M=13$ 不成立：反例 $x_{ij}^k=0,\ t_i^{s,k}=20,\ s=1/3,\ \tau_{ij}=4,\ t_j^k=10$ 时下界右端 $20+1/3+4-13=11.33>10$，未选弧约束误生效；取 28 后为 $20+1/3+4-28=-3.67<10$，约束失效。
5. 在锁定 $t_j^k$ 后，因 $c_w>0$ 最优时 $w_j^k=\max(0,a_j-t_j^k)$ 且可能严格为正；同理 $\delta_j^k=\max(0,t_j^k-b_j)$。若只保留单侧下界，单车末客可取 $t_i=a_i$ 使 $w_i=0$，与题面早到 20 元/h 冲突，故本式必须是双侧等式。

**单位与边界**：$t,w,\delta,\tau,s,M_{\rm tw}$ 均为 h；$t^k\in[8,21]$，$w_j^k\delta_j^k=0$。

## Q2 层

### eq:q2:zone 区内客户判定（Q2 专用口径）

**公式**

$$
\zeta_i=\mathbf 1\big[x_i^2+y_i^2\le R^2\big],\qquad R=10 .
$$

**推导**

1. 由 `eq:shared:greenzone` 的等价变换得到同一判定式，Q2 中用于界定限行的空间范围。
2. 对 98 户逐一判定，区内 15 户（编号 1–15），其中 1、14、15 无订单，实际受约束 12 户。
3. 判定使用坐标表实算，不采用正文所述 30 户，符合补充说明"按实际计算确定"。

**单位与边界**：$x_i,y_i,R$ 为 km，$x_i^2+y_i^2$ 为 km²，$\zeta_i$ 无量纲。

### eq:q2:ban 燃油车禁入停留区间析取约束

**公式**

对 $k\in\mathcal K^{F}$、$i\in\mathcal G$，引入 $\lambda_i^k\in\{0,1\}$（1 表示 08:00 前离开），满足

$$
t_i^{{\rm dep},k}\le T^{\rm ban}_{\rm start}+M^{\rm ban}\big(1-\lambda_i^k\big)+M^{\rm ban}\big(1-y_i^k\big),
$$
$$
t_i^k\ge T^{\rm ban}_{\rm end}-M^{\rm ban}\lambda_i^k-M^{\rm ban}\big(1-y_i^k\big),\qquad T^{\rm ban}_{\rm start}=8,\ T^{\rm ban}_{\rm end}=16,\ M^{\rm ban}=24 ,
$$
$$
t_i^{{\rm dep},k}=t_i^{s,k}+s=\max(a_i,t_i^k)+s .
$$

**推导**

1. 限行禁止燃油车在 $(8,16)$ 内停留于区内，须使整个停留区间 $[t_i^k,t_i^{{\rm dep},k}]$ 与 $(8,16)$ 不相交；因 $t_i^{{\rm dep},k}\ge t_i^k$，这等价于"离开时刻 $\le8$"或"到位时刻 $\ge16$"，用 $\lambda_i^k$ 选择两支。
2. $\lambda_i^k=1,y_i^k=1$：上式为 $t_i^{{\rm dep},k}\le8$，下式右端 $16-24=-8$ 失效，即必须在 8 点前完成等待与服务并离开。区内客户时间窗起点均不早于 09:09，等待使 $t_i^{{\rm dep},k}\ge a_i+s\ge9.48>8$，故该分支对有订单区内客户事实上不可行。
3. $\lambda_i^k=0,y_i^k=1$：上式为 $t_i^{{\rm dep},k}\le8+24=32$ 失效，下式为 $t_i^k\ge16$，即必须 16 点后到位；此时停留区间完全落在禁入时段之后。
4. $y_i^k=0$ 时两式均松弛失效，不访问不触发限行；新能源车不在约束集合内。
5. $M^{\rm ban}$ 的推界：上式需松弛时右端为 $8+M^{\rm ban}$（$\lambda=1,y=0$）或 $8+2M^{\rm ban}$（$\lambda=0,y=0$），而 $t_i^{{\rm dep},k}\le21+s\approx21.33$，故需 $M^{\rm ban}\ge13.33$；下式需松弛时右端为 $16-M^{\rm ban}$，而 $t_i^k\ge8$，故需 $M^{\rm ban}\ge8$。综合取 24 留裕度。$\lambda_i^k=0,y_i^k=1$ 时下式右端恒为 16，是晚到分支被激活，不能用于推界。

**单位与边界**：$t,t^{{\rm dep}},T^{\rm ban}_{\rm start},T^{\rm ban}_{\rm end},M^{\rm ban}$ 均为 h；$\lambda,y$ 无量纲 0/1；停留区间 $[t_i^k,t_i^{{\rm dep},k}]$ 与开区间 $(8,16)$ 无交。

### eq:q2:impact 政策影响量

**公式**

$$
\Delta C=C_2^{*}-C_1^{*},\qquad \Delta E^{\rm CO_2}=E^{\rm CO_2}_2-E^{\rm CO_2}_1,\qquad \Delta n_t=n_t^{(2)}-n_t^{(1)} .
$$

**推导**

1. $C_1^{*},E^{\rm CO_2}_1,n_t^{(1)}$ 来自 Q1 最优解，$C_2^{*},E^{\rm CO_2}_2,n_t^{(2)}$ 来自 Q2 最优解，两者用同一目标与同一单位。
2. 记 $\mathcal F_1,\mathcal F_2$ 为 Q1、Q2 可行域。因 Q2 仅增加 `eq:q2:ban`，有 $\mathcal F_2\subseteq\mathcal F_1$。
3. 对最小化问题，可行域缩小不降低最优值，故 $C_2^{*}\ge C_1^{*}$，即 $\Delta C\ge0$；这是结构性证明，不依赖数值求解器。
4. 碳排方向不确定：车型替换可能降碳，绕行与等待可能增碳，故不对 $\Delta E^{\rm CO_2}$ 作符号断言。

**单位与边界**：$\Delta C$ 为元，$\Delta E^{\rm CO_2}$ 为 kg，$\Delta n_t$ 为辆。

## Q3 层

### eq:q3:replan 前缀固定与滚动重优化

**公式**

$$
r_k=d_{u_kv_k}-\int_{T_k^{\rm dep}}^{\theta_e}\bar v(s)ds,\qquad
\tau^{\rm rem}_k=\min\Big\{\Delta\ge0:\int_{\theta_e}^{\theta_e+\Delta}\bar v(s)ds=r_k\Big\},
$$
$$
W_i(\theta_e)=W_i-\sum_{k:\,i\in S_k^{\rm done}(\theta_e)}q_i^k,\qquad V_i(\theta_e)=V_i-\sum_{k:\,i\in S_k^{\rm done}(\theta_e)}g_i^k ,
$$
$$
L_k^{w}(\theta_e)=\sum_{i\in\mathcal C^{+}(\theta_e)}q_i^k+\sum_{i:\,\text{取消}}\chi_i^{w,k},\qquad
\sum_{i\in\mathcal C^{+}(\theta_e)}\tilde q_i^k+r_k^{w}=L_k^{w}(\theta_e),
$$
$$
\min\ C^{\rm past}+c_0\sum_{k\in\mathcal K^{\rm av}(\theta_e)}z_k+\sum_{k}\big(p_fF_k^{\rm rem}+p_eE_k^{\rm rem}+p_cE^{\rm CO_2,\rm rem}_k\big)+\sum_{k,i}\big(c_ww_i^k+c_p\delta_i^k\big).
$$

**推导**

1. 事件时刻 $\theta_e$，已服务客户从剩余需求中扣除，得剩余需求 $W_i(\theta_e),V_i(\theta_e)$，均非负。
2. 已完成弧与已送达货物不可回溯，其成本 $C^{\rm past}$ 作为常数保留，使事件前后成本可比。
3. 在途弧 $(u_k,v_k)$ 的已行驶里程为 $\int_{T_k^{\rm dep}}^{\theta_e}\bar v(s)ds$，剩余距离 $r_k$ 与剩余行程时间 $\tau^{\rm rem}_k$ 均按 `eq:shared:traveltime` 的分段速度重新积分，不对单一 $\tau_{u_kv_k}(T_k^{\rm dep})$ 做线性扣减，否则跨时段弧会与 Q1 口径不一致。
4. 初始车载量包含仍在服务客户的交付量与取消客户在车残余 $\chi_i^{w,k}$；显式回库量 $r_k^{w}$ 或改送量 $\tilde q_i^k$ 平衡这部分货物，避免静默丢弃。
5. 重优化问题沿用 Q1 全部约束（含 $s$ 与 $M_{\rm tw}=28$），只把初始节点、时刻、车载量替换为事件时刻状态，可行域是 Q1 的子集。

**单位与边界**：$W_i(\theta_e),V_i(\theta_e),\chi^{w},\chi^{v},r^{w},r^{v},\tilde q,\tilde g$ 为 kg 或 m³；$r_k,d_{u_kv_k}$ 为 km；$\tau^{\rm rem}_k,\theta_e,T_k^{\rm dep}$ 为 h；$C^{\rm past}$ 与目标各项为元。

### eq:q3:events 四类事件的算子

**公式**

$$
\text{取消}:\ W_i(\theta_e)\leftarrow0,\ V_i(\theta_e)\leftarrow0,\ \chi_i^{w,k},\chi_i^{v,k}\ \text{计入初始车载并由}\ r_k^{w},r_k^{v},\tilde q_i^k\ \text{平衡},
$$
$$
\text{新增}:\ W_i(\theta_e)\leftarrow W_i(\theta_e)+\Delta W_i,\ V_i(\theta_e)\leftarrow V_i(\theta_e)+\Delta V_i,
$$
$$
\text{改址}:\ d'_{ij}=\xi\sqrt{(x_i'-x_j)^2+(y_i'-y_j)^2},\ \xi=\frac{\sum_{a<b}d_{ab}}{\sum_{a<b}\sqrt{(x_a-x_b)^2+(y_a-y_b)^2}},
$$
$$
\text{改窗}:\ a_i\leftarrow a_i',\ b_i\leftarrow b_i' .
$$

**推导**

1. 取消事件把该客户剩余需求清零、撤销未执行停靠；已装在该客户名下的货物 $\chi_i^{w,k},\chi_i^{v,k}$ 仍实体在车上，须由回库变量 $r_k^{w},r_k^{v}$ 或改送交付量 $\tilde q_i^k,\tilde g_i^k$ 显式平衡，不允许静默丢弃。
2. 新增订单指向已有客户编号（与订单表结构一致），不新增节点，距离矩阵不变，故只累加需求并更新时间窗。
3. 地址变更更新坐标后重算该客户到其余节点的距离：以原矩阵与坐标的全局平均绕行系数 $\xi$ 乘新欧氏距离得估计值 $\tilde d'_{ij}$。$\xi$ 是跨全部节点的统计工程近似，不是严格推导：路网绕行系数随位置变化，且原矩阵有 3572 对违反三角不等式，单一标量不能保证与真实道路距离一致。故主结果改用变更客户邻域内已知节点的距离做局部重算，$\tilde d'_{ij}$ 仅作为近似对照，并在灵敏度中按绕行系数 $\pm10\%$ 检验。
4. 时间窗调整只改回放参数 $a_i,b_i$，不改需求与弧长；四类算子均作用在剩余需求与参数上，不改变已执行前缀。

**单位与边界**：$W,V,\Delta W,\Delta V,\chi^{w},\chi^{v},r^{w},r^{v},\tilde q,\tilde g$ 为 kg 或 m³（非负）；$d'_{ij},d_{ab}$ 为 km；$\xi$ 无量纲；$a_i',b_i'$ 为 h。
