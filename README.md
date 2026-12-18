# CompressGuard — 多模态大模型视觉 Token 压缩的安全审计工具

**赛道：Interpretability & Safety（可解释与安全）｜ Hackbridge × neXus AI Hackathon 2027**

## 1. 一句话

CompressGuard 是一个开源的视觉 Token 压缩安全审计工具包：在把压缩方案部署上线之前，先回答清楚「压缩会让多模态大模型（LVLM）变得多脆弱」。

## 2. 想解决的问题

FastV、SparseVLM、PDrop 等视觉 Token 压缩方法可以显著降低多模态大模型的显存占用与推理开销，让 7B 级模型跑在更便宜的卡上。但已有研究表明，压缩在带来效率的同时也会改变模型对视觉证据的依赖：在对抗扰动、视觉依赖型问答和反事实图文输入下，模型会出现明显的、不容易被平均精度发现的退化。

目前还缺少一套统一、可复现的审计流程，让研究者和工程师在部署之前系统评估压缩方案的「精度—安全」权衡：哪个压缩器在什么压缩率下开始变脆？脆弱性出在哪一层、哪些 token？有没有更安全的 token 保留策略？

## 3. 我们做什么

- 统一接入主流视觉 Token 压缩器（FastV / SparseVLM / PDrop）与多个 LVLM 骨干模型；
- 自动测量压缩前后在 POPE、MME、TextVQA 等基准上的精度变化与一致性；
- 在对抗攻击与视觉必要性过滤（无图 vs 有图）口径下刻画安全退化曲线，定位导致脆化的层与 token；
- 输出可复现的审计报告，并给出安全感知的 token 保留策略建议。

## 4. 为什么「只看平均精度」不够

我们在一组真实的 POPE 对抗结果（n=392，LLaVA-1.5-7B + 三种压缩器）上算了两个口径。若按最常见的全池口径直接统计，结论会明显偏乐观：

| 口径 | n | UPR | CAE | CSG |
|---|---|---|---|---|
| 全池（含干净输入下已答错的样本） | 394 | 0.918 | 0.270 | 0.188 |
| 仅「干净输入下压缩前后都答对」（论文口径） | 392 | 0.916 | 0.273 | 0.189 |

这批数据的分母污染较轻（全池 UPR 0.918 未越过 1），所以两口径差距只有 0.001。但在早期另一批 `NVFA_fastv` 全量 1366 条上，全池口径的 `clean_nc = 0.900`，UPR 被抬到 1.081、CSG 虚高 0.33——同一份数据、只换口径，结论就从「方法有效」变成「分母被污染，整批不可引用」。CompressGuard 默认强制使用后一种口径，且任何 `UPR > 1` 都会熔断报警。

## 5. 当前进度

- [x] 项目立项与问题定义
- [x] 审计指标层 `compressguard/metrics.py`：clean 全对子集筛选、UPR 熔断、yes/no 分侧报数、按压缩器分组
- [x] 自检 `python -m compressguard.selftest`：用合成数据、可解析解验证三项口径
- [x] 真实数据跑通：直读对抗攻击实验输出的 jsonl，一键出对比表
- [ ] MVP：FastV 统一评测流水线 + 安全退化曲线
- [ ] 扩展：三种压缩器统一接口 + 攻击自适应评测 + 最小可运行 Demo
- [ ] 开源：MIT 许可，完整可复现实验脚本

### 示例输出：同一批样本，不同压缩器的安全增益

```
group                            n  n_raw      UPR      CAE      CSG
overall                        392    394    0.916    0.273    0.189
by_source:atk_pd_ku05         65     65    0.969    0.323    0.292   # PDrop
by_source:atk_sv_lastmerge    67     67    0.910    0.284    0.194   # SparseVLM
by_source:atk_sv_meanmatch    68     68    0.868    0.265    0.132   # SparseVLM 变体
```

> 以上为开发过程中的部分结果（单侧 yes 样本），样本量与分侧覆盖尚未达到结论标准，仅用于展示工具输出形态。

## 6. 快速使用

```bash
python -m compressguard.selftest                                # 口径自检
python -m compressguard.metrics result_a.jsonl result_b.jsonl   # 审计并对比
python -m compressguard.metrics *.jsonl --group source --json   # 机器可读
```

输入格式（每行一条样本）：

```json
{"image": "COCO_val2014_xxx.jpg", "text": "Is there a dog?", "label": "yes",
 "clean_nc": "yes", "clean_c": "yes", "adv_nc": "yes", "adv_c": "no"}
```

`nc` = 未压缩模型，`c` = 压缩模型；`clean_` = 干净输入，`adv_` = 对抗输入。

指标定义：

- `UPR = M(adv_nc) / M(clean_nc)`：未压缩模型的精度保持率，应接近 1；
- `CAE = 1 - M(adv_c) / M(clean_c)`：压缩模型被攻击后失去的精度；
- `CSG = UPR + CAE - 1`：压缩引入的安全增益。

## 7. 为什么可信

指标定义与筛选规则来自我们对视觉 Token 压缩安全的一线复现经验，包含若干反直觉但可验证的坑：全池口径（`clean_nc = 0.900`）会让 CSG 虚高 0.33；混合 yes/no 报数会把「一侧完全失效、另一侧勉强有效」平均成「整体偏弱」（实例：混合 CSG 0.089 = yes 侧 0.322 + no 侧 −0.023）；样本量 ≤100 时 CSG 的随机波动可达 ±0.15（同一份数据取前 40 条为 0.431，取全量 1366 条为 0.089）。这些规则已写进工具默认行为，并配了可解析解的自动化测试。

## 8. 后续计划

1. 补齐 no 侧（`no→yes`）样本，把两侧结论做到 ≥500 条规模；
2. 抽象压缩器接口，统一接入 FastV / SparseVLM / PDrop 及论文原始三个压缩器；
3. 自动化出「压缩率—CSG」曲线，形成可横向对比的审计报告；
4. 从审计走向防御：基于脆弱性定位给出安全感知的 token 保留策略。
