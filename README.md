# Local LLM Benchmarks

依 CPU、GPU、RAM 和模型找到你的配備，點 **查看報告** 看逐輪數據與調校建議。

<!-- reports:start -->

| CPU | GPU / VRAM | RAM | Model / Quantization | Engine / Context | Report |
|---|---|---|---|---|---|
| Intel Core i5-11400 | NVIDIA RTX 3060 · 12 GB | 32 GB DDR4-3200 (4 x 8 GB) | Qwen4-35B-A3B<br>UD-IQ4_XS | strata<br>256K | [查看報告](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-27-gateway-real-use/README.md) |
| Intel Core i5-11400 | NVIDIA RTX 3060 · 12 GB | 32 GB DDR4-3200 (4 x 8 GB) | Qwen4-35B-A3B<br>UD-IQ4_XS | Strata 0.1.83<br>256K | [查看報告](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/README.md) |

<!-- reports:end -->

[所有設備與實驗](devices/README.md) · [設備變更紀錄](devices/i5-11400-rtx3060-12gb-32gb/changes.md) · [新增設備或模型](docs/devices.md)

## RTX 3060 · Qwen4 在 128K 要等多久？

**冷讀 74.33 秒，保留歷史追加約 1K 只要 1.17 秒。** 下表計時到首 token，最後一列計到可見回答。

| Benchmark | 筆數 | 關鍵結果 |
|---|---:|---|
| OMP · Cold Prefill | 18 | 8K～128K 各 3 輪，零重用。128K 中位數 **74.33 秒**。 |
| OMP · Serial Requests | 5 | 約 6K 單並發 3.67～3.77 秒，未見逐輪變慢。 |
| OMP · Suffix Edit | 12 | 8K、16K 重用 0%。128K 重用 94.33%，等 **5.59 秒**。 |
| API · Prefix Reuse | 18 | 128K 重送只重讀 4 tokens，等 **0.19 秒**。追加約 1K 為 **1.17 秒**。 |
| API · Multi-turn Growth | 8 | 每輪加 16K，後七輪各重讀 16,388 tokens。累積到 128K 等 **11.02 秒**。 |
| API · Reasoning Effort | 24 | 128K 重送，Off / Low / High **0.22 / 1.02 / 11.78 秒**。 |

除冷讀中位數外，128K 各情境只保留一筆。High 重試可能低估延遲。Off 在單題嚴格比對為 0/8，調低推理時也要驗證品質。

[85 筆 CSV](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/results/measurements.csv) · [監控資料](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/results/monitor) · [測試與重跑](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/method.md) · [離線驗證](scripts/verify.py)

## 回應慢，先查哪裡？

<details>
<summary>展開排查流程圖 · 點圖查看 OMP 實例</summary>

[![排查流程，點圖查看 OMP 實例](docs/latency.svg)](devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/diagnosis.md)

</details>

| Item | 調校提醒 |
|---|---|
| Queue | 固定 `--par 1`，記錄 Gateway 佇列。實際 OMP 曾重用 90.58% 仍等 202.97 秒。 |
| Prefix | 用 `reused / input`，先查首筆有無跨組重用。文字相似度與 VRAM 命中率都不能代替它。 |
| Thinking | OMP 19.8.6 介面 Off 可能未傳參數，請核對請求與推理 tokens。 |
| KV Cache | 基準為 `--kv int8 --kv-resident 16384`。換對話時查 RAM 與 Conversation Cache。監控有 VRAM，缺 RAM 時序。 |

**尚待驗證**　32K / 64K resident、插單因果、超過 128K 的輸入、長輸入持續 Decode 與程式設計品質。
