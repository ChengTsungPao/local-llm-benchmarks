# Local LLM Benchmarks

[設備與模型索引](devices/README.md) · [新增設備或模型](docs/devices.md)

每組 CPU、GPU、VRAM 與系統 RAM 獨立建檔。每台設備依模型與量化版本分組，各自保留不同日期、引擎和設定的實驗。

## 基準設備 · i5-11400 / RTX 3060 12 GB / 32 GB DDR4

**Qwen4-35B-A3B UD-IQ4_XS · Strata 0.1.83 · OMP 19.8.6 · Context 256K**

[完整分析](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/README.md) · [環境與重跑](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/method.md) · [OMP 慢回應案例](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/diagnosis.md) · [85 筆 CSV](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/results/measurements.csv)

### 128K 等多久？

| Scenario | 等到什麼 | 秒 |
|---|---|---:|
| OMP · Cold Prefill (3-run median) | 首 token | **74.33** |
| OMP · Suffix Edit (94.33% reuse) | 首 token | **5.59** |
| API · Append ~1K to 128K | 首 token | **1.17** |
| API · Replay | 首 token | **0.19** |
| API · Replay (Off / Low / High) | 首個可見回答 | **0.22 / 1.02 / 11.78** |

首 token 可能是推理。除冷讀外，各條件僅一筆保留值。High 重試可能讓結果偏快。

### 回應慢，先查哪裡？

[![依序檢查 Gateway 排隊、首 token、可見回答與生成耗時，點圖查看實例](docs/latency.svg)](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/diagnosis.md)

### 測了哪些項目？

| Benchmark | 輸入與變因 | 筆數 | 觀察 |
|---|---|---:|---|
| OMP · Cold Prefill | 8K～128K，6 種長度 × 3 輪 | 18 | 全部重用 0 tokens |
| OMP · Serial Requests | 約 6K，單並發連跑 | 5 | 首 token 3.67～3.77 秒，未見逐輪變慢 |
| OMP · Suffix Edit | 6 種長度，尾句 A → B | 12 | 8K、16K 重用 0%，128K 達 94.33% |
| API · Prefix Reuse | 新輸入 → 重送 → 加約 1K | 18 | 原樣重送每次只重讀 4 tokens |
| API · Multi-turn Growth | 每輪加 16K，累積至 128K | 8 | 後 7 輪各重讀 16,388 tokens |
| API · Reasoning Effort | 4 種長度 × 3 種推理設定 × 2 次 | 24 | Off 無推理 tokens，單題嚴格比對 0/8 |

[監控資料](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/results/monitor) 含 Gateway 請求數、佇列與 VRAM，未收錄 RAM 時序。[日常 OMP 案例](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/diagnosis.md) 另計。

### 調校時要控制什麼？

| Item | 基準與注意事項 |
|---|---|
| Concurrency & Queueing | 固定 `--par 1`，同步記錄 Gateway 佇列。重用 90.58% 仍曾等 202.97 秒才收到首 token。 |
| Prefix Reuse | 用 `reused / input`。先查首筆是否跨組重用，文字相同比例不能代替實測重用率。 |
| Thinking | 核對實際請求與推理 tokens。OMP 介面 Off 可能未傳參數。比較可見延遲時也要驗證任務品質。 |
| KV Cache & Memory | 固定 `--kv int8 --kv-resident 16384`。前綴重用率不代表 VRAM 命中率。換對話時查 RAM 和 Conversation Cache 狀態。 |
| Open Questions | 32K / 64K resident、插單因果、超過 128K 的輸入、持續 Decode 與程式設計品質。 |

[離線驗證](scripts/verify.py) 用 `python scripts/verify.py`。實跑會占用 GPU 並可能取代對話快取，請先看[重跑步驟](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/method.md)。
