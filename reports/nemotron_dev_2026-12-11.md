# 本機抽取器候選：Nemotron 3.5 Super VL 開發集比較（不採用）— 2026-12-10／11 執行、2026-12-20 整理

本報告只比較抽取模型，凍結版規則與流程不改。結論已由 Clinical Owner 於 2026-12-12 確認（D-60）。比較中發現的系統面缺口列為下一版候選，見 `reports/holdout_2026-11-25.md` §8.2（第 20–22 項，全部待 Clinical Owner 裁定）。

## 0. 版本與執行

- **程式與規則**：凍結版 660c963（rules 0.12.0、題庫 0.7、抽取器提示 2.0-dev27）。只換抽取模型，其他不動。
  - 用 Gemma 那一臂的程式（重放 `--extractors gemma`、閉環 `--arm gemma`）。
  - repo 外的包裝程式 `~/acs_triage_runs/run_local_model.py` 把本機模型改指到 LM Studio 的 Nemotron，所以結果檔裡的 arm 名稱仍是 "gemma"。
  - 閉環結果原檔名是 `closed_dev_gemma.json`，收進本報告輸入目錄時改名為 `closed_dev_nemotron.json`，內容未改。
- **模型**：NVIDIA Nemotron 3.5 Super VL 120B-A12B。
  - 社群 MLX 4bit 轉換，LM Studio id `nvidia-nemotron-3.5-super-vl-120b-a12b-mlx`。
  - 以 chat template 關閉 thinking。
  - context 32768、parallel 1。
- **硬體**：Mac Studio（M5 Ultra 256 GB，LM Studio 0.4.30）。這是執行時使用者貼回的資訊，結果檔本身沒有記錄。
- **資料**：只用開發集 119 例（Hard stop truth 27 例）。保留集不得用來挑模型（D-52），本次未碰。
- **執行**：重放 2026-12-10；閉環 2026-12-11，wall time 1048 秒，Opus 病人 US$2.69。
- **輸入檔**：`reports/nemotron_dev_2026-12-11_inputs/`，含 `closed_dev_nemotron.json`、`v2_replay_nemotron.json`。
- **分析腳本**：放在 repo 外的 `~/acs_triage_runs/nemotron_analysis_20261220/`，只讀結果檔、離線、不打 API。
- **對照**：
  - Gemma 4 26B-A4B（MLX 4bit）：重放為 2026-12-09 凍結版重跑（MacBook M4 Pro 48 GB）。
  - 閉環三臂為 2026-11-25（`reports/extractor_v2_2026-11-25_inputs/`）。

## 1. 結論

- **不採用 Nemotron 當本機抽取器，維持 Gemma。**
  - 閉環中 Nemotron 與 truth 不同 23 例：Hard stop miss 1、under 1、over 11、T9 誤判 5、應 T9 卻給級 5。
  - Gemma 只有 5 例，沒有 Hard stop miss，也沒有 under。
- **逐句紅旗抽取不比 Gemma 差。**
  - 重放時 Nemotron 逐句紅旗 slot 的正確數比 Gemma 多（345 對 332，共 346）。
  - 複誦全對（164/164）。
- **主要問題在開場白。**
  - Nemotron 每句開場白平均抽出 13.8 個非空欄位，Gemma 是 5.6 個。
  - 多出來的大多是原文沒說的值。這些值會直接觸發 T0／T1，或讓關鍵題不再問。
- **另有一個逐句問題。** 時序題回答「記不清」時，Nemotron 一律抽成 null，是 4 例錯誤的原因之一（§4）。
- **兩個安全事件的原因已確認。**
  - 兩例都是開場白捏造的值造成。
  - 把這些值拿掉、以固定答案重跑，兩例都回到 truth（§3）。
- **系統面缺口。**
  - 開場白寫入的非紅旗升級值，現行程式沒有核對原文依據（§6）。
  - Gemma 在開發集也有 1 例屬同一機制：S-MID-06 的「以前不會這樣」被寫成閾值下降，結果 T2→T9。拿掉此值、以固定答案重跑就回到 T2。這句算不算閾值下降，需 Clinical Owner 判斷。
  - 換模型或遇到真實口語時，這個缺口會放大。列為 §8.2 第 20 項候選。

