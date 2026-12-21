# Local LLM Benchmarks

**Qwen4-35B-A3B UD-IQ4_XS · RTX 3060 12 GB · Strata 0.1.83 · OMP 19.8.6**

[顯卡索引](docs/results.md) · [RTX 3060 詳細分析](docs/results/rtx-3060-12gb.md) · [環境與重跑](docs/method.md) · [OMP 慢回應案例](docs/diagnosis.md) · [85 筆 CSV](results/measurements.csv)

## 128K 等多久？

| 場景 | 等到什麼 | 秒 |
|---|---|---:|
| OMP 冷讀，3 輪中位數 | 首 token | **74.33** |
| OMP 只改尾句，重用 94.33% | 首 token | **5.59** |
| API 保留 128K 再加約 1K | 首 token | **1.17** |
| API 原樣重送 | 首 token | **0.19** |
| API 原樣重送，Off / Low / High | 首個可見回答 | **0.22 / 1.02 / 11.78** |

首 token 可能是推理。除冷讀外，各條件僅一筆保留值。High 重試可能讓結果偏快。

## 回應慢，先查哪裡？

```mermaid
flowchart TD
    A["OMP 回應慢"] --> B{"Gateway 有排隊？"}
    B -->|有| C["比對背景工作與 /btw 時間，再單獨重測"]
    B -->|無| D{"首 token 慢？"}
    D -->|是| E{"Strata 重讀量大？"}
    E -->|是| F["比對 prefix、歷史截斷與插單"]
    E -->|否| G["拆開引擎 Prefill、傳輸與客戶端耗時"]
    D -->|否| H{"首個可見回答慢？"}
    H -->|是| I["核對 reasoning_effort 與推理 tokens"]
    H -->|否| J["查輸出長度、Decode 速度與工具回合"]
```

## 測了哪些項目？

| 測試 | 輸入與變因 | 筆數 | 觀察 |
|---|---|---:|---|
| OMP prefill | 8K～128K，6 種長度 × 3 輪 | 18 | 全部重用 0 tokens |
| OMP serial | 約 6K，單並發連跑 | 5 | 首 token 3.67～3.77 秒，未見逐輪變慢 |
| OMP suffix | 6 種長度，尾句 A → B | 12 | 8K、16K 重用 0%，128K 達 94.33% |
| API direct | 新輸入 → 重送 → 加約 1K | 18 | 原樣重送每次只重讀 4 tokens |
| API chain | 每輪加 16K，累積至 128K | 8 | 後 7 輪各重讀 16,388 tokens |
| API effort | 4 種長度 × 3 種推理設定 × 2 次 | 24 | Off 無推理 tokens，單題嚴格比對 0/8 |

[監控資料](results/monitor) 含 Gateway 請求數、佇列與 VRAM，未收錄 RAM 時序。[日常 OMP 案例](docs/diagnosis.md) 另計。

## 調校時要控制什麼？

| 項目 | 基準與注意事項 |
|---|---|
| 並發與排隊 | 固定 `--par 1`，同步記錄 Gateway 佇列。重用 90.58% 仍曾等 202.97 秒才收到首 token。 |
| Prefix | 用 `reused / input`。先查首筆是否跨組重用，文字相同比例不能代替實測重用率。 |
| Thinking | 核對實際請求與推理 tokens。OMP 介面 Off 可能未傳參數。比較可見延遲時也要驗證任務品質。 |
| KV 與記憶體 | 固定 `--kv int8 --kv-resident 16384`。前綴重用率不代表 VRAM 命中率。換對話時查 RAM 和 Conversation Cache 狀態。 |
| 尚待驗證 | 32K / 64K resident、插單因果、超過 128K 的輸入、持續 Decode 與程式設計品質。 |

[離線驗證](scripts/verify.py) 用 `python scripts/verify.py`。實跑會占用 GPU 並可能取代對話快取，請先看[重跑步驟](docs/method.md)。
