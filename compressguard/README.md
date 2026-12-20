# compressguard

Core package of CompressGuard: security metrics and CLI for vision token
compression audit.

- `metrics.py` — reads JSONL evaluation records, computes UPR / CAE / CSG
  (overall, per label side, per group) with the clean-correct subset filter
  and the UPR breaker enabled by default.
- `selftest.py` — synthetic, analytically checkable protocol tests.

```bash
python -m compressguard.selftest
python -m compressguard.metrics ../samples/demo.jsonl --group compressor
```

See the repository root [README](../README.md) for the full documentation and
[docs/METRICS.md](../docs/METRICS.md) for the audit protocol.
