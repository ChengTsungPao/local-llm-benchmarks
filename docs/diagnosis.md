# 實際 OMP 工作階段的延遲診斷

以下取自同一台機器的日常使用，**不計入 85 筆合成測試**。只保留衍生數值。原始對話、推理內容、工具輸入、工作 ID 和容器日誌都留在本機。

| 輸入 tokens | 重用率 | 引擎 Prefill | OMP 首 token | 其他首字開銷 | 說明 |
|---:|---:|---:|---:|---:|---|
| 116,288 | 0% | 67.42s | 98.89s | 約 31.47s | 前一筆為短背景工作 |
| 124,841 | 0% | 72.38s | 98.14s | 約 25.76s | 再次完整重讀 |
| 129,035 | 90.58% | 8.62s | 202.97s | 約 194.35s | Gateway 觀察到長時間排隊 |
| 140,801 | 99.99% | 0.38s | 0.55s | 約 0.17s | 完整請求 79.92s，4,538 個輸出中有 4,173 個推理 tokens |

## 排查順序

1. 查 Gateway 的 GET /api/status。running.waiting_s 可能包含執行時間，用 waiting_s 減 running_s 估算先前排隊。OMP TTFT 減 Prefill 還包含傳輸與其他處理時間。
2. 比對 OMP session 的 completedAt、usage.input、cacheRead、output 和 Strata 的 prompt / reused / read / generated。無法匹配的推論保留為未知來源。取消請求、旁支 /btw 或漏記都可能造成缺口。
3. 查 GET /v1/jobs 和提交端日誌。本次四筆 normal 非同步工作 ID 均與 Memory Core 提交紀錄吻合。兩次重讀早於 /btw 啟動。時間順序支持干擾假說，沒有做完整因果對照。
4. 查 Strata 啟動訊息。可用 RAM 不足時，本次引擎停用了暫存其他對話的 Conversation Cache。活躍前綴仍可重用。idle_only 只能避開忙碌時間，工具執行空檔仍可能切走對話。
5. 若 TTFT 小但可見回答慢，檢查 usage.reasoningTokens 和工具回合。OMP 19.8.6 在這份 provider 設定下，即使介面 Off，模擬端點仍未收到明確的停止推理參數。Gateway Chat 的關閉開關會送 think=false。直接 API 測試使用 reasoning_effort=off，8 筆均回報 0 推理 tokens。不同版本或設定要重新驗證。

## 下一個可驗證的問題

用同一段 A 歷史做 A → A+1K 和 A → 不相關 B → A+1K 配對實驗，交錯順序並重複。分別記錄返回 A 時的 reused、Prefill、TTFT、首個可見回答及佇列時間。固定 KV resident，再另做 16K 與 32K 的對照，避免把換對話、顯存命中和輪次順序混為一談。
