# compressguard

CompressGuard 的核心包：视觉 Token 压缩安全审计指标与命令行工具。

- `metrics.py`：读 jsonl → 输出 UPR / CAE / CSG（混合、分侧、分组），强制 clean 全对子集与 UPR 熔断。
- `selftest.py`：合成数据可解析解自检。

```bash
python -m compressguard.selftest
python -m compressguard.metrics ../samples/demo.jsonl
```

完整说明见仓库根目录 [README](../README.md)。
