# 新增設備、模型與實驗

[設備與模型索引](../devices/README.md) · [首頁](../README.md)

```text
models/<model-id>.json
devices/
  <device-id>/
    hardware.json
    <model-id>/
      <date-engine-config>/
        experiment.json
        README.md
        method.md
        results/
```

目錄 ID 使用小寫英文、數字與連字號。執行下方指令時，工作目錄為 repo 根目錄。

| Change | 新增內容 | 範例 |
|---|---|---|
| Hardware | 新建 `devices/<device-id>/hardware.json` | [硬體設定](../devices/i5-11400-rtx3060-12gb-32gb/hardware.json)。CPU、GPU、VRAM、RAM 容量或規格改變就另建。CPU-only 寫 GPU 為 None、VRAM 為 0。 |
| Model | 新建 `models/<model-id>.json`，同款模型跨機共用 | [模型設定](../models/qwen4-35b-a3b-ud-iq4-xs.json)。權重版本、格式或量化不同就分開。 |
| Experiment | 在設備下建立同名模型目錄和實驗子目錄，加入 `experiment.json` 與 `README.md` | [引擎設定](../devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/experiment.json)。換引擎、Context、KV 或重測時使用新的實驗 ID。 |

## 加入索引

```powershell
python scripts/devices.py
python scripts/devices.py --check
```

第一行從規格檔同步更新首頁報告表格與設備索引，第二行唯讀檢查。索引可先列出尚未測試的設備。報告寫清楚硬體、引擎版本、實際輸入量、重用量、並發、重試、監控區間與限制。方法和數據可放在同一實驗下的 `method.md` 和 `results/`。請勿複製舊設備測量值或提交私有對話、主機名稱與憑證。

## 用既有工作負載測試

```powershell
python scripts/bench.py direct --k 8 --device i5-11400-rtx3060-12gb-32gb --model qwen4-35b-a3b-iq4xs-256k-strata
```

- `--device` 使用設備目錄 ID。`--model` 使用 Gateway 實際載入的完整 ID，可能包含引擎與 Context。預覽不發送請求。加 `--run` 才會實跑，並檢查 Gateway 狀態。
- 本機暫存於 `runs/<device>/model-<gateway-id>/`，未選設備時存入 `unassigned`。暫存不進 Git，整理、去識別化後再納入對應實驗。腳本不會偵測或切換硬體。
- [原始測試方法](../devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/method.md) 的長度估計以 Qwen4 為準。換 tokenizer 後用 usage 校準，先確認最大輸入、推理模式、串流與 Gateway 支援。跨機比較時固定模型和工作負載。
- `python scripts/verify.py` 專門驗證現有 Qwen4 的 85 筆原始紀錄。新實驗的樣本數與資料格式可不同，另附驗證方法。
