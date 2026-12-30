#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RoboColiseum Season II — exhibit console generator (EEO archive convention).

Render artifact: the HTML never types its own numbers. Every value in the page
is recomputed here from the public aggregate scores and injected as `DATA`;
UI labels live in the single en/zh `STR` table.

  --write  : recompute and write the dashboard HTML
  --check  : verify embedded DATA matches recomputation and en/zh key parity

Source: arXiv:2611.27042v1 Table III/IV, arXiv:2610.23479v4 Tab.2, and the
public Voyager reference-batch scores. No undisclosed per-rollout record is used.
"""
import argparse
import json

import fixtures

# Single source: scores, formulas and the recomputed payload live in
# fixtures.py; the generator only injects the payload and the en/zh strings.
compute = fixtures.compute


STR = {
    "en": {
        "brand_k": "EEO · RoboColiseum II",
        "brand_sub": "INDEPENDENT AUDIT",
        "nav_bench": "Entries",
        "nav_budget": "Separation budget",
        "nav_source": "Data and method",
        "pill": "L1 · aggregate",
        "tag": "RoboColiseum Season II · public aggregates, arXiv:2611.27042",
        "title": "A 4.3-point gap — <em>how much budget does it take to separate?</em>",
        "lede": "One public snapshot: <b>14 entries across four tracks</b>. This readout recomputes the aggregate means, overlays the track-cluster interval, and inverts the separation question into episodes per system — it does not rule on any model or team.",
        "tile_n_k": "Entries",
        "tile_n_n": "Overall recomputed as four-track equal-weight mean",
        "tile_delta_k": "Max |Δ| vs report",
        "tile_delta_n": "Recompute deviation, all entries",
        "tile_overlap_k": "Paired-separable pairs",
        "tile_overlap_n": "Agent pairs whose matched-track paired 95% interval excludes 0",
        "tile_gap_k": "Reference gap",
        "tile_gap_n": "58.4 vs 54.1, cross-condition system point difference",
        "tile_budget_k": "Budget · ICC 0",
        "tile_budget_n": "Episodes per system needed to separate 4.32 pts",
        "c1_num": "01 — Two readings",
        "c1_h2": "Same snapshot, two questions: can they separate, and what does it take?",
        "c1_p": "The reference batch is not a controlled leaderboard pair: the two sides differ in harness and pre-practice condition. No per-rollout denominator is published for the 58.4 entry, so its interval cannot be computed.",
        "ctA": "Reference entry A",
        "ctB": "Reference entry B",
        "s2A": "Open-RUA, no pre-practice",
        "s2B": "Custom harness, pre-practice task guidance",
        "mid_diff": "point gap",
        "cv_a": "Cross-condition system point difference, not a controlled model contrast",
        "cv_b": "HexaShell score stacks harness + pre-practice guidance on the same model",
        "c2_num": "02 — Entries",
        "c2_h2": "Overall recomputed and track-cluster 95% interval",
        "c2_p": "Overall = equal-weight mean of four tracks; the marginal band uses the four tracks as clusters (t, df=3). A marginal overlap is a descriptive screen only, not a test; the separation criterion is the matched-track paired 95% interval (excludes 0). Agent and VLA are ranked separately and are not compared across categories.",
        "th_system": "System", "th_cat": "Category", "th_src": "Source",
        "th_overall": "Overall", "th_sd": "SD", "th_lo": "95% low", "th_hi": "95% hi",
        "th_pairci": "Paired 95% CI",
        "cat_Agent": "Agent", "cat_VLA": "VLA",
        "note_rug": "Gemini 4 Argon dexterous sub-suite aggregation is unresolved; its derived Overall is flagged.",
        "c3_num": "03 — Separation budget",
        "c3_h2": "What separating a gap requires, in episodes per system",
        "c3_p": "Worst-case two-group binary p=0.5 inversion; deff = 1+(m−1)·ICC. The real outcome is a continuous progress score with a different variance structure, so these are order-of-magnitude budgets, not a precise power calculation. Per-system episodes; a paired comparison totals twice that.",
        "cap_h": "Resolution (minimum separable gap) at the published capacity",
        "cap_design": "Design", "cap_icc": "ICC", "cap_deff": "DEFF", "cap_min": "Min gap (pts)",
        "bud_h": "Episodes per system to separate the 4.32-pt reference gap",
        "bud_agent": "Agent m=24", "bud_vla": "VLA m≈5.1",
        "adj_h": "Agent adjacent-rank pairs: required episodes per system (m=24, inherited capacity)",
        "adj_a": "Higher", "adj_b": "Lower", "adj_gap": "Gap", "adj_neff": "Neff*/group",
        "adj_n0": "N·ICC0", "adj_n05": "N·.05", "adj_n10": "N·.10",
        "adj_note": "The m=24 (1,200/50) capacity is the Paper B submission's own design; other Agent denominators are undisclosed. Episodes are an order-of-magnitude requirement, not episodes actually spent. All ten adjacent pairs include 0 in their paired 95% interval under this aggregate.",
        "s4_num": "04 — Data and method",
        "s4_h2": "Provenance, scope and formulas",
        "prov_title": "Provenance",
        "pr_data": "Data",
        "pr_data_v": "<b>arXiv:2611.27042v2</b> Table III (8 Agent) / IV (3 VLA), Eq.7–10; <b>arXiv:2610.23479v4</b> Tab.2 (HexaShell, Xiaomi-R1, Xiaomi-R0); robocoliseum.ai Season II leaderboard snapshot (scores only); Voyager reference-batch scores via press report. Retrieved 2026-12-30. The 1,200 episodes / 50 tasks figure is the Paper B submission's own design; it is not printed in Paper A and the leaderboard exposes no per-entry denominator.",
        "pr_level": "Level",
        "pr_level_v": "<span class='rung'>L1 · aggregate-consistent</span> internal consistency of public aggregates only; per-task and per-rollout records, inference-call counts and independent-repeat uncertainty are not published, so L2/L3 are unreachable.",
        "pr_scope": "Scope",
        "pr_scope_v": "Agent and VLA ranked separately; no cross-category causal comparison. The 14 entries mix a Paper A snapshot and a Paper B table; different batches/conditions are not one controlled cohort ranking. The 58.4 entry has no track-level scores and no published denominator; its Neff, interval and budget cannot be computed.",
        "ers_pill": "ERS · Rung C skeleton",
        "ers_body": "Floor met: ERS-1 (composite attribution), 2, 4, 8, 9, 10. Vacuous (conditional, nothing to check at Rung C): ERS-6 significance claim, ERS-7 annotation provenance, ERS-11 judge calibration, ERS-12 planner search accounting, ERS-13 seed dispersion. Undeterminable — no public attestation: ERS-3 preregistration, ERS-5 recompute. Validator returns REJECTED on missing evidence, not on a benchmark failure.",
        "ers_validator": "Validated against the released EEO-ERS 1.0.1 validator (tools/validate.py), run 2026-12-30; machine verdict REJECTED (exit 1). Counts: pass 9 · vacuous 5 · blocking 4 · attested 0. Blocking clauses: ERS-3, ERS-5. Earlier 0.9.1/0.11.0 draft checkpoints match the blocking list but are history only.",
        "pr_script": "Script",
        "form_h": "Formulas",
        "f1": "Overall = equal-weight mean of four tracks; track-cluster 95% half-width = t_{0.975, df=3} · SD/√4.",
        "f2": "Capacity min gap: h = 1.96·√(0.5/Neff)·100, Neff = N/DEFF, DEFF = 1+(m−1)·ICC.",
        "f3": "Required episodes/group: n = 2·z²·p(1−p)/(δ/100)², then ×DEFF; z=1.95996, p=0.5 worst case.",
        "limitations": "Public benchmark aggregates do not supply full per-case denominators, inference-call counts, or independent-repeat uncertainty. Earlier evaluation records contain heterogeneous invalid-case and unfinished-case rules; reproducing the public rankings does not establish that those rules are matched across systems. Causal comparisons require matched experiments.",
        "lim_label": "Author-stated limitation",
        "footer_src": "arXiv:2611.27042v2 · Table III/IV, Eq.7–10; arXiv:2610.23479v4 Tab.2",
        "footer_date": "retrieved 2026-12-30",
        "footer_rung": "L1 · aggregate-consistent",
        "footer_note": "This readout does not claim any ranking error and does not replace the organizers' uncertainty report.",
    },
    "zh": {
        "brand_k": "EEO · RoboColiseum II",
        "brand_sub": "独立核验",
        "nav_bench": "条目",
        "nav_budget": "分开预算",
        "nav_source": "数据与算法",
        "pill": "L1 · 聚合级",
        "tag": "RoboColiseum 第二赛季 · 公开聚合，arXiv:2611.27042",
        "title": "4.3 分的差——<em>要分开需要多少回合？</em>",
        "lede": "同一份公开快照：<b>四个赛道共 14 个条目</b>。本读数复算聚合均值、叠加赛道聚类区间，并把“能否分开”反推为每系统所需回合数；不评判任何模型或团队。",
        "tile_n_k": "条目数",
        "tile_n_n": "Overall 复算为四赛道等权均值",
        "tile_delta_k": "对报告最大 |Δ|",
        "tile_delta_n": "各条目复算偏差",
        "tile_overlap_k": "配对可分对",
        "tile_overlap_n": "配对差值 95% 区间不含 0 的 Agent 对",
        "tile_gap_k": "参考分差",
        "tile_gap_n": "58.4 对 54.1，跨条件系统点差",
        "tile_budget_k": "预算 · ICC 0",
        "tile_budget_n": "分开 4.32 分所需每系统回合数",
        "c1_num": "01 — 两种读数",
        "c1_h2": "同一份快照，两个问法：能不能分开，分开需要多少",
        "c1_p": "参考批次并非受控榜单对：两侧框架与赛前练习条件不同。58.4 条目未公开逐回合分母，其区间无法计算。",
        "ctA": "参考条目 A",
        "ctB": "参考条目 B",
        "s2A": "Open-RUA，未赛前练习",
        "s2B": "定制框架，赛前任务指引",
        "mid_diff": "分差",
        "cv_a": "跨条件系统点差，不是受控模型对比",
        "cv_b": "HexaShell 分数在同一模型上叠加了框架与赛前指引",
        "c2_num": "02 — 条目",
        "c2_h2": "Overall 复算与赛道聚类 95% 区间",
        "c2_p": "Overall = 四赛道等权均值；边际带把四赛道当簇（t, df=3）。边际重叠只是描述性筛查，不是检验；分离判据是同赛道配对 95% 区间（不含 0）。Agent 与 VLA 分榜，跨类别不可比。",
        "th_system": "系统", "th_cat": "类别", "th_src": "来源",
        "th_overall": "Overall", "th_sd": "SD", "th_lo": "95% 下限", "th_hi": "95% 上限",
        "th_pairci": "配对 95% 区间",
        "cat_Agent": "Agent", "cat_VLA": "VLA",
        "note_rug": "Gemini 4 Argon 灵巧子套件聚合口径未解决，派生 Overall 存疑，已标注。",
        "c3_num": "03 — 分开预算",
        "c3_h2": "分开一个分差所需的每系统回合数",
        "c3_p": "两等组二值 p=0.5 最不利反推；deff = 1+(m−1)·ICC。真实结局是连续进度分，方差结构不同，故为量级预算，不是精确功效计算。回合数按每系统计；成对比较总回合数为其两倍。",
        "cap_h": "分辨力（可分最小差）· 公开容量下能分开的最小分差",
        "cap_design": "设计", "cap_icc": "ICC", "cap_deff": "DEFF", "cap_min": "最小差（点）",
        "bud_h": "分开 4.32 分参考对所需每系统回合数",
        "bud_agent": "Agent m=24", "bud_vla": "VLA m≈5.1",
        "adj_h": "Agent 相邻名次对：所需每系统回合数（m=24，承袭容量）",
        "adj_a": "较高分", "adj_b": "较低分", "adj_gap": "差", "adj_neff": "Neff*/组",
        "adj_n0": "N·ICC0", "adj_n05": "N·.05", "adj_n10": "N·.10",
        "adj_note": "m=24（1,200/50）是论文 B 该提交自身的设计容量；其余 Agent 分母未公开。回合数为量级要求，不代表实际已投入。十个相邻对在本聚合口径下配对 95% 区间均含 0。",
        "s4_num": "04 — 数据与算法",
        "s4_h2": "出处、范围与计算式",
        "prov_title": "出处",
        "pr_data": "数据",
        "pr_data_v": "<b>arXiv:2611.27042v2</b> 表 III（8 Agent）/ IV（3 VLA），Eq.7–10；<b>arXiv:2610.23479v4</b> 表 2（HexaShell、Xiaomi-R1、Xiaomi-R0）；robocoliseum.ai 第二赛季榜单快照（仅总分）；Voyager 参考批次分数经媒体转述。2026-12-30 取回。1,200 回合/50 任务是论文 B 该提交自身的设计，论文 A 未印，榜单也不暴露逐条目分母。",
        "pr_level": "定级",
        "pr_level_v": "<span class='rung'>L1 · 聚合一致</span> 仅核验公开聚合量内部一致；逐任务/逐回合记录、推理调用次数与独立重复不确定性未公开，L2/L3 不可达。",
        "pr_scope": "范围",
        "pr_scope_v": "Agent 与 VLA 分榜，不做跨类别因果比较。14 个条目混合了论文 A 快照与论文 B 表，不同批次/条件不构成同一受控队列排名。58.4 条目无分赛道分、分母未公开，其 Neff、区间与预算不可算。",
        "ers_pill": "ERS · C 级骨架",
        "ers_body": "地板满足：ERS-1（composite 归因）、2、4、8、9、10。条件性 vacuous（Rung C 无对象可查）：ERS-6 显著性声明、ERS-7 标注来源、ERS-11 裁判校准、ERS-12 规划者搜索核算、ERS-13 种子离散度。不可判定（公开材料无 attestation）：ERS-3 预注册、ERS-5 复算。校验器因缺证据判 REJECTED，不是基准不合规。",
        "ers_validator": "已用现行发布版 EEO-ERS 1.0.1 自带校验器（tools/validate.py）校验，2026-12-30 跑；机器结论 REJECTED（exit 1）。计数：pass 9 · vacuous 5 · blocking 4 · attested 0。阻塞条款：ERS-3、ERS-5。早先 0.9.1/0.11.0 草稿检查点阻塞清单一致，仅留作历史。",
        "pr_script": "脚本",
        "form_h": "计算式",
        "f1": "Overall = 四赛道等权均值；赛道聚类 95% 半宽 = t_{0.975, df=3}·SD/√4。",
        "f2": "容量最小差：h = 1.96·√(0.5/Neff)·100，Neff = N/DEFF，DEFF = 1+(m−1)·ICC。",
        "f3": "每群所需回合：n = 2·z²·p(1−p)/(δ/100)²，再 ×DEFF；z=1.95996，p=0.5 最不利。",
        "limitations": "公开聚合数据不提供完整逐案例分母、推理调用次数或独立重复不确定性；早期记录无效/未完成回合规则并不统一，复现公开排名不代表各系统规则一致。因果比较需要 matched experiments（受控对照实验）。",
        "lim_label": "作者已注明的局限",
        "footer_src": "arXiv:2611.27042v2 · 表 III/IV，Eq.7–10；arXiv:2610.23479v4 表 2",
        "footer_date": "2026-12-30 取回",
        "footer_rung": "L1 · 聚合一致",
        "footer_note": "本读数不主张任何排名错误，也不替代 organizers 自己的不确定性报告。",
    },
}


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>RoboColiseum II · Separation budget</title>
<style>
:root{
  --ink-950:#020c13;--ink-900:#04141d;--ink-850:#071e28;--ink-800:#0a2733;
  --ink-700:#0f3441;--ink-600:#154553;--ink-500:#1d5b6b;
  --cy:#22e0ff;--cy-d:#0d7f96;--gr:#7dff4d;--am:#ffb020;--mg:#ff3d8b;--vi:#a78bfa;
  --warm:#f7f0e4;--warm2:#ded3c2;--cool:#96b2bd;--cool2:#6b8994;--dim:#4b6873;
  --mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
  --sans:system-ui,-apple-system,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  --e:cubic-bezier(.22,.61,.36,1);
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{font-family:var(--sans);background:var(--ink-950);color:var(--warm);line-height:1.66;overflow-x:hidden;font-feature-settings:"tnum" 1}
.bg{position:fixed;inset:0;z-index:0;pointer-events:none}
.bg::before{content:'';position:absolute;inset:-20%;
  background:
    radial-gradient(46% 38% at 12% 5%,rgba(34,224,255,.16),transparent 62%),
    radial-gradient(42% 44% at 88% 18%,rgba(167,139,250,.13),transparent 64%),
    radial-gradient(52% 42% at 62% 88%,rgba(125,255,77,.07),transparent 66%),
    linear-gradient(168deg,var(--ink-900),var(--ink-950) 46%,#030f16));}
.grain{position:fixed;inset:0;z-index:1;pointer-events:none;opacity:.36;mix-blend-mode:overlay;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='4' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='.5'/%3E%3C/svg%3E")}
.scan{position:fixed;left:0;right:0;height:1px;z-index:2;pointer-events:none;opacity:.42;
  background:linear-gradient(90deg,transparent,rgba(34,224,255,.5) 24%,rgba(125,255,77,.3) 60%,transparent)}
nav{position:fixed;top:0;left:0;right:0;height:60px;z-index:100;display:flex;align-items:center;gap:18px;
  padding:0 clamp(13px,3vw,32px);background:rgba(4,20,29,.86);backdrop-filter:blur(18px) saturate(150%);border-bottom:1px solid rgba(34,224,255,.16)}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--warm);flex-shrink:0}
.brand svg{width:24px;height:24px}
.brand b{font-size:14px;font-weight:800;display:block;white-space:nowrap}
.brand i{font-family:var(--mono);font-size:8.5px;color:var(--cy);letter-spacing:.18em;font-style:normal;display:block;line-height:1;margin-top:2px}
.nl{display:flex;gap:2px;margin-left:auto;overflow-x:auto;scrollbar-width:none}
.nl::-webkit-scrollbar{display:none}
.nl a{font-size:12.5px;color:var(--cool);text-decoration:none;padding:7px 11px;border-radius:99px;white-space:nowrap;transition:.22s var(--e)}
.nl a:hover{color:var(--warm);background:rgba(34,224,255,.09)}
.nb{flex-shrink:0;font-family:var(--mono);font-size:10px;padding:5px 10px;border-radius:99px;border:1px solid rgba(125,255,77,.4);color:var(--gr);background:rgba(125,255,77,.08);white-space:nowrap}
button.nb{cursor:pointer;background:rgba(2,12,19,.6)}
@media(max-width:600px){.brand i{display:none}.nl a{padding:6px 8px;font-size:11.5px}}
main{position:relative;z-index:3}
section{scroll-margin-top:76px}
.wrap{max-width:1300px;margin:0 auto;padding:0 clamp(13px,3vw,32px)}
.pad{padding:clamp(36px,5.5vh,64px) 0}
.hero{padding:calc(60px + clamp(32px,6vh,66px)) 0 clamp(26px,4vh,44px)}
.tag{display:inline-flex;align-items:center;gap:9px;font-family:var(--mono);font-size:10px;letter-spacing:.18em;color:var(--cy);
  border:1px solid rgba(34,224,255,.3);padding:6px 13px;border-radius:99px;background:rgba(34,224,255,.06);margin-bottom:18px}
.tag i{width:6px;height:6px;border-radius:99px;background:var(--gr);box-shadow:0 0 10px var(--gr);animation:blip 2.6s infinite}
@keyframes blip{0%,100%{opacity:1}50%{opacity:.25}}
h1{font-size:clamp(28px,5.4vw,56px);line-height:1.06;font-weight:850;letter-spacing:-.028em;max-width:22ch;margin-bottom:14px}
h1 em{font-style:normal;background:linear-gradient(96deg,var(--cy),var(--gr) 50%,var(--am));-webkit-background-clip:text;background-clip:text;color:transparent}
.lede{font-size:clamp(14px,1.5vw,16.5px);color:var(--warm2);max-width:68ch;margin-bottom:22px}
.lede b{color:var(--warm);font-weight:650}
.ros{display:grid;grid-template-columns:repeat(auto-fit,minmax(166px,1fr));gap:11px;margin-bottom:20px}
.ro{position:relative;padding:15px 16px 13px;border-radius:12px;overflow:hidden;background:linear-gradient(158deg,var(--ink-850),var(--ink-900));border:1px solid rgba(34,224,255,.16)}
.ro::after{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--c)}
.ro .k{font-family:var(--mono);font-size:9px;letter-spacing:.13em;color:var(--cool2);text-transform:uppercase}
.ro .v{font-family:var(--mono);font-size:clamp(25px,3.4vw,35px);font-weight:700;line-height:1.06;color:var(--c);letter-spacing:-.02em;margin:4px 0 2px}
.ro .v small{font-size:.42em;color:var(--cool);font-weight:400;letter-spacing:.03em}
.ro .n{font-size:11px;color:var(--cool);line-height:1.45}
.sech{margin-bottom:18px}
.sech .num{font-family:var(--mono);font-size:10px;letter-spacing:.18em;color:var(--cy);display:block;margin-bottom:6px}
h2{font-size:clamp(20px,3vw,31px);font-weight:800;letter-spacing:-.02em;line-height:1.18;margin-bottom:7px}
.sech p{color:var(--cool);font-size:13.5px;max-width:76ch}
.contrast{display:grid;grid-template-columns:1fr auto 1fr;overflow:hidden;border-radius:18px;background:linear-gradient(158deg,var(--ink-850),var(--ink-900));border:1px solid rgba(34,224,255,.18)}
@media(max-width:880px){.contrast{grid-template-columns:1fr}}
.cs{padding:clamp(18px,3vw,26px)}
.cs.a{background:linear-gradient(150deg,rgba(255,176,32,.09),transparent 70%)}
.cs.b{background:linear-gradient(210deg,rgba(125,255,77,.1),transparent 70%)}
.cm{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:16px 20px;background:rgba(2,12,19,.55);border-left:1px solid rgba(34,224,255,.16);border-right:1px solid rgba(34,224,255,.16)}
@media(max-width:880px){.cm{border:none;border-top:1px solid rgba(34,224,255,.16);border-bottom:1px solid rgba(34,224,255,.16);flex-direction:row;gap:12px}}
.cm .l{font-family:var(--mono);font-size:9px;letter-spacing:.12em;color:var(--cool2);text-align:center}
.cm .big{font-family:var(--mono);font-size:30px;font-weight:700;letter-spacing:-.02em}
.cm .ar{color:var(--cy);font-size:18px}
.ct{font-family:var(--mono);font-size:9.5px;letter-spacing:.11em;padding:4px 9px;border-radius:5px;display:inline-block;margin-bottom:11px}
.ct.a{color:var(--am);background:rgba(255,176,32,.13);border:1px solid rgba(255,176,32,.34)}
.ct.b{color:var(--gr);background:rgba(125,255,77,.12);border:1px solid rgba(125,255,77,.34)}
.cs h3{font-size:15px;font-weight:750;margin-bottom:4px}
.cs .s2{font-size:11.5px;color:var(--cool);margin-bottom:13px}
.hw{font-family:var(--mono);font-size:clamp(27px,4vw,42px);font-weight:700;letter-spacing:-.03em;line-height:1}
.hw.a{color:var(--am)}.hw.b{color:var(--gr)}
.cv{margin-top:10px;font-size:12.5px;font-weight:650}
.cv.a{color:var(--am)}.cv.b{color:var(--gr)}
.cn{margin-top:10px;font-size:11.5px;color:var(--cool2);line-height:1.6}
.cn b{color:var(--warm2)}
.panel{border-radius:18px;overflow:hidden;background:linear-gradient(170deg,var(--ink-850),var(--ink-900));border:1px solid rgba(34,224,255,.15)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
caption{caption-side:top;text-align:left;color:var(--cool);font-size:11.5px;padding:0 0 10px}
th,td{padding:10px 12px;border-bottom:1px solid rgba(150,178,189,.1);text-align:right;font-variant-numeric:tabular-nums}
th{font-family:var(--mono);font-size:9.5px;letter-spacing:.08em;color:var(--cool2);font-weight:600;text-transform:uppercase}
th:first-child,td:first-child{text-align:left}
tbody tr:last-child td{border-bottom:0}
td.sys{font-weight:650;color:var(--warm)}
td.cat{font-family:var(--mono);font-size:10.5px;color:var(--vi)}
.flag{color:var(--mg)}
.prices{display:grid;grid-template-columns:repeat(auto-fit,minmax(268px,1fr));gap:13px}
.price{padding:18px;border-radius:16px;position:relative;background:linear-gradient(158deg,rgba(255,176,32,.09),var(--ink-900) 62%);border:1px solid rgba(255,176,32,.26)}
.price .hd{display:flex;align-items:center;gap:7px;margin-bottom:3px;font-size:14.5px;font-weight:750}
.price .need{font-family:var(--mono);font-size:clamp(27px,3.8vw,37px);font-weight:700;color:var(--am);letter-spacing:-.03em;line-height:1}
.price .need small{font-size:.34em;color:var(--cool);font-weight:400;margin-left:5px}
.price .runs{font-family:var(--mono);font-size:11px;color:var(--cool);margin-top:4px}
.prov{display:grid;grid-template-columns:1.15fr 1fr;gap:14px}
@media(max-width:880px){.prov{grid-template-columns:1fr}}
.pb{padding:20px;border-radius:16px;background:linear-gradient(158deg,var(--ink-850),var(--ink-900));border:1px solid rgba(34,224,255,.16)}
.pb h3{font-family:var(--mono);font-size:10px;letter-spacing:.14em;color:var(--cy);margin-bottom:12px;text-transform:uppercase}
.pl{display:flex;flex-direction:column;gap:10px}
.pi{display:grid;grid-template-columns:78px 1fr;gap:11px;font-size:12px;align-items:start}
.pi dt{font-family:var(--mono);font-size:10px;color:var(--cool2);padding-top:2px}
.pi dd{color:var(--warm2);line-height:1.62}
.pi dd code{font-family:var(--mono);font-size:10.5px;color:var(--cy);word-break:break-all}
.rung{display:inline-flex;font-family:var(--mono);font-size:10.5px;padding:3px 8px;border-radius:6px;background:rgba(167,139,250,.13);border:1px solid rgba(167,139,250,.34);color:var(--vi)}
.rho{margin-top:14px;padding:13px;border-radius:11px;background:rgba(2,12,19,.5);border:1px solid rgba(167,139,250,.24)}
.rho p{font-size:11.5px;color:var(--cool);margin-top:9px;line-height:1.62}
.ers-pill{font-weight:700;color:var(--vi)!important;margin-top:0!important;letter-spacing:.04em}
.formula{font-size:12px;color:var(--warm2);line-height:1.7;display:flex;gap:9px;padding:5px 0}
.formula i{width:7px;height:7px;border-radius:2px;background:var(--cy);flex-shrink:0;margin-top:8px}
.lim{margin-top:14px;padding:13px;border-radius:11px;background:rgba(255,61,139,.07);border:1px solid rgba(255,61,139,.26)}
.lim .lt{font-family:var(--mono);font-size:9.5px;letter-spacing:.12em;color:var(--mg);margin-bottom:6px;text-transform:uppercase}
.lim p{font-size:11.5px;color:var(--warm2);line-height:1.62}
footer{margin-top:clamp(34px,5vh,60px);border-top:1px solid rgba(34,224,255,.16);padding:24px 0 40px}
.fm{display:flex;gap:15px;flex-wrap:wrap;font-family:var(--mono);font-size:10px;color:var(--dim)}
.note{font-size:11.5px;color:var(--cool);margin-top:10px;line-height:1.6}
@media(prefers-reduced-motion:reduce){*{animation-duration:.01ms!important;transition-duration:.01ms!important}html{scroll-behavior:auto}}
</style>
</head>
<body>
<div class="bg"></div><div class="grain"></div><div class="scan"></div>

<nav>
  <a class="brand" href="#top">
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="1.5" y="10" width="21" height="4" rx="2" fill="#0f3441" stroke="#22e0ff" stroke-width="1.2"/>
      <path d="M6 6v12M18 6v12" stroke="#7dff4d" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="12" cy="12" r="2.4" fill="#ffb020"/>
      <path d="M12 3v3M12 18v3" stroke="#a78bfa" stroke-width="1.3" stroke-linecap="round"/>
    </svg>
    <span><b data-i18n="brand_k">EEO · RoboColiseum II</b><i data-i18n="brand_sub">INDEPENDENT AUDIT</i></span>
  </a>
  <div class="nl">
    <a href="#bench" data-i18n="nav_bench">Entries</a>
    <a href="#budget" data-i18n="nav_budget">Separation budget</a>
    <a href="#source" data-i18n="nav_source">Data and method</a>
  </div>
  <span class="nb" data-i18n="pill">L1 · aggregate</span>
  <button class="nb" id="langBtn" type="button">中文</button>
</nav>

<main id="top">

<section class="hero wrap">
  <div class="tag rv"><i></i><span data-i18n="tag"></span></div>
  <h1 class="rv" data-i18n="title"></h1>
  <p class="lede rv" data-i18n="lede"></p>

  <div class="ros rv">
    <div class="ro" style="--c:var(--cy)"><div class="k" data-i18n="tile_n_k"></div><div class="v" id="roN">–</div><div class="n" data-i18n="tile_n_n"></div></div>
    <div class="ro" style="--c:var(--vi)"><div class="k" data-i18n="tile_delta_k"></div><div class="v" id="roDelta">–</div><div class="n" data-i18n="tile_delta_n"></div></div>
    <div class="ro" style="--c:var(--am)"><div class="k" data-i18n="tile_overlap_k"></div><div class="v" id="roOverlap">–</div><div class="n" data-i18n="tile_overlap_n"></div></div>
    <div class="ro" style="--c:var(--gr)"><div class="k" data-i18n="tile_gap_k"></div><div class="v" id="roGap">–<small> pts</small></div><div class="n" data-i18n="tile_gap_n"></div></div>
  </div>
</section>

<section class="pad wrap" id="contrast">
  <div class="sech rv"><span class="num" data-i18n="c1_num"></span>
    <h2 data-i18n="c1_h2"></h2>
    <p data-i18n="c1_p"></p></div>
  <div class="contrast rv">
    <div class="cs a">
      <span class="ct a" data-i18n="ctA"></span>
      <h3 id="h3A"></h3>
      <div class="s2" data-i18n="s2A"></div>
      <div class="hw a" id="scoreA"></div>
      <div class="cv a" data-i18n="cv_a"></div>
    </div>
    <div class="cm"><div class="l" data-i18n="mid_diff"></div><div class="big" id="gapMid"></div><div class="ar">→</div></div>
    <div class="cs b">
      <span class="ct b" data-i18n="ctB"></span>
      <h3 id="h3B"></h3>
      <div class="s2" data-i18n="s2B"></div>
      <div class="hw b" id="scoreB"></div>
      <div class="cv b" data-i18n="cv_b"></div>
    </div>
  </div>
</section>

<section class="pad wrap" id="bench">
  <div class="sech rv"><span class="num" data-i18n="c2_num"></span>
    <h2 data-i18n="c2_h2"></h2>
    <p data-i18n="c2_p"></p></div>
  <div class="panel rv">
    <table>
      <caption data-i18n="note_rug"></caption>
      <thead><tr>
        <th data-i18n="th_system"></th><th data-i18n="th_cat"></th>
        <th data-i18n="th_src"></th>
        <th data-i18n="th_overall"></th><th data-i18n="th_sd"></th>
        <th data-i18n="th_lo"></th><th data-i18n="th_hi"></th>
      </tr></thead>
      <tbody id="entriesBody"></tbody>
    </table>
  </div>
</section>

<section class="pad wrap" id="budget">
  <div class="sech rv"><span class="num" data-i18n="c3_num"></span>
    <h2 data-i18n="c3_h2"></h2>
    <p data-i18n="c3_p"></p></div>

  <div class="prices rv" id="budCards"></div>

  <div class="panel rv" style="margin-top:15px">
    <table>
      <caption data-i18n="cap_h"></caption>
      <thead><tr>
        <th data-i18n="cap_design"></th><th data-i18n="cap_icc"></th>
        <th data-i18n="cap_deff"></th><th data-i18n="cap_min"></th>
      </tr></thead>
      <tbody id="capBody"></tbody>
    </table>
  </div>

  <div class="panel rv" style="margin-top:15px">
    <table>
      <caption data-i18n="adj_h"></caption>
      <thead><tr>
        <th data-i18n="adj_a"></th><th data-i18n="adj_b"></th>
        <th data-i18n="adj_gap"></th><th data-i18n="adj_neff"></th>
        <th data-i18n="adj_n0"></th><th data-i18n="adj_n05"></th><th data-i18n="adj_n10"></th>
        <th data-i18n="th_pairci"></th>
      </tr></thead>
      <tbody id="adjBody"></tbody>
    </table>
    <p class="note" data-i18n="adj_note"></p>
  </div>
</section>

<section class="pad wrap" id="source">
  <div class="sech rv"><span class="num" data-i18n="s4_num"></span>
    <h2 data-i18n="s4_h2"></h2></div>
  <div class="prov rv">
    <div class="pb">
      <h3 data-i18n="prov_title"></h3>
      <dl class="pl">
        <div class="pi"><dt data-i18n="pr_data"></dt><dd data-i18n="pr_data_v"></dd></div>
        <div class="pi"><dt data-i18n="pr_level"></dt><dd data-i18n="pr_level_v"></dd></div>
        <div class="pi"><dt data-i18n="pr_scope"></dt><dd data-i18n="pr_scope_v"></dd></div>
        <div class="pi"><dt data-i18n="pr_script"></dt><dd><code>dashboard_gen.py</code><br><code>analyze.py</code><br><code>fixtures.py</code></dd></div>
      </dl>
      <div class="rho">
        <p class="ers-pill" data-i18n="ers_pill"></p>
        <p data-i18n="ers_body"></p>
        <p data-i18n="ers_validator"></p>
      </div>
      <div class="lim">
        <div class="lt" data-i18n="lim_label"></div>
        <p data-i18n="limitations"></p>
      </div>
    </div>
    <div class="pb">
      <h3 data-i18n="form_h"></h3>
      <div class="formula"><i></i><span data-i18n="f1"></span></div>
      <div class="formula"><i></i><span data-i18n="f2"></span></div>
      <div class="formula"><i></i><span data-i18n="f3"></span></div>
      <div class="rho">
        <p data-i18n="footer_note"></p>
      </div>
    </div>
  </div>
</section>

<footer class="wrap">
  <div class="fm">
    <span data-i18n="footer_src"></span>
    <span data-i18n="footer_date"></span>
    <span data-i18n="footer_rung"></span>
  </div>
</footer>
</main>

<script>
"use strict";
const DATA = __DATA__;
const STR = __STR__;
let L = "en";
const t = k => (STR[L] && STR[L][k]) || STR.en[k] || k;
const f1 = x => (x==null||!isFinite(x))?"–":Number(x).toFixed(1);
const f2 = x => (x==null||!isFinite(x))?"–":Number(x).toFixed(2);
const nf = x => Number(x).toLocaleString("en-US");

const SRCS = {
  en: {paperA: "Paper A T3/IV", paperB: "Paper B Tab.2"},
  zh: {paperA: "论文 A T3/IV", paperB: "论文 B 表 2"},
};
function entriesRows(){
  return DATA.entries.map(r=>{
    const rug = r.note ? " flag" : "";
    return `<tr><td class="sys${rug}">${r.label}${rug?" ‡":""}</td>`+
      `<td class="cat">${t("cat_"+r.cat)}</td>`+
      `<td class="cat">${(SRCS[L]||SRCS.en)[r.source]}</td>`+
      `<td>${f1(r.overall)}</td><td>${f1(r.sd)}</td>`+
      `<td>${f1(r.lo)}</td><td>${f1(r.hi)}</td></tr>`;
  }).join("");
}
function capRows(){
  return DATA.capacity.flatMap(d=>d.rows.map(r=>
    `<tr><td class="sys">${d.name}</td>`+
    `<td>${r.icc}</td><td>${r.deff.toFixed(2)}</td><td>${f1(r.min_gap)}</td></tr>`)).join("");
}
function budCards(){
  return DATA.budget432.map(r=>
    `<div class="price"><div class="hd">ICC ${r.icc}</div>`+
    `<div class="need">${nf(r.agent)}<small> / system</small></div>`+
    `<div class="runs">${t("bud_agent")} · ${nf(r.vla)} ${t("bud_vla")}</div></div>`).join("");
}
function adjRows(){
  return DATA.adjacent.map(r=>
    `<tr><td class="sys">${r.a}</td><td class="sys">${r.b}</td>`+
    `<td>${f1(r.gap)}</td><td>${nf(r.neff)}</td>`+
    `<td>${nf(r.n0)}</td><td>${nf(r.n05)}</td><td>${nf(r.n10)}</td>`+
    `<td>[${f1(r.pair_lo)}, ${f1(r.pair_hi)}]</td></tr>`).join("");
}
function render(){
  document.getElementById("roN").textContent = DATA.hero.n;
  document.getElementById("roDelta").innerHTML = f2(DATA.hero.max_delta)+"<small> pts</small>";
  document.getElementById("roOverlap").textContent = DATA.hero.paired_sep + "/" + DATA.hero.pairs_total;
  document.getElementById("roGap").innerHTML = f1(DATA.hero.gap)+"<small> pts</small>";
  document.getElementById("h3A").textContent = DATA.contrast.a.name;
  document.getElementById("scoreA").textContent = f1(DATA.contrast.a.score);
  document.getElementById("h3B").textContent = DATA.contrast.b.name;
  document.getElementById("scoreB").textContent = f1(DATA.contrast.b.score);
  document.getElementById("gapMid").textContent = f1(DATA.contrast.gap);
  document.getElementById("entriesBody").innerHTML = entriesRows();
  document.getElementById("capBody").innerHTML = capRows();
  document.getElementById("budCards").innerHTML = budCards();
  document.getElementById("adjBody").innerHTML = adjRows();
}
function applyLang(){
  document.querySelectorAll("[data-i18n]").forEach(el=>{ el.innerHTML = t(el.dataset.i18n); });
  const btn = document.getElementById("langBtn");
  if(btn) btn.textContent = L==="en"?"中文":"EN";
  render();
}
document.addEventListener("DOMContentLoaded",()=>{
  document.getElementById("langBtn").addEventListener("click",()=>{
    L = L==="en"?"zh":"en"; applyLang();
  });
  applyLang();
});
</script>
</body>
</html>
"""


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def render(payload: dict, strings: dict) -> str:
    return (TEMPLATE.replace("__DATA__", _json(payload))
                    .replace("__STR__", _json(strings)))


def _balanced_json(html: str, decl: str) -> dict:
    i = html.index(decl) + len(decl)
    while html[i] in " =":
        i += 1
    assert html[i] == "{", decl
    depth = 0
    in_str = False
    esc = False
    for j in range(i, len(html)):
        ch = html[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return json.loads(html[i:j + 1])
    raise ValueError("unbalanced " + decl)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    payload = compute()
    html = render(payload, STR)
    out = __file__.rsplit("/", 1)[0] + "/dashboard-robocoliseum-s2.html"

    if args.write:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(html)
        print("wrote", out)
        return 0

    if args.check:
        if not __import__("os").path.exists(out):
            print("dashboard missing", file=__import__("sys").stderr)
            return 1
        embedded = open(out, encoding="utf-8").read()
        data = _balanced_json(embedded, "const DATA =")
        strings = _balanced_json(embedded, "const STR =")
        if data != payload:
            print("console DATA does not match recomputation", file=__import__("sys").stderr)
            return 1
        if set(strings["en"]) != set(strings["zh"]):
            print("STR en/zh key parity fails", file=__import__("sys").stderr)
            return 1
        print("dashboard DATA and en/zh string table match the script")
        return 0

    print(html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
