#!/usr/bin/env python3
"""依 Clinical Owner 逐例裁定（2026-12-26）重算保留集 150 例的分流指標；不改任何既有檔案、不打 API。

執行（repo 根目錄）：
    PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B reports/holdout_owner_rulings_2026-12-26_inputs/recompute_owner.py

重用 reports/triage_accuracy_2026-12-20_inputs/recompute_combined.py 的 holdout()／metrics()／paired()（定義完全相同），
只在記憶體中對 2 例覆寫 truth（truth 檔 _final.json 為凍結檔，不得更動）。
輸出（本腳本所在目錄）：results_owner.json、tables_owner.md。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True

_SPEC = importlib.util.spec_from_file_location(
    "recompute_combined", REPO / "reports" / "triage_accuracy_2026-12-20_inputs" / "recompute_combined.py")
RC = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(RC)

from acs_triage.pathway import tier9_fallback  # noqa: E402
from acs_triage.rules import SlotState  # noqa: E402
from sim.closed_loop import HOLDOUT_SCENARIOS  # noqa: E402
from sim.synth_eval import urgency  # noqa: E402
from sim.synth_gen import load_synth_cases  # noqa: E402

# Clinical Owner 裁定（2026-12-26）：只有這 2 例改動 truth；其餘 8 例（063、071、072、097、100、129、092、121）維持原 truth。
OVERRIDES = {"SYN-006": {"tier": 9, "hs": False}, "SYN-067": {"tier": 1, "hs": False}}
RESULTS_COMBINED = REPO / "reports" / "triage_accuracy_2026-12-20_inputs" / "results_combined.json"
ARMS = ["structured", "gpt", "gemma"]
MAIN = [("exact", "完全一致（tier＋HS）"), ("hs_sensitivity", "Hard stop 敏感度"),
        ("t0_under_strict", "truth T0（含 HS）under，嚴格"), ("t0_under_nurse", "truth T0（含 HS）under，護理師可得"),
        ("t1_under_strict", "truth T1 under，嚴格"), ("t1_under_nurse", "truth T1 under，護理師可得"),
        ("over_to_t0_from_t2_4", "truth T2–T4 被給 T0／HS"), ("t9", "轉人工 T9（全部通話）"),
        ("truth_t9_recall", "truth T9 被正確給 T9"),
        ("under_all_strict", "全體 under（嚴格）"), ("under_all_nurse", "全體 under（護理師可得）"),
        ("over_all", "全體 over")]


def apply_overrides(rows, cases):
    out = copy.deepcopy(rows)
    for r in out:
        o = OVERRIDES.get(r["id"])
        if not o:
            continue
        slots = cases[r["id"]].slots
        fb = tier9_fallback(SlotState(slots))[0] if (o["tier"] == 9 and not o["hs"]) else None
        t = RC.outcome(o["tier"], o["hs"], fb, confidence="owner")
        t["urg"] = urgency(o["tier"], o["hs"], SlotState(slots))   # 同 synth_eval.ref_outcome
        r["truth"], r["truth_source"] = t, "owner_ruling"
    return out


def diff_paths(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [p for k in sorted(set(a) | set(b)) for p in diff_paths(a.get(k), b.get(k), f"{path}/{k}")]
    return [] if a == b else [path]


def jn(x):
    return json.loads(json.dumps(x, ensure_ascii=False))


def main() -> None:
    rows0, _ = RC.holdout()
    cases = {c.id: c for c in load_synth_cases(HOLDOUT_SCENARIOS)}
    rows1 = apply_overrides(rows0, cases)
    assert len(rows0) == 150 and all(i in {r["id"] for r in rows0} for i in OVERRIDES)
    M0 = {a: jn(RC.metrics(rows0, a)) for a in ARMS}
    M1 = {a: jn(RC.metrics(rows1, a)) for a in ARMS}

    # (1) 無覆寫與 results_combined.json 一致性
    stored = json.loads(RESULTS_COMBINED.read_text(encoding="utf-8"))["holdout"]
    parity = {a: diff_paths(M0[a], stored[f"all::{a}"]) for a in ARMS}
    parity_pass = all(not v for v in parity.values())
    pair_stored = json.loads(RESULTS_COMBINED.read_text(encoding="utf-8"))["paired"]
    P0 = jn(RC.paired(rows0, "gpt", "gemma")); P1 = jn(RC.paired(rows1, "gpt", "gemma"))
    # results_combined 的 paired 只有 gemma67 子集版，保留集 150 例版為新增（不比對）
    # (2) 變動只來自 2 例：排除這 2 例後，兩種 truth 下全部指標完全相同
    rest0 = [r for r in rows0 if r["id"] not in OVERRIDES]
    rest1 = [r for r in rows1 if r["id"] not in OVERRIDES]
    only2 = all(not diff_paths(jn(RC.metrics(rest0, a)), jn(RC.metrics(rest1, a))) for a in ARMS)
    others_same = all(a["truth"] == b["truth"] for a, b in zip(rows0, rows1) if a["id"] not in OVERRIDES)
    only2 = only2 and others_same

    # (3) 逐例旗標：單例 metrics 的 x
    def flags(rows, arm):
        d = {}
        for r in rows:
            if r["id"] not in OVERRIDES:
                continue
            m = RC.metrics([r], arm)
            d[r["id"]] = {k: {"in_denominator": m[k]["n"] > 0, "hit": m[k]["x"] > 0} for k, _ in MAIN}
        return d
    F0 = {a: flags(rows0, a) for a in ARMS}; F1 = {a: flags(rows1, a) for a in ARMS}
    changes = {"changed_metrics": {}, "case_detail": {}}
    for a in ARMS:
        for k, _ in MAIN:
            x0, x1 = M0[a][k], M1[a][k]
            if (x0["x"], x0["n"]) != (x1["x"], x1["n"]):
                changes["changed_metrics"][f"{a}::{k}"] = {"原 truth": [x0["x"], x0["n"]], "依裁定": [x1["x"], x1["n"]]}
        for cid in OVERRIDES:
            ch = {k: {"原 truth": F0[a][cid][k], "依裁定": F1[a][cid][k]} for k, _ in MAIN if F0[a][cid][k] != F1[a][cid][k]}
            row0 = next(r for r in rows0 if r["id"] == cid); row1 = next(r for r in rows1 if r["id"] == cid)
            changes["case_detail"][f"{a}::{cid}"] = {"truth": [row0["truth"]["label"], row1["truth"]["label"]],
                                                     "sys": RC.show(row0["sys"][a]), "metric_membership_changes": ch}
    paired = {"gpt_vs_gemma_150": {"原 truth": P0, "依裁定": P1}}
    res = {"overrides": OVERRIDES, "unchanged_rulings_not_applied": ["SYN-063", "SYN-071", "SYN-072", "SYN-097", "SYN-100", "SYN-129", "SYN-092", "SYN-121"],
           "check_parity_no_override_vs_results_combined": {"pass": parity_pass, "mismatch_paths": parity},
           "check_changes_only_from_overrides": only2,
           "original_truth": M0, "owner_truth": M1, "paired": paired, "changes": changes}
    (OUT / "results_owner.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- Markdown
    L = ["# 保留集 150 例：原 truth vs 依 Clinical Owner 裁定（自動產生）", "",
         "覆寫表（記憶體內覆寫，truth 檔未改）：" + "；".join(f"{k} → {'T9' if v['tier']==9 else 'T'+str(v['tier'])}" for k, v in OVERRIDES.items()),
         "維持原 truth（未套用）：" + "、".join(res["unchanged_rulings_not_applied"]), "",
         "格式：x/n（%；Wilson 95% CI）。護理師可得＝系統 T9 不算 under。", "",
         "| 指標 | " + " | ".join(f"{a} 原／裁定" for a in ARMS) + " |", "|---|" + "---|" * len(ARMS)]
    for k, name in MAIN:
        L.append(f"| {name} | " + " | ".join(f"{RC.fmt(M0[a][k])}<br>**{RC.fmt(M1[a][k])}**" if M0[a][k] != M1[a][k] else f"{RC.fmt(M0[a][k])}<br>（同）" for a in ARMS) + " |")
    L += ["", "（每格上列＝原 truth；下列粗體＝依裁定；「（同）」＝兩種 truth 相同。）", "",
          "## 並排（欄＝arm × truth）", "", "| 指標 | " + " | ".join(f"{a} 原" for a in ARMS) + " | " + " | ".join(f"{a} 裁定" for a in ARMS) + " |",
          "|---|" + "---|" * 6]
    for k, name in MAIN:
        L.append(f"| {name} | " + " | ".join(RC.fmt(M0[a][k]) for a in ARMS) + " | " + " | ".join(RC.fmt(M1[a][k]) for a in ARMS) + " |")
    L += ["", f"gpt vs Gemma 完全一致精確 McNemar（150 例）：原 p＝{P0['mcnemar_exact_p']}（僅 gpt 對 {len(P0['only_gpt_exact'])}、僅 Gemma 對 {len(P0['only_gemma_exact'])}）；"
          f"裁定 p＝{P1['mcnemar_exact_p']}（僅 gpt 對 {len(P1['only_gpt_exact'])}、僅 Gemma 對 {len(P1['only_gemma_exact'])}）。", "",
          "## 變動的指標", ""]
    for k, v in changes["changed_metrics"].items():
        L.append(f"- {k}：{v['原 truth'][0]}/{v['原 truth'][1]} → {v['依裁定'][0]}/{v['依裁定'][1]}")
    if not changes["changed_metrics"]:
        L.append("- （無）")
    L += ["", "## 逐例變動（SYN-006、SYN-067）", "", "| arm | case | truth 原→裁定 | 系統輸出 | 指標歸屬變動（分母／命中） |", "|---|---|---|---|---|"]
    for key, v in changes["case_detail"].items():
        a, cid = key.split("::")
        desc = "；".join(f"{k}: 分母 {int(c['原 truth']['in_denominator'])}→{int(c['依裁定']['in_denominator'])}、命中 {int(c['原 truth']['hit'])}→{int(c['依裁定']['hit'])}"
                         for k, c in v["metric_membership_changes"].items()) or "（無）"
        L.append(f"| {a} | {cid} | {v['truth'][0]}→{v['truth'][1]} | {v['sys']} | {desc} |")
    L += ["", "## 自動檢查", "",
          f"- 無覆寫 vs results_combined.json：{'PASS' if parity_pass else 'FAIL'}" + ("" if parity_pass else f"；不一致：{parity}"),
          f"- 變動只來自 SYN-006、SYN-067（排除此 2 例後兩種 truth 全部指標相同，且其餘 148 例 truth 相同）：{'PASS' if only2 else 'FAIL'}", ""]
    (OUT / "tables_owner.md").write_text("\n".join(L), encoding="utf-8")
    print(f"PARITY (no override vs results_combined.json): {'PASS' if parity_pass else 'FAIL ' + str(parity)}")
    print(f"ONLY-2-CASES: {'PASS' if only2 else 'FAIL'}")
    print("overrides:", json.dumps(OVERRIDES))


if __name__ == "__main__":
    main()