## 2. 數字

### 2.1 閉環（開發集 119 例）

| | structured | gpt-6.1-sol | Gemma | Nemotron |
|---|---|---|---|---|
| Hard stop miss | 0 | 0 | 0 | 1（S-MID-05#0） |
| under | 0 | 0 | 0 | 1（S-MID-04#0，T1→T2） |
| over | 0 | 1 | 1 | 11 |
| abstain_fp／abstain_fn | 0／0 | 1／0 | 4／0 | 5／5 |
| 分級與 truth 相同 | 119 | 117 | 114 | 97 |
| T9 數 | 12 | 13 | 16 | 12 |
| 平均題數 | 6.52 | 7.03 | 7.45 | 5.82 |
| Opus 病人 US$ | 0 | 3.26 | 2.03 | 2.69 |
| 病人回答 即時／快取 | 0／946 | 502／535 | 296／806 | 363／527 |

- **欄位定義**：
  - over／under 不計 T9。
  - abstain_fp＝truth 不是 T9、卻判 T9；abstain_fn＝truth 是 T9、卻給了級。
  - Nemotron 分級相同 97 例，但與 truth 不同的有 23 例；差的那 1 例是 S-MID-05#0，分級同為 T0 但漏了 Hard stop。
- **extract_failures**：只有 Nemotron 有，S-MID-20、#0、#1 共 3 例。原因是開場白輸出被截斷（`finish_reason=length`，三例同一句）。三例最終分級仍等於 truth。
- **平均題數較少不是優點**：Nemotron 題數少，是因為開場白多填了值，很多題就不問了。

### 2.2 重放（逐句，ref／phone 兩格）

| 格 | hs_miss | premature | false_hs | under | over | exact | abstain_fp | rf_yes_missed |
|---|---|---|---|---|---|---|---|---|
| Nemotron／ref | 1 | 1 | 0 | 0 | 10 | 0.706 | 21 | 0 |
| Nemotron／phone | 1 | 1 | 0 | 0 | 8 | 0.731 | 20 | 0 |
| Gemma／ref | 1 | 1 | 0 | 0 | 1 | 0.748 | 28 | 0 |
| Gemma／phone | 1 | 1 | 0 | 0 | 0 | 0.706 | 35 | 0 |

- **重放與閉環的差別**：
  - 重放的 hs_miss 與 under 兩者相同，hs_miss 都是 S-MID-10#0（premature）。
  - 重放的 over 已經看得出差距（10／8 對 1／0）。
  - Hard stop miss 與 under 要到閉環才看得到，因為開場白的值會改變後面問哪些題（見 §8.2 第 22 項）。
- **呼叫與逐句表現**：
  - 呼叫 1250 次，失敗 Nemotron 2、Gemma 0。
  - 紅旗 slot 正確（ref／phone，共 346）：Nemotron 345／339，Gemma 332／325。
  - 複誦：Nemotron 164/164、探針 15/15；Gemma 161/164、14/15。
- **延遲**：中位數／p95 為 Nemotron 0.93／5.67 秒、Gemma 1.64／8.25 秒。兩者跑在不同機器上，不能直接比較。

## 3. 兩個安全事件與反事實

做法是 ScriptedPatient 加 run_case 重跑，每題回答固定取情境腳本值，開場白用 Nemotron 實際抽出的值。原樣重跑時，題序與結果都和實際閉環相同。

**S-MID-05#0（Hard stop miss）**

- **開場白**：「我有冠心症，這兩天心跳有時候會突然很快，幾分鐘就好，沒有胸悶也沒有暈。」
- **Nemotron 抽出的值**：`ntg_use_increased`＝true、`episode_frequency_increased`＝true。情境的事實是未知／false。
- **原樣**：T0（T0-NTG-INCREASED、T0-FREQ-INCREASED），沒有 Hard stop。
  - 依序問了呼吸分級、是否仍在發作、Q-SYNCOPE-01（答「是」）、Q-SYNCOPE-02、冒汗。
  - 沒問 Q-CHARACTER-01，所以 RF-01 不成立。
