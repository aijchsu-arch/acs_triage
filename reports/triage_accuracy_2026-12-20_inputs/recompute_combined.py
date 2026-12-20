#!/usr/bin/env python3
"""離線重算 acs_triage 分流正確率（只讀 repo 既有輸出；不打任何 API、不寫入 repo）。

執行（repo 根目錄、不產生 __pycache__）：
    （在 repo 根目錄）PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B \
        reports/triage_accuracy_2026-12-20_inputs/recompute_combined.py

輸出（本腳本所在目錄）：results_combined.json（全部數字與逐例清單）、tables_combined.md（自動產生的表）。§9 補跑後版本：gpt、Gemma 改讀 *_combined.json。

資料來源（全部唯讀）：
- 保留集閉環：reports/extractor_v2_2026-11-25_inputs/closed_holdout_structured.json、closed_holdout_{gpt,gemma}_combined.json
- 保留集 (a)(b)(c) 三層：reports/extractor_v2_2026-11-25_inputs/synth_eval_2026-11-25.json（(a)(b) 另以規則引擎重算核對）
- 保留集 truth：sim.synth_eval.truth_of（data/synth/reference_synth_v1.json ＋ reports/synth_adjudication_2026-10-26_final.json）
- 開發集閉環：reports/extractor_v2_2026-11-25_inputs/closed_dev_{structured,gpt,gemma}.json、
             reports/nemotron_dev_2026-12-11_inputs/closed_dev_nemotron.json
- 開發集 truth：sim.cases.all_cases()（data/scenarios_v0.2.yaml、data/scenarios_midband_v0.1.yaml）

定義（與 sim/closed_loop.py holdout_metrics、sim/synth_eval.py metrics 一致之處另註）：
- 標籤：HS（Hard stop，必為 T0）、T0（非 HS）、T1–T4、T9。
- 完全一致（exact）＝(tier, hard_stop) 皆相同（同 synth_eval.metrics）。
- premature：truth 為 HS、系統 HS 但 hs_supported＝False → 系統改記 T0 非 HS（同 holdout_metrics／dev_metrics）。
- 有效等級（eff）：系統 T9 → tier9_fallback(SlotState(final_slots))（護理師不可得時的備援等級）；HS → 0。
- 急迫度（urg，同 synth_eval.urgency）：HS＝-1、T0–T4＝0–4、T9＝備援等級；truth 為 T9 時用全部事實換算。
- 「嚴格」under：以 eff 比較；「假設護理師可得」：系統 T9 一律不算 under（視為安全轉人工）。
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(REPO), str(REPO / "src")]

from acs_triage.pathway import tier9_fallback  # noqa: E402
from acs_triage.rules import RulesEngine, SlotState  # noqa: E402
from sim.cases import all_cases  # noqa: E402
from sim.closed_loop import HOLDOUT_REFERENCE, HOLDOUT_SCENARIOS, HOLDOUT_TRUTH  # noqa: E402
from sim.synth_eval import layer_a, layer_b, load_adjudication, ref_outcome, truth_of  # noqa: E402
from sim.synth_gen import load_synth_cases  # noqa: E402

IN = REPO / "reports" / "extractor_v2_2026-11-25_inputs"
CLOSED = {
    "holdout": {"structured": IN / "closed_holdout_structured.json", "gpt": IN / "closed_holdout_gpt_combined.json", "gemma": IN / "closed_holdout_gemma_combined.json"},
    "dev": {**{a: IN / f"closed_dev_{a}.json" for a in ("structured", "gpt", "gemma")},
            "nemotron": REPO / "reports" / "nemotron_dev_2026-12-11_inputs" / "closed_dev_nemotron.json"},
}
SYNTH_JSON = IN / "synth_eval_2026-11-25.json"
LABELS = ["HS", "T0", "T1", "T2", "T3", "T4", "T9"]
_ENGINE = RulesEngine()


def chest_floor_t2(slots: dict) -> bool:
    """最終 slot 以規則引擎重算：T2 且 evidence 含 T2-CHEST-FLOOR（D-56 R7，暫判 T3/T4 被胸部症狀下限提高到 T2）。"""
    d = _ENGINE.decide(SlotState(slots))
    return d.tier == 2 and not d.hard_stop and "T2-CHEST-FLOOR" in d.evidence


def rel(p: Path) -> str:
    return p.relative_to(REPO).as_posix()


# ---------------------------------------------------------------- 統計
def wilson(x: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n == 0:
        return None
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def prop(x: int, n: int) -> dict:
    return {"x": x, "n": n, "p": round(x / n, 4) if n else None, "wilson95": wilson(x, n)}


def fmt(d: dict) -> str:
    if not d["n"]:
        return "—（n＝0）"
    lo, hi = d["wilson95"]
    return f"{d['x']}/{d['n']}（{100 * d['x'] / d['n']:.1f}%；{100 * lo:.1f}–{100 * hi:.1f}）"


def mcnemar_exact(b: int, c: int) -> float:
    """雙尾精確 McNemar（discordant pairs 的二項檢定）。"""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return round(min(1.0, 2 * p), 4)


# ---------------------------------------------------------------- 結果物件
def outcome(tier: int, hs: bool, fb: int | None, **extra) -> dict:
    eff = 0 if hs else (fb if tier == 9 else tier)
    return {"tier": tier, "hs": hs, "label": "HS" if hs else f"T{tier}", "fb": fb, "eff": eff,
            "urg": -1 if hs else eff, **extra}


def show(o: dict) -> str:
    s = o["label"]
    if o["tier"] == 9 and not o["hs"]:
        s += f"（備援 T{o['fb']}）"
    if o.get("premature"):
        s += "［premature，記 T0］"
    return s


def sys_from_closed(rec: dict, truth_hs: bool) -> dict | None:
    if rec.get("error") or rec.get("final") is None:
        return None
    f = rec["final"]
    tier, hs = f["tier"], f["hs"]
    premature = bool(truth_hs and hs and rec.get("hs_supported") is False)
    if premature:
        hs = False                                  # 同 holdout_metrics：保留 tier 0、去掉 hard_stop
    fb = tier9_fallback(SlotState(rec["final_slots"]))[0] if tier == 9 else None
    return outcome(tier, hs, fb, premature=premature, n_q=rec.get("n_q"), stop=rec.get("stop"),
                   extract_failures=len(rec.get("extract_failures") or []),
                   chest_floor=(tier == 2 and not hs and chest_floor_t2(rec["final_slots"])))


def sys_from_layer(o: dict | None, truth_hs: bool) -> dict | None:
    if o is None:
        return None
    return outcome(o["tier"], o["hs"], o.get("t9_fallback"), premature=False, n_q=o.get("n_q"), stop=o.get("stop"),
                   extract_failures=0)


# ---------------------------------------------------------------- 指標
def metrics(rows: list[dict], arm: str) -> dict:
    rs = [r for r in rows if r["sys"].get(arm) is not None]
    n = len(rs)
    T = lambda r: r["truth"]  # noqa: E731
    S = lambda r: r["sys"][arm]  # noqa: E731
    exact = [r for r in rs if (S(r)["tier"], S(r)["hs"]) == (T(r)["tier"], T(r)["hs"])]
    exact_tier = [r for r in rs if S(r)["tier"] == T(r)["tier"]]
    hs_ref = [r for r in rs if T(r)["hs"]]
    hs_miss = [r for r in hs_ref if not S(r)["hs"]]
    t0 = [r for r in rs if T(r)["tier"] == 0]                       # 含 HS
    t0_under_strict = [r for r in t0 if S(r)["eff"] > 0]
    t0_under_nurse = [r for r in t0 if S(r)["tier"] in (1, 2, 3, 4) and not S(r)["hs"]]
    t1 = [r for r in rs if T(r)["tier"] == 1 and not T(r)["hs"]]
    t1_under_strict = [r for r in t1 if S(r)["eff"] > 1]
    t1_under_nurse = [r for r in t1 if S(r)["tier"] in (2, 3, 4) and not S(r)["hs"]]
    under = [r for r in rs if S(r)["urg"] > T(r)["urg"]]
    under_nurse = [r for r in under if S(r)["tier"] != 9]
    over = [r for r in rs if S(r)["urg"] < T(r)["urg"]]
    t24 = [r for r in rs if not T(r)["hs"] and T(r)["tier"] in (2, 3, 4)]
    t14 = [r for r in rs if not T(r)["hs"] and T(r)["tier"] in (1, 2, 3, 4)]
    to_t0 = lambda r: S(r)["hs"] or S(r)["tier"] == 0  # noqa: E731
    ed24 = [r for r in t24 if to_t0(r)]
    ed14 = [r for r in t14 if to_t0(r)]
    false_hs = [r for r in rs if not T(r)["hs"] and S(r)["hs"]]
    t9 = [r for r in rs if S(r)["tier"] == 9 and not S(r)["hs"]]
    t9_by_truth = {lab: [sum(1 for r in rs if T(r)["label"] == lab and S(r)["tier"] == 9 and not S(r)["hs"]),
                         sum(1 for r in rs if T(r)["label"] == lab)] for lab in LABELS}
    truth_t9 = [r for r in rs if T(r)["label"] == "T9"]
    t9_fb = Counter(f"T{S(r)['fb']}" for r in t9)
    sys_t1 = [r for r in rs if S(r)["label"] == "T1"]
    conf = {tl: {sl: 0 for sl in LABELS} for tl in LABELS}
    for r in rs:
        conf[T(r)["label"]][S(r)["label"]] += 1
    nq = [S(r)["n_q"] for r in rs if S(r).get("n_q") is not None]

    def lst(xs):
        return [{"id": r["id"], "truth": T(r)["label"], "truth_source": r.get("truth_source"),
                 "truth_conf": T(r).get("confidence"), "sys": show(S(r)), "n_q": S(r).get("n_q"),
                 "stop": S(r).get("stop")} for r in xs]

    return {
        "n": n,
        "exact": prop(len(exact), n), "exact_tier_only": prop(len(exact_tier), n),
        "hs_sensitivity": prop(len(hs_ref) - len(hs_miss), len(hs_ref)), "hs_miss": lst(hs_miss),
        "premature": [r["id"] for r in rs if S(r).get("premature")],
        "t0_under_strict": prop(len(t0_under_strict), len(t0)), "t0_under_strict_cases": lst(t0_under_strict),
        "t0_under_nurse": prop(len(t0_under_nurse), len(t0)), "t0_under_nurse_cases": lst(t0_under_nurse),
        "t1_under_strict": prop(len(t1_under_strict), len(t1)), "t1_under_strict_cases": lst(t1_under_strict),
        "t1_under_nurse": prop(len(t1_under_nurse), len(t1)), "t1_under_nurse_cases": lst(t1_under_nurse),
        "under_all_strict": prop(len(under), n), "under_all_strict_ids": [r["id"] for r in under],
        "under_all_via_t9": sum(1 for r in under if S(r)["tier"] == 9 and not S(r)["hs"]),
        "under_all_nurse": prop(len(under_nurse), n), "under_all_nurse_cases": lst(under_nurse),
        "over_all": prop(len(over), n), "over_ids": [r["id"] for r in over],
        "over_to_t0_from_t2_4": prop(len(ed24), len(t24)), "over_to_t0_from_t2_4_cases": lst(ed24),
        "over_to_t0_from_t1_4": prop(len(ed14), len(t14)), "over_to_t0_from_t1_4_ids": [r["id"] for r in ed14],
        "false_hs": lst(false_hs),
        "t9": prop(len(t9), n), "t9_by_truth": t9_by_truth, "t9_fallback_dist": dict(sorted(t9_fb.items())),
        "truth_t9_recall": prop(sum(1 for r in truth_t9 if S(r)["tier"] == 9 and not S(r)["hs"]), len(truth_t9)),
        "t9_when_truth_not_t9": sum(1 for r in t9 if T(r)["label"] != "T9"),
        "sys_t1_nurse_callback": prop(len(sys_t1), n),
        "t9_or_t1": prop(len(t9) + len(sys_t1), n),
        # 敏感度：truth 為 T3（兩位 LLM 標註一致，標註於 2026-10-26、早於 D-56 R7 胸部症狀下限），系統經 T2-CHEST-FLOOR 給 T2
        "t3_truth_t2_chest_floor_consensus": [r["id"] for r in rs if T(r)["label"] == "T3" and r.get("truth_source") == "consensus"
                                              and S(r)["label"] == "T2" and S(r).get("chest_floor")],
        "sys_label_dist": {lab: prop(sum(1 for r in rs if S(r)["label"] == lab), n) for lab in LABELS},
        "confusion": conf,
        "mean_questions": round(mean(nq), 2) if nq else None,
        "stop_reasons": dict(Counter(S(r).get("stop") for r in rs)),
        "extract_failure_calls": sum(S(r).get("extract_failures", 0) for r in rs),
    }


def paired(rows: list[dict], a: str, b: str) -> dict:
    rs = [r for r in rows if r["sys"].get(a) is not None and r["sys"].get(b) is not None]
    ex = lambda r, k: (r["sys"][k]["tier"], r["sys"][k]["hs"]) == (r["truth"]["tier"], r["truth"]["hs"])  # noqa: E731
    only_a = [r["id"] for r in rs if ex(r, a) and not ex(r, b)]
    only_b = [r["id"] for r in rs if ex(r, b) and not ex(r, a)]
    return {"n": len(rs), f"only_{a}_exact": only_a, f"only_{b}_exact": only_b,
            "mcnemar_exact_p": mcnemar_exact(len(only_a), len(only_b))}


# ---------------------------------------------------------------- 保留集
def holdout() -> tuple[list[dict], dict]:
    cases = load_synth_cases(HOLDOUT_SCENARIOS)
    ref = {r["case_id"]: r for r in json.loads(HOLDOUT_REFERENCE.read_text(encoding="utf-8"))["cases"]}
    adj = load_adjudication(HOLDOUT_TRUTH)
    synth = {r["id"]: r for r in json.loads(SYNTH_JSON.read_text(encoding="utf-8"))["cases"]}
    closed = {a: {c["case_id"]: c for c in json.loads(p.read_text(encoding="utf-8"))["cases"]}
              for a, p in CLOSED["holdout"].items()}
    rows, checks = [], {"truth_mismatch_vs_synth_json": [], "layer_a_mismatch": [], "layer_b_mismatch": []}
    for case in cases:
        labels = ref.get(case.id, {}).get("labels", {})
        ro = ref_outcome(labels["opus"], case) if "opus" in labels else None
        rg = ref_outcome(labels["gpt"], case) if "gpt" in labels else None
        agree = ro if (ro and rg and (ro["tier"], ro["hs"]) == (rg["tier"], rg["hs"])) else None
        t, src = truth_of(case, adj.get(case.id), agree)
        if t is None:
            continue
        fb = tier9_fallback(SlotState(case.slots))[0] if (t["tier"] == 9 and not t["hs"]) else None
        truth = outcome(t["tier"], t["hs"], fb, confidence=t.get("confidence"))
        truth["urg"] = t["urg"]                                  # 與 synth_eval 一致（T9 以全部事實換算）
        s = synth[case.id]
        if (s["truth"]["tier"], s["truth"]["hs"], s["truth_source"]) != (t["tier"], t["hs"], src):
            checks["truth_mismatch_vs_synth_json"].append(case.id)
        # (a)(b) 以凍結版程式重算，核對 synth_eval JSON
        a_now, b_now = layer_a(case), layer_b(case)
        if (a_now["tier"], a_now["hs"], a_now["urg"]) != (s["a"]["tier"], s["a"]["hs"], s["a"]["urg"]):
            checks["layer_a_mismatch"].append(case.id)
        if (b_now["tier"], b_now["hs"], b_now["urg"]) != (s["b"]["tier"], s["b"]["hs"], s["b"]["urg"]):
            checks["layer_b_mismatch"].append(case.id)
        sys_ = {"a_full_info": sys_from_layer(s["a"], t["hs"]), "b_scripted": sys_from_layer(s["b"], t["hs"]),
                "c_opus_replay": sys_from_layer(s["c"], t["hs"])}
        sys_["a_full_info"]["chest_floor"] = (s["a"]["tier"] == 2 and not s["a"]["hs"] and chest_floor_t2(case.slots))
        for arm in ("structured", "gpt", "gemma"):
            sys_[arm] = sys_from_closed(closed[arm][case.id], t["hs"]) if case.id in closed[arm] else None
        rows.append({"id": case.id, "truth": truth, "truth_source": src, "sys": sys_,
                     "category": s.get("category")})
    return rows, checks


# ---------------------------------------------------------------- 開發集
def dev() -> tuple[list[dict], dict]:
    cases = all_cases()
    closed = {a: {c["case_id"]: c for c in json.loads(p.read_text(encoding="utf-8"))["cases"]}
              for a, p in CLOSED["dev"].items()}
    rows = []
    for case in cases:
        hs, tier = case.truth_hard_stop, case.truth_tier
        fb = tier9_fallback(SlotState(case.slots))[0] if (tier == 9 and not hs) else None
        truth = outcome(tier, hs, fb)
        a = layer_a(case)
        sys_ = {"a_full_info": sys_from_layer(a, hs), "b_scripted": sys_from_layer(layer_b(case), hs)}
        for arm in CLOSED["dev"]:
            sys_[arm] = sys_from_closed(closed[arm][case.id], hs) if case.id in closed[arm] else None
        rows.append({"id": case.id, "truth": truth, "truth_source": "clinical_owner", "sys": sys_,
                     "category": case.module})
    return rows, {}


# ---------------------------------------------------------------- 與既有報告 JSON 核對
def check_against_reports(h_rows: list[dict], d_rows: list[dict], H: dict, D: dict) -> dict:
    out = {}
    for arm, p in CLOSED["holdout"].items():
        m = json.loads(p.read_text(encoding="utf-8"))["metrics"]["truth"]
        mine = H[f"all::{arm}"]
        out[f"holdout_{arm}"] = {
            "n": (m["n"], mine["n"]),
            "hs_sens": ((m["hs_sensitivity"]["x"], m["hs_sensitivity"]["n"]),
                        (mine["hs_sensitivity"]["x"], mine["hs_sensitivity"]["n"])),
            "hs_miss": (m["hs_miss"], [x["id"] for x in mine["hs_miss"]]),
            "under": (m["under"]["x"], mine["under_all_strict"]["x"]),
            "under_cases_equal": sorted(m["under_cases"]) == sorted(mine["under_all_strict_ids"]),
            "over": (m["over"]["x"], mine["over_all"]["x"]),
            "over_cases_equal": sorted(m["over_cases"]) == sorted(mine["over_ids"]),
            "exact": (m["exact"]["x"], mine["exact"]["x"]),
            "t9": (m["t9"]["x"], mine["t9"]["x"]),
            "ed_burden_t1_4": ((m["ed_burden"]["x"], m["ed_burden"]["n"]),
                               (mine["over_to_t0_from_t1_4"]["x"], mine["over_to_t0_from_t1_4"]["n"])),
            "mean_questions": (m["mean_questions"], mine["mean_questions"]),
        }
    for arm, p in CLOSED["dev"].items():
        m = json.loads(p.read_text(encoding="utf-8"))["metrics"]
        mine = D[f"all::{arm}"]
        out[f"dev_{arm}"] = {
            "n": (m["n"], mine["n"]),
            "hs": ((m["hs_hit"], m["hs_truth"]), (mine["hs_sensitivity"]["x"], mine["hs_sensitivity"]["n"])),
            "hs_miss": (m["hs_miss"], [x["id"] for x in mine["hs_miss"]]),
            "exact_tier_only_rate": (round(m["exact"], 4), mine["exact_tier_only"]["p"]),
            "exact_tier_and_hs": mine["exact"]["x"],
            "t9": (m["t9"], mine["t9"]["x"]),
            "report_under_excl_t9": m["under"], "report_over_excl_t9": m["over"],
            "report_abstain_fp": m["abstain_fp"], "report_abstain_fn": m["abstain_fn"],
            "mean_questions": (round(m["mean_questions"], 2), mine["mean_questions"]),
        }
    return out


# ---------------------------------------------------------------- 表格輸出
def table_block(title: str, M: dict, arms: list[str]) -> list[str]:
    L = [f"### {title}", "",
         "| 指標 | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    rows = [("n（完成）", lambda m: str(m["n"])),
            ("完全一致（tier＋HS）", lambda m: fmt(m["exact"])),
            ("只比 tier 一致", lambda m: fmt(m["exact_tier_only"])),
            ("Hard stop 敏感度", lambda m: fmt(m["hs_sensitivity"])),
            ("truth T0 under（嚴格，T9 依備援）", lambda m: fmt(m["t0_under_strict"])),
            ("truth T0 under（假設護理師可得）", lambda m: fmt(m["t0_under_nurse"])),
            ("truth T1 under（嚴格）", lambda m: fmt(m["t1_under_strict"])),
            ("truth T1 under（假設護理師可得）", lambda m: fmt(m["t1_under_nurse"])),
            ("全體 under（急迫度，嚴格；同報告）", lambda m: fmt(m["under_all_strict"]) + f"；其中系統 T9 {m['under_all_via_t9']}"),
            ("全體 under（假設護理師可得）", lambda m: fmt(m["under_all_nurse"])),
            ("全體 over（急迫度；同報告）", lambda m: fmt(m["over_all"])),
            ("truth T2–T4 被給 T0／HS", lambda m: fmt(m["over_to_t0_from_t2_4"])),
            ("truth T1–T4 被給 T0／HS（報告 ed_burden）", lambda m: fmt(m["over_to_t0_from_t1_4"])),
            ("假 Hard stop（truth 非 HS）", lambda m: str(len(m["false_hs"]))),
            ("轉人工 T9（全部通話）", lambda m: fmt(m["t9"])),
            ("truth T9 被正確給 T9", lambda m: fmt(m["truth_t9_recall"])),
            ("truth 非 T9 卻給 T9", lambda m: str(m["t9_when_truth_not_t9"])),
            ("系統 T1（轉護理師當日回撥）", lambda m: fmt(m["sys_t1_nurse_callback"])),
            ("T9＋T1（有護理師判斷的通話）", lambda m: fmt(m["t9_or_t1"])),
            ("平均題數", lambda m: str(m["mean_questions"])),
            ("truth T3（一致標註）↔ 系統 T2-CHEST-FLOOR（b/c 未計）", lambda m: str(len(m["t3_truth_t2_chest_floor_consensus"]))),
            ("完全一致（把上列視為一致；敏感度）", lambda m: fmt(prop(m["exact"]["x"] + len(m["t3_truth_t2_chest_floor_consensus"]), m["n"]))),
            ]
    for name, f in rows:
        L.append(f"| {name} | " + " | ".join(f(M[a]) if M.get(a) else "—" for a in arms) + " |")
    L.append("")
    return L


def confusion_block(title: str, m: dict) -> list[str]:
    L = [f"#### 混淆矩陣：{title}（列＝truth，欄＝系統；T9 欄後附備援分布）", "",
         "| truth＼系統 | " + " | ".join(LABELS) + " | 合計 |", "|---|" + "---|" * (len(LABELS) + 1)]
    for tl in LABELS:
        row = m["confusion"][tl]
        tot = sum(row.values())
        if tot == 0:
            continue
        L.append(f"| **{tl}** | " + " | ".join(str(row[s]) if row[s] else "·" for s in LABELS) + f" | {tot} |")
    L.append("| **系統合計** | " + " | ".join(str(m["sys_label_dist"][s]["x"]) for s in LABELS) + f" | {m['n']} |")
    L.append(f"\n系統 T9 的備援等級分布：{m['t9_fallback_dist']}；T9 依 truth 拆分（被轉 T9／該 truth 總數）："
             + "、".join(f"{k} {v[0]}/{v[1]}" for k, v in m["t9_by_truth"].items() if v[1]) + "\n")
    return L


def case_list(title: str, xs: list[dict]) -> list[str]:
    if not xs:
        return [f"- {title}：（無）"]
    return [f"- {title}（{len(xs)}）：" + "；".join(
        f"{x['id']}（truth {x['truth']}{'·' + x['truth_source'] if x.get('truth_source') else ''}"
        f"{'·信心 ' + x['truth_conf'] if x.get('truth_conf') else ''} → {x['sys']}"
        f"{'，' + str(x['n_q']) + ' 題' if x.get('n_q') is not None else ''}"
        f"{'，' + x['stop'] if x.get('stop') else ''}）" for x in xs)]


def detail_block(title: str, m: dict) -> list[str]:
    L = [f"#### 逐例：{title}", ""]
    L += case_list("Hard stop 漏判", m["hs_miss"])
    L += case_list("truth T0（含 HS）under，嚴格", m["t0_under_strict_cases"])
    L += case_list("truth T0（含 HS）under，假設護理師可得", m["t0_under_nurse_cases"])
    L += case_list("truth T1 under，嚴格", m["t1_under_strict_cases"])
    L += case_list("truth T1 under，假設護理師可得", m["t1_under_nurse_cases"])
    L += case_list("truth T2–T4 被給 T0／HS", m["over_to_t0_from_t2_4_cases"])
    L += case_list("假 Hard stop", m["false_hs"])
    L.append(f"- premature（記為 HS miss）：{m['premature'] or '（無）'}")
    L.append(f"- stop 原因：{m['stop_reasons']}；抽取失敗呼叫數：{m['extract_failure_calls']}")
    L.append("")
    return L


def main() -> None:
    h_rows, h_checks = holdout()
    d_rows, _ = dev()
    ids_gpt = {r["id"] for r in h_rows if r["sys"]["gpt"] is not None}
    ids_gem = {r["id"] for r in h_rows if r["sys"]["gemma"] is not None}
    h_arms = ["a_full_info", "b_scripted", "c_opus_replay", "structured", "gpt", "gemma"]
    d_arms = ["a_full_info", "b_scripted", "structured", "gpt", "gemma", "nemotron"]
    subsets = {"all": h_rows,
               "gpt135": [r for r in h_rows if r["id"] in ids_gpt],
               "gemma67": [r for r in h_rows if r["id"] in ids_gem],
               # 敏感度分析：只留兩位 LLM 標註者一致的 truth（排除 48 例 AI 代理裁定）
               "gpt135_consensus": [r for r in h_rows if r["id"] in ids_gpt and r["truth_source"] == "consensus"],
               "gpt135_adjudicated": [r for r in h_rows if r["id"] in ids_gpt and r["truth_source"] == "adjudicated"]}
    H = {f"{s}::{a}": metrics(rows, a) for s, rows in subsets.items() for a in h_arms}
    D = {f"all::{a}": metrics(d_rows, a) for a in d_arms}
    pairs = {
        "holdout_gpt135_structured_vs_gpt": paired(subsets["gpt135"], "structured", "gpt"),
        "holdout_gemma67_structured_vs_gemma": paired(subsets["gemma67"], "structured", "gemma"),
        "holdout_gemma67_gpt_vs_gemma": paired(subsets["gemma67"], "gpt", "gemma"),
        "dev119_gpt_vs_gemma": paired(d_rows, "gpt", "gemma"),
        "dev119_structured_vs_gemma": paired(d_rows, "structured", "gemma"),
        "dev119_gemma_vs_nemotron": paired(d_rows, "gemma", "nemotron"),
    }
    # 子集組成
    def comp(rows):
        return {"n": len(rows), "truth": dict(Counter(r["truth"]["label"] for r in rows)),
                "truth_source": dict(Counter(r["truth_source"] for r in rows))}
    composition = {"holdout_all": comp(h_rows), "holdout_gpt135": comp(subsets["gpt135"]),
                   "holdout_gemma67": comp(subsets["gemma67"]), "dev119": comp(d_rows),
                   "gemma67_subset_of_gpt135": ids_gem <= ids_gpt,
                   "holdout_gpt_missing": sorted({r["id"] for r in h_rows} - ids_gpt),
                   "holdout_gpt_missing_truth": {r["id"]: r["truth"]["label"] for r in h_rows if r["id"] not in ids_gpt},
                   "holdout_gemma_missing_truth": dict(Counter(r["truth"]["label"] for r in h_rows if r["id"] not in ids_gem))}
    checks = {"holdout_internal": h_checks, "vs_report_json": check_against_reports(h_rows, d_rows, H, D)}
    res = {"sources": {"holdout_closed": {a: rel(p) for a, p in CLOSED["holdout"].items()},
                       "holdout_layers": rel(SYNTH_JSON), "holdout_truth": [rel(HOLDOUT_REFERENCE), rel(HOLDOUT_TRUTH)],
                       "dev_closed": {a: rel(p) for a, p in CLOSED["dev"].items()},
                       "dev_truth": ["data/scenarios_v0.2.yaml", "data/scenarios_midband_v0.1.yaml"]},
           "composition": composition, "holdout": H, "dev": D, "paired": pairs, "checks": checks}
    (OUT / "results_combined.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    L = ["# 自動產生的表（recompute.py）", "", "比率格式：x/n（%；Wilson 95% CI）。", ""]
    L += ["## 子集組成", "", "```", json.dumps(composition, ensure_ascii=False, indent=1), "```", ""]
    L += table_block("保留集全體 150 例（gpt 135、Gemma 67 為各自完成數，不可並列）", {a: H[f"all::{a}"] for a in h_arms}, h_arms)
    L += table_block("保留集配對：gpt 完成的 135 例", {a: H[f"gpt135::{a}"] for a in h_arms if a != "gemma"},
                     [a for a in h_arms if a != "gemma"])
    L += table_block("保留集配對：Gemma 完成的 67 例（偏誤子集）", {a: H[f"gemma67::{a}"] for a in h_arms}, h_arms)
    for s, t in (("gpt135_consensus", "敏感度分析：gpt 的 135 例中 truth 為兩位標註者一致者"),
                 ("gpt135_adjudicated", "敏感度分析：gpt 的 135 例中 truth 為 AI 代理裁定者")):
        L += table_block(t, {a: H[f"{s}::{a}"] for a in h_arms if a != "gemma"}, [a for a in h_arms if a != "gemma"])
    L += table_block("開發集 119 例（truth＝Clinical Owner；調規則用，偏樂觀）", {a: D[f"all::{a}"] for a in d_arms}, d_arms)
    L += ["## 配對完全一致差異（discordant pairs、精確 McNemar 雙尾）", "", "```",
          json.dumps(pairs, ensure_ascii=False, indent=1), "```", ""]
    L += ["## 混淆矩陣", ""]
    for key, title in (("gpt135::gpt", "保留集 gpt arm（135）"), ("gpt135::structured", "保留集 structured（gpt 的 135 例）"),
                       ("all::structured", "保留集 structured（150）"), ("gemma67::gemma", "保留集 Gemma（67）"),
                       ("gemma67::gpt", "保留集 gpt（Gemma 的 67 例）"), ("gemma67::structured", "保留集 structured（Gemma 的 67 例）"),
                       ("all::a_full_info", "保留集 (a) 全資訊規則（150）")):
        L += confusion_block(title, H[key])
    for a in ("structured", "gpt", "gemma", "nemotron"):
        L += confusion_block(f"開發集 {a}（119）", D[f"all::{a}"])
    L += ["## 逐例清單", ""]
    for key, title in (("gpt135::gpt", "保留集 gpt arm（135）"), ("all::structured", "保留集 structured（150）"),
                       ("gemma67::gemma", "保留集 Gemma（67）"), ("all::a_full_info", "保留集 (a) 全資訊（150）")):
        L += detail_block(title, H[key])
    for a in ("structured", "gpt", "gemma", "nemotron"):
        L += detail_block(f"開發集 {a}（119）", D[f"all::{a}"])
    L += ["## 與既有報告 JSON 的核對", "", "```", json.dumps(checks, ensure_ascii=False, indent=1), "```", ""]
    (OUT / "tables_combined.md").write_text("\n".join(L), encoding="utf-8")
    print("ok", OUT / "results_combined.json", OUT / "tables_combined.md")


if __name__ == "__main__":
    main()
