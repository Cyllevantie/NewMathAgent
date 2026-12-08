# D57 · SHAP 蜂群图（`shap_beeswarm`）

**类型**：samples × features SHAP values + feature values
**用途**：SHAP 值按特征分行的蜂群散点；颜色表示特征值高低
**不适用**：没有真实 SHAP 值/特征值；样本太少时
**退路**：feature_importance / dot_interval

## 数据契约

- 必需字段：features, shap_values, feature_values
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
