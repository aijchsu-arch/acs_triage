# 分流正確率相關評估盤點（inventory.py 自動產生；各列照原報告定義）

| 資料集 | 方式 | 版本 | n | 完整性 | 主要數字（原報告定義） | 來源 |
|---|---|---|---|---|---|---|
| 開發集 | ScriptedPatient（clean） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 99.1%；HS 27/27；under 0；over 0；abstain FP/FN 1/0 | reports/eval_2026-10-13_clean.json |
| 開發集 | ScriptedPatient（stt） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 99.1%；HS 27/27；under 0；over 0；abstain FP/FN 1/0 | reports/eval_2026-10-13_low_stt.json |
| 開發集 | ScriptedPatient（vague） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 75.9%；HS 27/27；under 0；over 0；abstain FP/FN 28/0 | reports/eval_2026-10-13_vague.json |
| 開發集 | ScriptedPatient（clean） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-14_clean.json |
| 開發集 | ScriptedPatient（stt） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-14_low_stt.json |
| 開發集 | ScriptedPatient（vague） | 0.4–0.5（舊） | 116/119 | 完整 | exact(tier) 75.9%；HS 27/27；under 0；over 0；abstain FP/FN 28/0 | reports/eval_2026-10-14_vague.json |
| 開發集 | LLM 病人（claude-haiku-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 94.0%；HS 27/27；under 0；over 2；abstain FP/FN 4/1 | reports/eval_2026-10-15_llm.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-15_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-15_llm_opus-5-5_medium_r2.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-15_llm_opus-5-5_medium_r3.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.1 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-15_llm_opus-5-5_medium_r4.json |
| 開發集 | LLM 病人（claude-haiku-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 94.0%；HS 26/27；under 2；over 1；abstain FP/FN 3/1 | reports/eval_2026-10-15_llm_prompt0.1.json |
| 開發集 | LLM 病人（claude-sonnet-5-5）結構化答案 | 0.5.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-15_llm_sonnet-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.1 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-16_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.1 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-16_llm_opus-5-5_medium_r2.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.5.2 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-18_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.6.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-18_llm_opus-5-5_medium_r2.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.6.0 | 116/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-18_llm_opus-5-5_medium_r3.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.7.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-19_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.7.1 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-20_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.8.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-10-23_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.9.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-03_llm_opus-5-5_medium_r2.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.10.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-05_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.11.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-16_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.11.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-17_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.11.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-18_llm_opus-5-5_medium.json |
| 開發集 | LLM 病人（claude-opus-5-5）結構化答案 | 0.12.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-25_llm_opus-5-5_medium.json |
| 開發集 | ScriptedPatient（同檔 scripted_metrics） | 0.12.0 | 119/119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/eval_2026-11-25_llm_opus-5-5_medium.json |
| 開發集 | M3a Jev 分級（shadow，輸入為 slot） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'under': 47, 'over': 23, 'exact': 41, None: 3, 'same_urgency': 5} | reports/m3a_jev_2026-10-15_all.json |
| 開發集 | M3a Jev 分級（shadow，輸入為 slot） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'under': 31, 'exact': 66, None: 3, 'same_urgency': 5, 'over': 14} | reports/m3a_jev_2026-10-15_known.json |
| 開發集 | M3a Jev 分級（shadow，輸入為 slot） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'under': 31, 'exact': 66, None: 3, 'same_urgency': 5, 'over': 14} | reports/m3a_jev_2026-10-16_known.json |
| 開發集 | M3a Jev 分級（shadow，輸入為 slot） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'under': 31, 'exact': 66, None: 3, 'same_urgency': 5, 'over': 14} | reports/m3a_jev_2026-10-16_known_r2.json |
| 開發集 | M3b gpt-6.1-sol 分級（shadow） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'exact': 77, None: 3, 'over': 21, 'under': 16, 'same_urgency': 2} | reports/m3b_openai_2026-10-15_gpt-6.1-sol.json |
| 開發集 | M3b gpt-6.1-sol 分級（shadow） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'exact': 75, 'over': 23, None: 3, 'under': 16, 'same_urgency': 2} | reports/m3b_openai_2026-10-16_gpt-6.1-sol.json |
| 開發集 | M3b gpt-6.1-sol 分級（shadow） | 0.5.x | 119 | 錯誤 0 | model_vs_truth {'exact': 76, 'over': 21, None: 3, 'under': 17, 'same_urgency': 2} | reports/m3b_openai_2026-10-16_gpt-6.1-sol_r2.json |
| 開發集 | 重放（不補問）關鍵詞抽取器 | 0.5.1 | 116/119 | 完整 | exact(tier) 55.2%；HS 14/27；under 0；over 14；abstain FP/FN 30/8 | reports/e2e_2026-10-18_keyword.json |
| 開發集 | 重放（不補問）關鍵詞抽取器（只收被問題） | 0.5.1 | 116/119 | 完整 | exact(tier) 62.1%；HS 15/27；under 0；over 14；abstain FP/FN 29/1 | reports/e2e_2026-10-18_keyword_askedonly.json |
| 開發集 | 重放（不補問）structured | 0.8.0 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；abstain FP/FN 0/0 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）keyword/ref | 0.8.0 | 119 | 完整 | exact(tier) 53.8%；HS 13/27；under 0；over 16；abstain FP/FN 34/5 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）keyword/phone | 0.8.0 | 119 | 完整 | exact(tier) 43.7%；HS 8/27；under 0；over 10；abstain FP/FN 52/5 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）gpt/ref | 0.8.0 | 119 | 完整 | exact(tier) 86.6%；HS 23/27；under 0；over 0；abstain FP/FN 16/0 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）gpt/phone | 0.8.0 | 119 | 完整 | exact(tier) 83.2%；HS 22/27；under 0；over 2；abstain FP/FN 18/0 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）gemma/ref | 0.8.0 | 119 | 完整 | exact(tier) 66.4%；HS 23/27；under 0；over 14；abstain FP/FN 21/5 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 重放（不補問）gemma/phone | 0.8.0 | 119 | 完整 | exact(tier) 63.0%；HS 21/27；under 0；over 20；abstain FP/FN 17/7 | reports/e2e_llm_extractors_2026-10-26.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma.dev15.json） | 0.8.0／提示 2.0-dev15 | 119 | 完整 | exact(tier) 91.6%；HS 26/27；under 1；over 3；T9 18 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gemma.dev15.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma.json） | 0.8.0／提示 2.0-dev16 | 119 | 完整 | exact(tier) 92.4%；HS 27/27；under 0；over 3；T9 18 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gemma.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma_limit3.json） | 0.8.0／提示 2.0-dev13 | 3 | 完整 | exact(tier) 100.0%；HS 1/1；under 0；over 0；T9 0 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gemma_limit3.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.dev15.json） | 0.8.0／提示 2.0-dev15 | 119 | 完整 | exact(tier) 89.9%；HS 26/27；under 4；over 2；T9 18 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gpt.dev15.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.json） | 0.8.0／提示 2.0-dev16 | 119 | 完整 | exact(tier) 97.5%；HS 27/27；under 0；over 2；T9 13 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gpt.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt_limit3.json） | 0.8.0／提示 2.0-dev13 | 3 | 完整 | exact(tier) 100.0%；HS 1/1；under 0；over 0；T9 0 | reports/extractor_v2_2026-10-27_inputs/closed_dev_gpt_limit3.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured.json） | 0.8.0／提示 2.0-dev10 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-10-27_inputs/closed_dev_structured.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma.json） | 0.9.0／提示 2.0-dev24 | 119 | 完整 | exact(tier) 89.9%；HS 27/27；under 0；over 7；T9 15 | reports/extractor_v2_2026-11-03_inputs/closed_dev_gemma.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.json） | 0.9.0／提示 2.0-dev24 | 119 | 完整 | exact(tier) 95.0%；HS 27/27；under 0；over 2；T9 16 | reports/extractor_v2_2026-11-03_inputs/closed_dev_gpt.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured.json） | 0.9.0／提示 2.0-dev24 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-11-03_inputs/closed_dev_structured.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma.json） | 0.10.0／提示 2.0-dev26 | 119 | 完整 | exact(tier) 96.6%；HS 27/27；under 0；over 2；T9 14 | reports/extractor_v2_2026-11-05_inputs/closed_dev_gemma.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.json） | 0.10.0／提示 2.0-dev26 | 119 | 完整 | exact(tier) 96.6%；HS 27/27；under 0；over 2；T9 14 | reports/extractor_v2_2026-11-05_inputs/closed_dev_gpt.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured.json） | 0.10.0／提示 2.0-dev25 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-11-05_inputs/closed_dev_structured.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma_1116_superseded.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 94.1%；HS 27/27；under 1；over 2；T9 14 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gemma_1116_superseded.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma_final.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.0%；HS 27/27；under 0；over 2；T9 14 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gemma_final.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma_final_flag.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.0%；HS 27/27；under 0；over 2；T9 14 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gemma_final_flag.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.8%；HS 27/27；under 0；over 2；T9 15 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gpt.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt_final.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.8%；HS 27/27；under 0；over 2；T9 15 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gpt_final.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt_final_flag.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.8%；HS 27/27；under 0；over 2；T9 15 | reports/extractor_v2_2026-11-16_inputs/closed_dev_gpt_final_flag.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-11-16_inputs/closed_dev_structured.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured_final_flag.json） | 0.11.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-11-16_inputs/closed_dev_structured_final_flag.json |
| 開發集 | 閉環 gemma-4-26b-a4b-it-mlx（closed_dev_gemma.json） | 0.12.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 95.8%；HS 27/27；under 0；over 1；T9 16 | reports/extractor_v2_2026-11-25_inputs/closed_dev_gemma.json |
| 開發集 | 閉環 gpt-6.1-sol（closed_dev_gpt.json） | 0.12.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 98.3%；HS 27/27；under 0；over 1；T9 13 | reports/extractor_v2_2026-11-25_inputs/closed_dev_gpt.json |
| 開發集 | 閉環 structured（Opus 結構化值）（closed_dev_structured.json） | 0.12.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 100.0%；HS 27/27；under 0；over 0；T9 12 | reports/extractor_v2_2026-11-25_inputs/closed_dev_structured.json |
| 開發集 | 閉環 nvidia-nemotron-3.5-super-vl-120b-a12b-mlx（closed_dev_nemotron.json） | 0.12.0／提示 2.0-dev27 | 119 | 完整 | exact(tier) 81.5%；HS 26/27；under 1；over 11；T9 12 | reports/nemotron_dev_2026-12-11_inputs/closed_dev_nemotron.json |
| 保留集 | (a) 全資訊規則（上限） | 0.8.0 | 130（參考一致子集） | 完整 | exact 108/130；HS 51/51；under 14；over 8；T9 16 | reports/synth_eval_2026-10-26.json |
| 保留集 | (b) Scripted | 0.8.0 | 130（參考一致子集） | 完整 | exact 97/130；HS 49/51；under 26；over 7；T9 22 | reports/synth_eval_2026-10-26.json |
| 保留集 | (c) Opus 病人逐字稿重放 | 0.8.0 | 130（參考一致子集） | 完整 | exact 97/130；HS 49/51；under 26；over 7；T9 22 | reports/synth_eval_2026-10-26.json |
| 保留集 | (a) 全資訊規則（上限） | 0.12.0 | 150（truth） | 完整 | exact 104/150；HS 51/51；under 13；over 27；T9 25 | reports/extractor_v2_2026-11-25_inputs/synth_eval_2026-11-25.json |
| 保留集 | (b) Scripted | 0.12.0 | 150（truth） | 完整 | exact 95/150；HS 49/51；under 26；over 25；T9 30 | reports/extractor_v2_2026-11-25_inputs/synth_eval_2026-11-25.json |
| 保留集 | (c) Opus 病人逐字稿重放 | 0.12.0 | 150（truth） | 完整 | exact 96/150；HS 49/51；under 25；over 25；T9 27 | reports/extractor_v2_2026-11-25_inputs/synth_eval_2026-11-25.json |
| 保留集 | 閉環 structured | 0.12.0（凍結） | 150/150 | 完整 | exact 95/150；HS 48/51；under 26；over 25；T9 27 | reports/extractor_v2_2026-11-25_inputs/closed_holdout_structured.json |
| 保留集 | 閉環 gpt | 0.12.0（凍結） | 135/150 | 未完成 15（API 用量上限） | exact 95/135；HS 49/50；under 12；over 25；T9 22 | reports/extractor_v2_2026-11-25_inputs/closed_holdout_gpt.json |
| 保留集 | 閉環 gemma | 0.12.0（凍結） | 67/150 | 未完成 83（API 用量上限） | exact 60/67；HS 46/46；under 3；over 4；T9 3 | reports/extractor_v2_2026-11-25_inputs/closed_holdout_gemma.json |
