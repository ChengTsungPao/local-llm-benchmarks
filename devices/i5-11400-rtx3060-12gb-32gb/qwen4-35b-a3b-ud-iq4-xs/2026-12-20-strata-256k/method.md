# 測試方法與重跑

## 固定環境

Windows、RTX 3060 12 GB、約 32 GiB 系統記憶體。OMP 19.8.6 透過 OpenAI-compatible chat completions 連到本機 LLM Gateway，再由 Strata 0.1.83 Windows CUDA 13 執行 Qwen4-35B-A3B UD-IQ4_XS。

```text
model = qwen4-35b-a3b-iq4xs-256k-strata
gateway = http://127.0.0.1:8790
parallel = 1
--max-context 262144 --kv int8 --kv-resident 16384 --expert-cache auto
--conversation-cache-min-free-mib 7168
```

8K～128K 是目標輸入大小，K 以 1,024 計，實際長度取自 usage。全部測試共用同一個已載入的 256K profile。冷讀只代表前綴重用量為零，不包含從磁碟載入模型的時間。

## 六組樣本

| test | 筆數 | 如何解讀 |
|---|---:|---|
| prefill | 18 | 每個長度三次，順序為升序、降序、32/96/8/64/16/128。OMP 在開頭放置不同 UUID。[Strata 逐筆核對](results/engine-baseline.csv) |
| serial | 5 | 約 6K 連跑五筆，TTFT 3.67～3.77 秒。單並發未重現逐輪變慢，無法單獨證明舊測試變慢的原因。 |
| suffix | 12 | 每組兩筆，重複固定文字與同組 UUID，短尾句 A 改 B。原 JSON 的 cold/warm 對應 first/changed。 |
| direct | 18 | 六組各三筆。全新輸入、位元組完全相同重送、接續助理 OK 和約一千字詞。 |
| chain | 8 | 固定助理 OK，保留全部前輪訊息，每輪新增 16,384 tokens。長度與順序共同增加，只有一條序列。 |
| effort_off / low / high | 24 | 四種長度、三種模式、每組兩次。首次與重送共用相同請求，跨模式用獨立 UUID。 |

總計 85 筆。暖機、試跑和未保留的重試均未列入。除 serial 使用 OMP 預設值、effort 上限 2,048 外，其他組上限都是 8 個輸出 tokens。直接 API 的 18 筆短輸出均為推理，適合測 Prefill，不能用來衡量可見回覆或持續 Decode。

## 重跑

從 repo 根目錄執行。先確認 Gateway 已載入上述模型，沒有其他使用者，並暫停會插隊的背景推論。OMP 組另外要求 `omp` 位於 PATH，且 llm-gateway provider 已指向同一服務。腳本不會替你停止服務。先移除下列指令的 `--run` 可看預覽。

```powershell
python scripts/bench.py serial --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
python scripts/bench.py prefill --k 128 --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
python scripts/bench.py suffix --k 128 --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
python scripts/bench.py direct --k 128 --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
python scripts/bench.py chain --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
python scripts/bench.py effort --k 128 --effort low --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata --run
```

每條指令執行一組，保存在忽略版控的 `runs/<device>/model-<gateway-id>/` 目錄。serial 固定五筆，chain 固定八輪。其餘可替換 --k。若發現佇列或請求計數異常，丟棄該組。只有完整執行才寫入 complete.json。這是依舊腳本整合的重跑工具，保留相同輸入生成方式，重新產生 UUID。它記錄客戶端時間、用量和 Gateway 取樣，未自動讀取主機專屬的 Strata 日誌。歷史結果另外用引擎日誌核對。

OMP 的 128K 等效指令如下。依 8/16/32/64/96/128K 順序使用 44017、88399、177780、356555、535587、714424 bytes。

```powershell
$model = 'llm-gateway/qwen4-35b-a3b-iq4xs-256k-strata'
omp bench $model --profile prefill --runs 1 --par 1 --max-tokens 8 --prefill-bytes 714424 --json
omp bench $model --cache --cache-pairs 1 --cache-concurrency 1 --max-tokens 8 --cache-prefix-bytes 714424 --json
```

直接 API 使用 POST /v1/chat/completions、temperature 0、stream true、stream_options.include_usage true。effort 首次請求以隨機識別碼隔離快取，題目與填充字詞見 [bench.py](../../../../scripts/bench.py)。正解推導為排隊 17−4=13 秒，首字 13+3=16 秒，完成 16+120/60=18 秒。評分去除空格及首尾空白後比對整段回答。

## 欄位與稽核

- input_tokens = reused_tokens + read_tokens。用 reused_tokens / input_tokens 算前綴重用率。有些 OMP usage.inputTokens 只計未命中部分，統一採用 result.inputTokens 作分母。
- prefill_ms 取自 Strata。ttft_s 包含傳輸和排隊，第一個 token 可以是推理。visible_s 只計到首個非空白回答文字。total_s 計到串流結束。空白欄位不可補成零。
- 原始 direct 和 chain JSON 的 total 是輸入 tokens，effort JSON 的 total 是秒。跨組分析優先使用 [統一表格](results/measurements.csv)。
- [監控 CSV](results/monitor) 使用相對秒數、相對請求數和檔案內的臨時序號。沒取樣到的短請求沒有序號。第一輪只涵蓋部分時間。後兩輪共 529 次取樣，未見外部排隊。輪詢不能排除所有短暫干擾。
- 只有 effort 組確認兩個 Memory Hub 容器都已停止。偵測到 31 筆請求，保留 24 筆。原執行器要求每筆請求只對應一筆引擎紀錄，High 用完 1,536 推理預算時可能觸發第二段，造成整對重試。整合版會保留 Gateway 回傳，請另外標記這些樣本。
- [離線驗證器](../../../../scripts/verify.py) 讀取 44 份 JSON 和已擷取的引擎數據，驗證總數、重用量、重送雜湊及主要計時欄位。以正常模式執行 Python，避免 -O 關掉斷言。只有有意更新基準時才使用 --write。