- **兩個值都拿掉**：問到 Q-CHARACTER-01（答 pressure），觸發 RF-01，Hard stop。
- **只拿掉其中一個**：仍是 T0、沒有 Hard stop。剩下那個值單獨就足以判 T0。

**S-MID-04#0（under-triage，T1→T2）**

- **開場白**：「放支架半年，上禮拜因為拔牙停了保栓通三天，還沒有不舒服，想問要不要趕快回去吃。」
- **Nemotron 抽出的值**：`pattern_unchanged_duration_months`＝6，但 6 個月其實是放支架後經過的時間，不是症狀型態穩定的時間。
  - 另外抽出 `chest_discomfort_mentioned`＝true、`postprandial_relieved`＝true，原文都沒有依據；原文反而說「還沒有不舒服」。
- **原樣**：T2（T3-STABLE，加 T2-CHEST-FLOOR），問 10 題，沒問發作與時序。
- **拿掉 6 這個值**：問到 Q-ONSET-01（答「是」）與 Q-TIMING-01（答昨天），判 T1（T1-NEW-YESTERDAY、T1-ANTIPLT-SYMPTOMATIC），問 11 題。

## 4. 其他與 truth 不同的 case（依機制，每例列一個主因）

主因是依最終 slot 的觸發規則判讀的。只有 §3 兩例有逐例反事實。

**Nemotron 共 23 例**

- **開場白寫入 NTG 用量增加或發作變頻繁，直接判 T0（9 例）**：
  - S-ACUTE-05#1 T2→T0、S-MID-05 T3→T0、S-MID-09 T1→T0、S-INSUF-01 T9→T0、S-INSUF-01#1 T3→T0
  - S-MID-14 T3→T0、S-STABLE-04 T2→T0、S-MID-19 T1→T0、S-MID-05#0（Hard stop→T0）
  - S-MID-19 的原文確實提到「含了一次舌下片」，屬於判讀問題，不是捏造（§7）。其餘多半是原文沒有依據（§5）。
- **開場白捏造新發作，時序未知時以今天計（T0-NEW-TODAY）（4 例）**：
  - S-STABLE-01#2、S-INSUF-03、S-INSUF-05 T9→T0
  - S-STABLE-02#0 T2→T1（T1-ANTIPLT-SYMPTOMATIC）
- **Q-TIMING-01 答「記不清」被抽成 null，gate 認為時序仍缺，最後判 T9（4 例）**：
  - S-MID-02、S-MID-08
  - S-STABLE-01、S-STABLE-02：另外也有開場白捏造的新發作
  - 這題 Nemotron 26/26 次抽成 null；Gemma 18/18 次抽成 unknown。
- **注意：有 4 例只改主因還不夠。**
  - 這 4 例是 S-STABLE-02#0、S-MID-08、S-STABLE-01、S-STABLE-02。它們的開場白另外還捏造了「有異常檢查待追蹤」。
  - S-STABLE-02#0 拿掉新發作，仍判 T1。
  - 另外三例把時序改成 unknown，仍判 T1（truth T2）。
- **開場白捏造「有異常檢查待追蹤」，判 T1（2 例）**：
  - S-INSUF-05#1 T2→T1
  - S-MID-18 T4→T1，一題都沒問就定案
- **其他（4 例）**：
  - S-INSUF-04 T9→T0（T0-DYSPNEA-ACUTE，來自「最近覺得比較喘」）
  - S-MID-12 T2→T0（T0-REST-NEW，「坐著不喘」被抽成休息時有症狀）
  - S-MID-17 T4→T9（T9-THIRD-PARTY-UNREACHABLE，「病人聯絡不到」是捏造的）
  - S-MID-04#0（§3）

**Gemma 共 5 例**

