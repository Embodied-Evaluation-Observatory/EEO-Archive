#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RoboColiseum Season II — public aggregate audit readout (aggregate-level).

Numbers are recomputed by `fixtures.py` (the single source). This script only
prints the audit tables; edit scores or formulas there, not here.

Output:
  1) Overall recompute: four-track equal-weight mean vs reported Overall;
  2) track-cluster uncertainty: four tracks as clusters, sample SD / SE /
     t(df=3) 95% interval;
  3) pairwise interval overlap among official Agent entries;
  4) illustrative ICC design-effect / Neff sensitivity and the separation
     budget inversion (assumption-driven; binary p=0.5 worst case, see the
     basis note in fixtures).
"""
import fixtures
from fixtures import adjacent_rows, budget432, capacity_rows


def main():
    rows = fixtures.entries()
    print("== 1. Overall 复算（四赛道等权均值） ==")
    print(f"{'System':28} {'cat':6} {'macro':>7} {'report':>7} {'Δ':>6} {'SD':>6} {'SE':>6} {'95% low':>8} {'95% hi':>8}")
    for r in rows:
        se = r["sd"] / 2
        print(f"{r['label']:28} {r['cat']:6} {r['overall']:7.2f} {r['rep']:7.2f} "
              f"{r['delta']:6.2f} {r['sd']:6.2f} {se:6.2f} {r['lo']:8.2f} {r['hi']:8.2f}")

    ov = fixtures.overlap(rows)
    comp = fixtures.compute()
    print(f"\n== 2a. 边际区间重叠（描述性筛查，不是检验） ==")
    agents = [r for r in rows if r["cat"] == "Agent"]
    for i, a in enumerate(agents):
        for b in agents[i + 1:]:
            flag = "OVERLAP" if a["lo"] <= b["hi"] and b["lo"] <= a["hi"] else "separate"
            print(f"{a['label']:28} vs {b['label']:28} {flag}")
    print(f"\nAgent 边际重叠对：{ov['overlap']}/{ov['pairs']}；边际不重叠 {comp['hero']['marginal_non_overlap']}")
    print(f"\n== 2b. 配对差值 t(df=3) 95% 区间（分离判据） ==")
    for p in comp["pairs"]:
        if p["pair_sep"]:
            print(f"{p['a']:28} vs {p['b']:28} CI[{p['pair_lo']:6.2f},{p['pair_hi']:6.2f}]")
    print(f"\n配对可分对：{comp['hero']['paired_sep']}/{comp['hero']['pairs_total']}")

    print("\n== 3. 公开容量能分开的最小分差（每系统公开回合数） ==")
    for blk in capacity_rows():
        print(f"\n{blk['name']}")
        print(f"{'ICC':>5} {'DEFF':>6} {'可分最小差 (pts)':>16}")
        for r in blk["rows"]:
            print(f"{r['icc']:>5} {r['deff']:6.2f} {r['min_gap']:16.2f}")

    print("\n== 4. 参考对 4.32 分（58.4 vs 54.1，均为 Agent）所需每系统回合数 ==")
    for r in budget432():
        print(f"  ICC={r['icc']}  Agent m=24: {r['agent']:6d}")

    print("\n== 5. 队列内相邻名次对：分开所需每系统回合数 ==")
    print(f"{'较高分':26} {'较低分':26} {'类别':6} {'差':>6} {'Neff*/组':>9} {'N@ICC0':>8} {'N@.05':>8} {'N@.10':>8}")
    for r in adjacent_rows():
        if not r["has_budget"]:
            print(f"{r['a']:26} {r['b']:26} {r['category']:6} [VLA on cohort B; denominator undisclosed, no budget] "
                  f"CI[{r['pair_lo']:.2f},{r['pair_hi']:.2f}]")
        elif r["resolution_limited"]:
            bl = r["budget_low"]
            print(f"{r['a']:26} {r['b']:26} {r['category']:6} {'—':>6} {'—':>9} "
                  f"≥{bl['n0']:7d} ≥{bl['n05']:7d} ≥{bl['n10']:7d}  [resolution-limited]")
        else:
            print(f"{r['a']:26} {r['b']:26} {r['category']:6} {r['gap']:6.2f} {r['neff']:9.1f} "
                  f"{r['n0']:8d} {r['n05']:8d} {r['n10']:8d}")

    print("\n说明：")
    print("- 赛道聚类区间把 4 个赛道当独立簇；回合级方差在公开聚合数据上不可估。")
    print("- " + fixtures.BASIS_NOTE)
    print("- 每系统回合数指一组被评系统所需；两系统成对比较的总回合数为其两倍。")
    print("- GPT-Ada 参考批次的逐回合分母未公开，其容量与预算无法从公开数据计算。")


if __name__ == "__main__":
    main()
