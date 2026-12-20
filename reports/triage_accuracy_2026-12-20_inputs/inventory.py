#!/usr/bin/env python3
"""盤點 reports/ 內與「分流等級正確率」有關的既有評估，從各 JSON 讀出原報告定義下的主要數字（唯讀、不打 API）。

執行（repo 根目錄）：python3 -B reports/triage_accuracy_2026-12-20_inputs/inventory.py
輸出：本目錄 inventory.md

注意：各報告的指標定義不同（舊的開發集報告 exact 只比 tier、under/over 不計 T9；保留集報告以急迫度比較、T9 依備援換算），
本檔照各報告原定義列出，不重新定義；跨列不可直接比較。凍結版 0.12.0 的數字以 recompute.py 為準。
"""
from __future__ import annotations

import glob
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
R = REPO / "reports"
OUT = Path(__file__).resolve().parent


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def dev_eval_row(m: dict) -> str:
    hs = m["hard_stop"]
    return (f"exact(tier) {m['exact_rate'] * 100:.1f}%；HS {hs['hit']}/{hs['truth']}；under {len(m['under_triage']['cases'])}；"
            f"over {len(m['over_triage']['cases'])}；abstain FP/FN {len(m['abstention']['fp'])}/{len(m['abstention']['fn'])}")


rows: list[list[str]] = []

# 1. 開發集 ScriptedPatient（舊基線）
for f in sorted(R.glob("eval_2026-10-1[34]_*.json")):
    m = load(f)
    rows.append(["開發集", f"ScriptedPatient（{f.stem.split('_')[-1]}）", "0.4–0.5（舊）", f"{m['n_scored']}/{m['n_cases']}",
                 "完整", dev_eval_row(m), f.relative_to(REPO).as_posix()])

# 2. 開發集 D-34 Opus 病人（結構化答案）＋同檔 Scripted
for f in sorted(R.glob("eval_2026-1*_llm*.json")):
    if "transcripts" in f.name or "synth_v1" in f.name:
        continue
    d = load(f)
    m = d["metrics"]
    rows.append(["開發集", f"LLM 病人（{d.get('model')}）結構化答案", d.get("rules_version", "?"),
                 f"{m['n_scored']}/{m['n_cases']}", "完整" if not d.get("errors") else f"錯誤 {len(d['errors'])}",
                 dev_eval_row(m), f.relative_to(REPO).as_posix()])
    if f.name == "eval_2026-11-25_llm_opus-5-5_medium.json":
        sm = d["scripted_metrics"]
        rows.append(["開發集", "ScriptedPatient（同檔 scripted_metrics）", d["rules_version"],
                     f"{sm['n_scored']}/{sm['n_cases']}", "完整", dev_eval_row(sm), f.relative_to(REPO).as_posix()])

# 3. M3 shadow：模型直接分級（輸入＝Scripted 結束時 slot）
for f in sorted(R.glob("m3a_jev_*.json")):
    d = load(f)
    c = Counter(r.get("model_vs_truth") for r in d["rows"])
    rows.append(["開發集", "M3a Jev 分級（shadow，輸入為 slot）", "0.5.x", f"{len(d['rows'])}", f"錯誤 {len(d.get('errors') or [])}",
                 f"model_vs_truth {dict(c)}", f.relative_to(REPO).as_posix()])
for f in sorted(R.glob("m3b_openai_*.json")):
    d = load(f)
    t = d["tier"]
    c = Counter(r.get("model_vs_truth") for r in t) if isinstance(t, list) else {}
    rows.append(["開發集", "M3b gpt-6.1-sol 分級（shadow）", "0.5.x", f"{len(t)}", f"錯誤 {len(d.get('errors') or [])}",
                 f"model_vs_truth {dict(c)}", f.relative_to(REPO).as_posix()])