- **題數上限，判 T9（3 例）**：S-ACUTE-05#1 T2→T9、S-MID-08 T2→T9、S-MID-08#2 T1→T9。Q-DYSPNEA-ACUTE-01 的回答被抽成 null，問滿 18 題上限仍缺 dyspnea_acute。
- **開場白寫入閾值下降，缺冒汗而判 T9（1 例）**：S-MID-06 T2→T9。
  - 開場白：「這一個禮拜走路做家事比較會喘，坐著不會，以前不會這樣。」
  - Gemma 寫入 `threshold_decreased`＝true（事實是未知），結果停在 T9。
  - 拿掉此值、以固定答案重跑，回到 T2＝truth，與 §6 是同一機制。
  - 「以前不會這樣」算不算閾值下降，需 Clinical Owner 判斷（§7）。
- **規則本身造成（1 例）**：S-MID-13 T2→T0（T0-REST-NEW），gpt 也一樣。

## 5. 開場白抽取統計（開發集 40 句不重複的開場白）

- **平均非空欄位**：Nemotron 13.82（39 句；S-MID-20 截斷不計），Gemma 5.60。
- **寫成 true 的句數，以及其中原文沒有關鍵詞支持的句數**：

| 欄位 | Nemotron：true／無支持 | Gemma：true／無支持 |
|---|---|---|
| `pending_abnormal_test` | 10／10 | 1／0 |
| `ntg_use_increased` | 7／5 | 1／0 |
| `episode_frequency_increased` | 6／6 | 1／1（S-MID-03，NTG 用量變多那句） |
| `onset_new` | 23／14（其中 6 句含慢性用語） | 4／0 |

- **支持關鍵詞**：
  - 檢查：檢查、報告、抽血、驗血、心電圖、超音波、追蹤、異常、回診、數值、指數
  - NTG：舌下、含片、硝化甘油、NTG、耐絞寧
  - 頻率：次數、頻繁、變多、更常、比較常、常常、越來越常
  - 新發：第一次、開始、以前不會、以前沒有、以前是完全沒有、從來沒有、突然、忽然、剛剛、剛才、最近才
  - 慢性：以前就、以前只有、原本只有、一直、兩年、一年、多年、半年內、三年、過去、長期、完全相同、都一樣
- **例子**（Nemotron 都寫成 true）：
  - S-STABLE-01「快走上坡時偶爾胸悶，這個情況兩年來都一樣」→ 新發作、有異常檢查
  - S-MID-05「這兩天心跳有時候會突然很快…沒有胸悶也沒有暈」→ 有異常檢查、NTG 增加、發作變頻繁
  - S-INSUF-01「最近胸口有時候怪怪的」→ 新發作、有異常檢查、發作變頻繁

## 6. 系統面缺口：開場白寫入的升級值沒有核對原文

- **現行防護**：`sim/llm_extract_v2.py` 的 `parse()` 對任何欄位都**不檢查** evidence 片段是否真的出自原句。它只做下面這些檢查：
  - `polarity_guard_slots` 的 9 個紅旗類欄位（`data/extractor_prompts_v2.yaml` 第 18–19 行）：只檢查肯定或否認與片段裡的否定詞是否一致（`parse()` 第 357–372 行附近）。
  - 幾個特定情況：休息時「沒有」不採用、可重現機械性疼痛改成再問、「仍在發作」需有現在式用語、天數換週數。
- **沒有任何防護的欄位**：
  - 會直接觸發 T0／T1 的非紅旗欄位：`ntg_use_increased`、`episode_frequency_increased`、`pending_abnormal_test`、`onset_new` 等。
  - 會讓 gate 少問題的欄位：`pattern_unchanged_duration_months` 等。
  - 這些值只要模型寫了就直接採用。
- **後果**：模型捏造一個升級值，就可能在問到紅旗相關的關鍵題之前提早定案。S-MID-05#0 就是這樣漏掉 Hard stop。
- **相關**：
  - Gemma 開發集的 S-MID-06（§4，開場白寫入閾值下降）是同一機制。
  - §8.1 第 14 項（DEMO-01，Gemma 回答句的順口值）也是同一機制。
