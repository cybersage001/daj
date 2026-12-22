# CompressGuard

**Security audit for vision token compression in multimodal LLMs.**

Hackbridge × neXus AI Hackathon 2027 · Track: Interpretability & Safety

English | [简体中文](README.zh-CN.md)

---

## Live demo

<https://compressguard-audit.app.workbuddy.host/?sharecode=5NSRVLFOD5>

(GitHub Pages mirror: <https://cybersage001.github.io/daj/> — activate via Settings → Pages → main / docs.)

A static, in-browser version of the audit (`docs/index.html`, everything runs
locally in the page). It loads the bundled real partial results (394 rows) or
any local JSONL file, and computes UPR / CAE / CSG with the same rules as
`compressguard/metrics.py`.

## What it is

CompressGuard is an open-source audit toolkit that answers one question before a
vision token compression method goes into production:

> **How fragile does compression make a multimodal LLM?**

It reads per-sample outputs from adversarial evaluation (POPE-style yes/no
questions), computes the security metrics **UPR / CAE / CSG** under a strict,
reproducible protocol, and reports results per label side and per compressor —
instead of hiding failures inside a single average number.

## The problem

Vision token compression (FastV, SparseVLM, PDrop, …) cuts memory and latency
for large vision-language models (LVLMs) and makes 7B-class models affordable.
The efficiency gain is real, but recent work shows that compression also changes
how a model relies on visual evidence: under adversarial perturbations and
visual-dependence questions, accuracy drops in ways average benchmark numbers
do not reveal.

Teams deploying compression have no shared, reproducible way to ask: which
compressor becomes fragile first, at what compression ratio, and on which
samples? Existing evaluation scripts differ in protocol details that can move
the headline number by more than 0.3 CSG (see below).

## What CompressGuard does

- Reads per-sample evaluation records (JSONL) and computes **UPR / CAE / CSG**
  under a strict default protocol:
  - counts only samples where the compressed and uncompressed models were both
    correct on the clean input;
  - raises a hard "denominator pollution" flag when `UPR > 1` — such a batch is
    not quotable;
  - always splits results into the yes side and the no side, and can group by
    compressor, perturbation budget, or any field present in the record.
- Warns when the sample size is too small to support a conclusion (`n < 300`)
  or when the clean-correct subset keeps less than 50% of the raw samples.
- Ships with a synthetic, analytically checkable self-test.

## Metrics

For a set of samples, each carrying `label ∈ {yes, no}` and four correctness
fields (`clean_nc`, `clean_c`, `adv_nc`, `adv_c`):

| Symbol | Definition | Meaning |
|---|---|---|
| UPR | `M(adv_nc) / M(clean_nc)` | accuracy retention of the **uncompressed** model; should stay near 1 |
| CAE | `1 − M(adv_c) / M(clean_c)` | accuracy the **compressed** model loses under attack |
| CSG | `UPR + CAE − 1` | security gain introduced by compression |

`nc` = uncompressed model, `c` = compressed model; `clean_` = clean input,
`adv_` = adversarial input; `M(key)` = fraction of samples where that column's
judgment equals `label`.

See [docs/METRICS.md](docs/METRICS.md) for the full protocol and the evidence
behind each rule.

## Quick start

```bash
# 1. verify the metric definitions against synthetic ground truth
python -m compressguard.selftest

# 2. audit one or more result files
python -m compressguard.metrics result_a.jsonl result_b.jsonl

# 3. group by compressor, machine-readable output
python -m compressguard.metrics results/*.jsonl --group compressor --json

# 4. diagnostic full-pool view (never for reporting)
python -m compressguard.metrics result_a.jsonl --full-pool
```

Input format — one JSON object per line:

```json
{"image": "COCO_val2014_xxx.jpg", "text": "Is there a dog?", "label": "yes",
 "clean_nc": "yes", "clean_c": "yes", "adv_nc": "yes", "adv_c": "no"}
```

Try it on the bundled synthetic sample:

```bash
python -m compressguard.metrics samples/demo.jsonl --group compressor
```

`samples/demo.jsonl` contains 180 **synthetic** records generated to show the
output format. Its numbers are not experimental results.

## Example output (real partial results)

Six POPE adversarial result files from our own reproduction (LLaVA-1.5-7B,
three compressors, yes-side samples only, 394 raw rows):

```
group                            n  n_raw      UPR      CAE      CSG
overall                        392    394    0.916    0.273    0.189
by_label:yes                      392    393    0.916    0.273    0.189
by_label:no                         0      1        -        -        -
by_source:atk_pd_b2.jsonl           59     61    0.966    0.237    0.203
by_source:atk_pd_ku05.jsonl         65     65    0.969    0.323    0.292
by_source:atk_sv_ku05.jsonl         68     68    0.882    0.250    0.132
by_source:atk_sv_lastmerge.jsonl    67     67    0.910    0.284    0.194
by_source:atk_sv_lastnomerge.jsonl    65     65    0.908    0.277    0.185
by_source:atk_sv_meanmatch.jsonl    68     68    0.868    0.265    0.132
```

> Caveat: these files are single-side (yes) and below the 300-sample threshold;
> they demonstrate the tool's output, not a final conclusion.

## Why the default protocol matters

All numbers below come from our reproduction log. Each is reproducible from the
same JSONL by changing only the aggregation rule.

- **Full-pool denominator pollution.** On `NVFA_fastv` (1366 samples), 10% of
  samples were already wrong on the clean input. Adversarial perturbation
  flipped some of them to "correct", pushing the uncompressed accuracy up:
  `UPR = 1.081` (impossible), full-pool `CSG = 0.431`. On the clean-correct
  subset (n = 1155): `UPR = 0.916, CAE = 0.183, CSG = 0.099`. Same data, 0.33
  CSG difference from the aggregation rule alone.
- **Mixed sides hide a dead half.** On the same data, yes-side `CSG = 0.322`
  while no-side `CSG = −0.023`; the mixed value 0.089 reads as "weak method"
  when the truth is "one side works, the other does not".
- **Small samples are noise.** Truncating the same result file to the first 40
  rows gives `CSG = 0.431`; the full 1366 rows give 0.089 (standard error
  ≈ ±0.15 at n = 40).

## Repository layout

```
compressguard/
  metrics.py      metric computation + CLI (UPR / CAE / CSG, subset filter, flags)
  selftest.py     synthetic ground-truth checks for the protocol
  __init__.py
samples/
  demo.jsonl      180 synthetic records showing the input format
docs/
  index.html      browser demo (single page, works offline)
  METRICS.md      full protocol, evidence, and checklist
README.md         this file
README.zh-CN.md   Chinese version
LICENSE           MIT
pyproject.toml    packaging metadata
```

## Status & roadmap

- [x] project definition and problem statement
- [x] metric layer: clean-correct subset filter, UPR breaker, per-side and grouped reporting
- [x] synthetic self-test
- [x] verified against real partial POPE adversarial outputs
- [ ] MVP: unified evaluation pipeline for FastV + security degradation curve
- [ ] three compressors behind one interface + attack-adaptive evaluation + minimal runnable demo
- [ ] defense: security-aware token retention guided by vulnerability localization

### Known limitations

- The bundled real-data example covers yes-side samples only; no-side
  (`no → yes`) records are not yet in the local dataset.
- Metrics are defined on binary yes/no judgments. Extension to open-ended
  benchmarks (e.g. VQA accuracy) is planned but not implemented.
- `samples/demo.jsonl` is synthetic and must not be cited as a result.

## License

MIT — see [LICENSE](LICENSE).
