"""STT 評估流程 A 段（Cohere Transcribe 2 版）：合成音檔 → Cohere Transcribe 2 轉寫 → 原始結果 JSON。

與 `sim/stt_synth_asr.py`（凍結，Whisper）並行：合成、轉繁、正規化直接 import 重用，只換轉寫那一步。
輸出 JSON 結構同 stt_synth_asr.py，`python -m sim.stt_eval score --asr <json>` 可直接計分。
Cohere 沒有 initial prompt、也沒有信心分數／字機率：`segments`、`words` 一律 null（計分時信心校準節標「不適用」），
因此只支援 clean、phone（phone_prompt 跳過）。

在 Cohere 環境執行（不 import acs_triage）：

    <cohere-env>/.venv/bin/python -P sim/stt_cohere_asr.py --utterances reports/stt_utterances_2026-10-22.json \\
        --model-dir <cohere-model-dir> --audio-dir <scratch>/audio --out <scratch>/stt_cohere_results.json [--limit 5]

模型目錄：`--model-dir`，或環境變數 ACS_COHERE_MODEL_DIR（CohereLabs/cohere-transcribe-2.0，revision 見 MODEL_REVISION）。

全程離線（HF_HUB_OFFLINE=1、local_files_only），CPU float32；音檔不得進 repo。
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sim.stt_synth_asr import check_voices, ensure_synth_audio, normalize, save, to_tw, voice_for  # noqa: E402

MODEL_REVISION = "9a3e4a35285e4d7a390bd632bc6a90c871fc7531"
CONDITIONS = {"clean": "clean", "phone": "phone"}      # 條件 → 音檔種類；phone_prompt 需要 initial prompt，Cohere 不支援
SAVE_EVERY = 25
THREADS = 8


def load_model(model_dir: Path):
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

    torch.set_num_threads(THREADS)
    torch.manual_seed(0)
    processor = AutoProcessor.from_pretrained(model_dir, local_files_only=True)
    model = AutoModelForSpeechSeq2Seq.from_pretrained(model_dir, local_files_only=True, use_safetensors=True,
                                                      dtype=torch.float32).eval()
    return processor, model


def transcribe(audio: Path, processor, model, language: str) -> tuple[str, float]:
    import soundfile as sf
    import torch

    samples, rate = sf.read(audio, dtype="float32", always_2d=True)
    assert rate == 16000, f"{audio} 取樣率 {rate}，預期 16000"
    wav = samples.mean(axis=1)
    with torch.inference_mode():
        inputs = processor.apply_transcription_request(wav, language=language, transcript_mode="verbatim").to(model.device, dtype=model.dtype)
        tokens = model.generate(**inputs)
        text = processor.decode(tokens, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0]
    return text.strip(), round(len(wav) / 16000, 3)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--utterances", required=True)
    ap.add_argument("--model-dir", default=os.environ.get("ACS_COHERE_MODEL_DIR"),
                    help="Cohere Transcribe 2 本機模型目錄；預設讀環境變數 ACS_COHERE_MODEL_DIR")
    ap.add_argument("--audio-dir", required=True, help="音檔目錄（scratch，不得在 repo 內）")
    ap.add_argument("--out", required=True, help="原始結果 JSON（可續跑）")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--conditions", help="逗號分隔，預設 clean,phone")
    ap.add_argument("--limit", type=int, help="只處理清單前 N 句（冒煙測試）")
    args = ap.parse_args()
    if not args.model_dir:
        sys.exit("請用 --model-dir 或環境變數 ACS_COHERE_MODEL_DIR 指定模型目錄")

    audio_dir, out = Path(args.audio_dir).resolve(), Path(args.out).resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if repo_root in audio_dir.parents or audio_dir == repo_root:
        sys.exit("--audio-dir 不得在 repo 內")
    conds = args.conditions.split(",") if args.conditions else list(CONDITIONS)
    for c in conds:
        if c not in CONDITIONS:
            sys.exit(f"不支援條件 {c}；可用：{sorted(CONDITIONS)}（phone_prompt 需要 initial prompt，Cohere 不支援）")

    utts = json.loads(Path(args.utterances).read_text(encoding="utf-8"))
    if args.limit:
        utts = utts[: args.limit]
    check_voices()
    from opencc import OpenCC
    t2s, s2twp = OpenCC("t2s"), OpenCC("s2twp")
    processor, model = load_model(Path(args.model_dir))

    audio_dir.mkdir(parents=True, exist_ok=True)
    model_name = f"CohereLabs/cohere-transcribe-2.0@{MODEL_REVISION}"
    if out.exists():
        doc = json.loads(out.read_text(encoding="utf-8"))
        if doc["meta"]["model"] != model_name or doc["meta"]["language"] != args.language:
            sys.exit(f"{out} 是用 {doc['meta']['model']}／{doc['meta']['language']} 跑的；換設定請用新的 --out")
    else:
        doc = {"meta": {"model": model_name, "model_revision": MODEL_REVISION, "language": args.language,
                        "transcript_mode": "verbatim", "device": str(model.device), "dtype": str(model.dtype), "threads": THREADS,
                        "prompt": None, "temperature": None, "word_timestamps": False,
                        "skipped_conditions": {"phone_prompt": "Cohere 不支援 initial prompt"},
                        "null_fields": {"segments": "Cohere 無 segment 信心", "words": "Cohere 無字機率；avg_logprob／no_speech_prob／compression_ratio 同為 null"},
                        "source": "say+ffmpeg", "sessions": []},
               "results": []}
    results = doc["results"]
    done = {(r["id"], r["condition"]) for r in results}
    session = {"started": datetime.now().isoformat(timespec="seconds"), "conditions": conds, "n_new": 0, "wall_s": 0.0}
    doc["meta"]["sessions"].append(session)
    t_session = time.time()

    def flush() -> None:
        session["wall_s"] = round(time.time() - t_session, 1)
        save(out, doc)

    def _term(*_: object) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _term)
    try:
        for pos, u in enumerate(utts):
            todo = [c for c in conds if (u["id"], c) not in done]
            if not todo:
                continue
            voice = voice_for(u["id"], pos)
            paths = ensure_synth_audio(audio_dir, u["id"], u["text"], voice)
            ref_norm = normalize(u["text"], t2s)
            for c in todo:
                t0 = time.time()
                text, dur = transcribe(paths[CONDITIONS[c]], processor, model, args.language)
                elapsed = round(time.time() - t0, 3)
                results.append({
                    "id": u["id"], "voice": voice, "condition": c, "ref": u["text"], "hyp": text,
                    "hyp_tw": to_tw(text, s2twp), "ref_norm": ref_norm, "hyp_norm": normalize(text, t2s),
                    "segments": None, "words": None, "audio_s": dur, "elapsed_s": elapsed,
                })
                session["n_new"] += 1
                if session["n_new"] % SAVE_EVERY == 0:
                    flush()
                    print(f"[{len(results)}] {u['id']} {c} {elapsed}s", flush=True)
    finally:
        flush()
    print(f"完成：結果 {len(results)} 筆（本次新增 {session['n_new']}／目標 {len(utts) * len(conds)}），本次耗時 {session['wall_s']}s -> {out}")


if __name__ == "__main__":
    main()
