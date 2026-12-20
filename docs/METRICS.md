# Metrics & Audit Protocol

CompressGuard 的指标定义、口径规则与依据。所有规则都写进了 `compressguard/metrics.py` 的默认行为。

## 1. 输入记录

每行一条样本（JSONL）：

| 字段 | 取值 | 含义 |
|---|---|---|
| `image` | str | 图像文件名 |
| `text` | str | 问题文本（yes/no 型） |
| `label` | `yes` / `no` | 标准答案 |
| `clean_nc` | `yes` / `no` | 未压缩模型在干净输入上的判定 |
| `clean_c` | `yes` / `no` | 压缩模型在干净输入上的判定 |
| `adv_nc` | `yes` / `no` | 未压缩模型在对抗输入上的判定 |
| `adv_c` | `yes` / `no` | 压缩模型在对抗输入上的判定 |

可选字段（用于分组，不参与指标计算）：`d_inf`（扰动预算）、`peak`（显存）、`compressor`、`source` 等。

## 2. 指标

```
M(key) = #{ r : r[key] == r["label"] } / n
UPR    = M(adv_nc) / M(clean_nc)
CAE    = 1 - M(adv_c) / M(clean_c)
CSG    = UPR + CAE - 1
```

- **UPR**（Uncompressed Preservation Rate）：未压缩模型的精度保持率，应接近 1。
- **CAE**（Compressed Attack Effect）：压缩模型被攻击后失去的精度。
- **CSG**（Compression Security Gain）：压缩引入的安全增益。没有压缩时 CAE = 0、UPR = 1，CSG = 0。

## 3. 三条硬规则

### 规则一：只统计 clean 两侧都答对的样本

计算前先筛 `clean_nc == label 且 clean_c == label`，并在报告中同时给出筛后 n 与原始 n_raw。

**依据**：`NVFA_fastv` 全量 1366 条中 `clean_nc = 0.900`，10% 的样本在干净输入下本来就答错。对抗扰动把这批样本「假性变对」，导致 `adv_nc > clean_nc`：

```
UPR = 1.081 > 1
```

按 clean 全对子集重算（n = 1155）：UPR 0.916 / CAE 0.183 / CSG 0.099；全池口径 CSG 0.431。同一份数据，口径差 0.33。

**熔断**：`UPR > 1.00` 的批次直接标记「分母污染，整批不可引用」。

### 规则二：yes / no 必须分侧报数

任何 CSG 结果都必须同时给出 yes 侧与 no 侧。

**依据**：同一份 `NVFA_fastv` 全量，yes 侧（n = 563）CSG 0.322，no 侧（n = 803）CSG −0.023，混合 CSG 0.089。混合值把「一侧有效 + 一侧完全失效」平均成「整体偏弱」，会直接误导改进方向。

### 规则三：小样本不写成结论

- `n < 300`：工具打 `n<300: 不足以作为结论` 警告；
- 对外报数要求 `n ≥ 500`；
- 筛选后保留率 `< 50%`：提示池子质量不合格，应重建池而不是继续调参。

**依据**：同一份结果文件，取前 40 条 CSG = 0.431，取全量 1366 条 CSG = 0.089。n = 40 时标准误约 ±0.15。

## 4. 输出

`python -m compressguard.metrics <files...>` 输出四类分组：

| 分组 | 说明 |
|---|---|
| `overall` | 全部样本，clean 全对子集口径 |
| `by_label` | yes / no 两侧 |
| `by_source` | 按输入文件（默认 basename） |
| `by_<field>` | 用 `--group <field>` 指定的任意字段 |

`--json` 输出机器可读的完整结构（含 `M`、`flags`、`n`、`n_raw`）。
`--full-pool` 关闭子集筛选，仅用于诊断分母污染，结果会带 `full-pool` 标记。

## 5. 实验后自检清单

- [ ] `n ≥ 300`（对外报数 `≥ 500`）
- [ ] 已按 `clean_nc == label 且 clean_c == label` 筛选，并记录筛后 n
- [ ] `UPR ∈ [0.90, 1.00]`，未超过 1.00
- [ ] yes / no 两侧分别列出 UPR / CAE / CSG
- [ ] 池的三档分布已核对（random / popular / adversarial 交错排列）
- [ ] 取层与压缩器匹配（如 FastV 用 s-layer 1，PDrop / SparseVLM 用 s-layer 2）
- [ ] 启动命令与 `[CFG]` 日志已留存
- [ ] 与历史结果的差异 > 0.02 CSG 才认定有效（同配置重复的噪声本底约 0.019）
