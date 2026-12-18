"""CompressGuard 自检：用可解析解的合成样本验证指标口径。

三个必须成立的断言：
1. 无攻击（adv == clean）时 CAE = 0、UPR = 1、CSG = 0。
2. 全池口径下人为构造「clean 有答错、扰动后假性变对」，必须出现 UPR > 1 并被熔断；
   同一批数据走 clean 全对子集口径则 UPR <= 1。
3. 混合池会把 yes 侧强效 + no 侧完全无效平均成中间值，分侧报数必须还原真相。

运行：python -m compressguard.selftest
"""

from __future__ import annotations

import random
import sys

from .metrics import compute, report


def _make(n_yes: int, n_no: int, seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for label, n in (("yes", n_yes), ("no", n_no)):
        for _ in range(n):
            rows.append(dict(label=label, clean_nc=label, clean_c=label, adv_nc=label, adv_c=label))
    rng.shuffle(rows)
    return rows


def test_identity() -> None:
    rows = _make(150, 150, seed=1)
    a = compute(rows)
    assert a.n == 300 and a.UPR == 1.0 and a.CAE == 0.0 and a.CSG == 0.0, a
    assert not a.flags, a.flags


def test_denominator_pollution() -> None:
    """40 条 clean 全错样本在扰动后全部变对，模拟假性提升。"""
    rows = _make(200, 200, seed=2)
    for r in rows[:40]:
        other = "no" if r["label"] == "yes" else "yes"
        r["clean_nc"] = other
        r["clean_c"] = other
        r["adv_nc"] = r["label"]
        r["adv_c"] = r["label"]
    full = compute(rows, subset=False)
    assert full.UPR > 1.0, f"全池应出现 UPR>1，实际 {full.UPR}"
    assert any("分母污染" in f for f in full.flags), full.flags

    kept = compute(rows, subset=True)
    assert kept.n == 360, f"子集样本数应为 360，实际 {kept.n}"
    assert kept.UPR is not None and kept.UPR <= 1.0, kept.UPR


def test_side_hiding() -> None:
    """yes 侧压缩攻击全失效（CAE=1），no 侧完全无效（CAE=0）。"""
    rows = _make(200, 200, seed=3)
    for r in rows:
        if r["label"] == "yes":
            r["adv_c"] = "no"  # 压缩模型答错
    res = report(rows)
    assert res["by_label"]["yes"]["CAE"] == 1.0, res["by_label"]["yes"]
    assert res["by_label"]["no"]["CAE"] == 0.0, res["by_label"]["no"]
    assert res["overall"]["CAE"] == 0.5, res["overall"]


def main() -> int:
    for fn in (test_identity, test_denominator_pollution, test_side_hiding):
        fn()
        print(f"[ok] {fn.__name__}")
    print("all self-tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