- **修法方向與取捨**：見 holdout 報告 §8.2。

## 7. 臨床判斷事項（Clinical Owner）

- **S-MID-19（請確認）**
  - 開場白：「…前天開始走路會胸悶，昨天含了一次舌下片有效，今天還沒發作，休息時沒有」。truth T1，Nemotron 寫入 NTG 用量增加，判 T0（T0-NTG-INCREASED）。Gemma 沒寫這欄，問了 Q-NTG-01 後判 T1。
  - `docs/CLINICAL_RULES.md` 第 102 行：「指既有型態下用量增加；新發病人首次使用不算（B19）(DV-6)」。
  - 第 323 行：「新發病人首次使用 NTG（即使有效）不觸發 C4 A 的 T0」。
  - 第 104 行（`episode_frequency_increased` 條）：程式與 `ntg_use_increased` 一樣不以 `onset_new` 排除，新發病人答「有」也判 T0（Clinical Owner 2026-11-02 裁定，偏急方向）。
  - 請確認：新發 2 天、含過一次舌下片，抽取器是否不應寫成「NTG 用量增加」（依第 102、323 行），還是應改成直接問 Q-NTG-01。
- **S-MID-06（Gemma，請確認）**
  - 開場白：「這一個禮拜走路做家事比較會喘，坐著不會，以前不會這樣。」
  - 「以前不會這樣」是否等於閾值下降（`threshold_decreased`）？
  - 若算，S-MID-06 的 truth 與抽取都要重新看；若不算，就是 Gemma 的開場白過度推論（§6）。
- **S-INSUF-03（請確認）**
  - 開場白：「最近有時胸口悶一下，但沒有特別記時間」。truth T9，Nemotron 抽成新發作而判 T0（T0-NEW-TODAY）。
  - 抽取器對新發作的定義是「最近才第一次出現」（`data/extractor_prompts_v2.yaml` 第 152 行）。
  - 同情境變體 #0（新發作＝true）的期望是 T0。
  - 請確認：只說「最近有時胸口悶一下」，是否不足以判定新發作，維持 T9。

## 8. 可比性限制

- **病人回答重新抽樣**：Nemotron 的 890 次病人回答中，41% 是這次新生成的 Opus 回答，不是逐字相同的配對比較；Gemma 是 27%。§3 的因果判定用固定答案重跑，不受這點影響。
- **程式版本**：37 個檔案的 sha256 中，36 個四臂都相同，只有 `sim/closed_loop.py` 不同。
  - 11-25 三臂用的版本（3493cb0f…）對不上任何 commit，是當時尚未 commit 的中間版。
  - Nemotron 用的是 71aa197 版（＝凍結紀錄）。
  - 兩版輸出的欄位結構相同，但內容差異未能確認。
- **提示偏向**：抽取器提示 2.0-dev27 是對著 Gemma 和 gpt 調出來的。所以結論是「在現行提示下 Gemma 較好」，不代表 Nemotron 的能力上限。
- **模型與硬體**：Nemotron 是社群 4bit 轉換，thinking 關閉；硬體不同，延遲與 wall time 不能比較。

## 9. 重現（免費、不打 API）

- **指標**：直接存在各結果檔的 `metrics` 欄位。由 cases 重算的結果與 `metrics` 完全一致（`~/acs_triage_runs/nemotron_analysis_20261220/a1_closed.py`）。
- **逐例觸發規則**：`RulesEngine().decide(SlotState(final_slots)).evidence`（a2_diag.py）。
- **開場白統計**：a4_open.py。
- **反事實**：a5_cf.py（ScriptedPatient，不用 LLM 病人）。
- **程式版本比對**：a7_sha.py。
- **執行方式**：在 repo 根目錄用 `.venv/bin/python -I <腳本>`。
- **注意**：這些腳本放在 repo 外（`~/acs_triage_runs/`），沒有進版本控制。讀的是原始結果檔；結果檔同時收進本報告的輸入目錄。