# 4. 開發集重放（不補問）
for f in sorted(R.glob("e2e_2026-10-18_keyword*.json")):
    d = load(f)
    m = d["metrics"]
    rows.append(["開發集", f"重放（不補問）關鍵詞抽取器{'（只收被問題）' if 'askedonly' in f.name else ''}", "0.5.1",
                 f"{m['n_scored']}/{m['n_cases']}", "完整", dev_eval_row(m), f.relative_to(REPO).as_posix()])
d = load(R / "e2e_llm_extractors_2026-10-26.json")
for k, v in d["cells"].items():
    rows.append(["開發集", f"重放（不補問）{k}", d["meta"]["rules_version"], f"{v['metrics']['n_scored']}", "完整",
                 dev_eval_row(v["metrics"]), "reports/e2e_llm_extractors_2026-10-26.json"])

# 5. 開發集閉環（抽取器 v2）
closed = sorted(glob.glob(str(R / "extractor_v2_2026-*_inputs" / "closed_dev_*.json"))) + \
    [str(R / "nemotron_dev_2026-12-11_inputs" / "closed_dev_nemotron.json")]
for fs in closed:
    f = Path(fs)
    d = load(f)
    m = d["metrics"]
    if not isinstance(m, dict) or "hs_truth" not in m:
        continue
    ext = (d["meta"].get("extractor") or {}).get("extractor") or "structured（Opus 結構化值）"
    n_err = sum(1 for c in d["cases"] if c.get("error"))
    rows.append(["開發集", f"閉環 {ext}（{f.name}）", f"{d['meta'].get('rules_version')}／提示 {d['meta'].get('prompts_version')}",
                 f"{m['n']}", "完整" if n_err == 0 else f"錯誤 {n_err}",
                 f"exact(tier) {m['exact'] * 100:.1f}%；HS {m['hs_hit']}/{m['hs_truth']}；under {len(m['under'])}；over {len(m['over'])}；T9 {m['t9']}",
                 f.relative_to(REPO).as_posix()])

# 6. 保留集三層（synth_eval）
for f, key in ((R / "synth_eval_2026-10-26.json", "ref_agree"),
               (R / "extractor_v2_2026-11-25_inputs" / "synth_eval_2026-11-25.json", "vs_truth")):
    d = load(f)
    for layer, name in (("a", "(a) 全資訊規則（上限）"), ("b", "(b) Scripted"), ("c", "(c) Opus 病人逐字稿重放")):
        m = d["metrics"][key][layer]
        rows.append(["保留集", name, d["rules_version"], f"{m['n']}（{'參考一致子集' if key == 'ref_agree' else 'truth'}）", "完整",
                     f"exact {m['exact']['x']}/{m['exact']['n']}；HS {m['hs_sensitivity']['x']}/{m['hs_sensitivity']['n']}；"
                     f"under {m['under']['x']}；over {m['over']['x']}；T9 {m['t9']['x']}",
                     f.relative_to(REPO).as_posix()])

# 7. 保留集閉環（一次性，凍結版）
for arm in ("structured", "gpt", "gemma"):
    f = R / "extractor_v2_2026-11-25_inputs" / f"closed_holdout_{arm}.json"
    d = load(f)
    m = d["metrics"]["truth"]
    n_err = sum(1 for c in d["cases"] if c.get("error"))
    rows.append(["保留集", f"閉環 {arm}", "0.12.0（凍結）", f"{m['n']}/150", "完整" if not n_err else f"未完成 {n_err}（API 用量上限）",
                 f"exact {m['exact']['x']}/{m['exact']['n']}；HS {m['hs_sensitivity']['x']}/{m['hs_sensitivity']['n']}；"
                 f"under {m['under']['x']}；over {m['over']['x']}；T9 {m['t9']['x']}", f.relative_to(REPO).as_posix()])

L = ["# 分流正確率相關評估盤點（inventory.py 自動產生；各列照原報告定義）", "",
     "| 資料集 | 方式 | 版本 | n | 完整性 | 主要數字（原報告定義） | 來源 |", "|---|---|---|---|---|---|---|"]
L += ["| " + " | ".join(r) + " |" for r in rows]
(OUT / "inventory.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(rows), "rows ->", OUT / "inventory.md")
