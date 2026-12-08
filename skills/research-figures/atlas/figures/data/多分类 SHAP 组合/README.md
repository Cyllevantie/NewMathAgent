# D61 · 多分类 SHAP 组合（`multiclass_shap_combo`）

**类型**：importance matrix + per-class SHAP matrices + feature values
**用途**：多分类模型：左侧用堆叠重要性条比较各类别，右侧每个类别一个 SHAP 蜂群面板
**不适用**：只有一个类别时用 D57；只需要重要性排序时用 D56
**退路**：D56 / D57 / D31

## 数据契约

- 必需字段：importances, shap_by_class, feature_values
- `draw(fig, importances, shap_by_class, feature_values, ...)`：`importances` 形状 `(特征数, 类别数)`；`shap_by_class` 每个类别一个 `(样本数, 特征数)` 矩阵；`feature_values` 形状 `(样本数, 特征数)`。
- `requires`：D56（左侧堆叠条）+ D57（右侧蜂群）。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 组合绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、面板位置、类别范围在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
