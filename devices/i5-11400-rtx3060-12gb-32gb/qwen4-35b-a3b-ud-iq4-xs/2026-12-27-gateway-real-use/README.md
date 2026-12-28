# Real-Use Monitor Summary · 2026-12-27

Auto-exported from `llm-gateway` (`qwen4-35b-a3b-iq4xs-256k-strata`) before the 7-day raw buffer rolls over.

## Environment & Gateway Settings

| Field | Value |
|---|---|
| Device | `i5-11400-rtx3060-12gb-32gb` (Intel Core i5-11400 · NVIDIA RTX 3060 12 GB · 32 GB RAM) |
| Model / Profile | `qwen4-35b-a3b-ud-iq4-xs` (`qwen4-35b-a3b-iq4xs-256k-strata`) |
| Engine / Context | strata · 256K |
| Engine Snapshot | `version=0.1.83, context=262144, kv=int8, kv_resident=16384, expert_cache_mib=6412, arena_mib=11012, conversation_cache_mib=0, conversation_cache_slots=4` |
| Gateway Thinking Default | `low` |
| Session Protection | `omp` (grace `600s`) |
| Window | 2026-12-22 00:19 ~ 2026-12-27 23:10 (15452 replies) |

## Memory & Engine Health

| Metric | Value |
|---|---|
| Peak GPU VRAM | 11.71 GB |
| Peak Engine RAM (`strata` / `llama-server`) | 12.69 GB |
| Peak Host RAM | 30.74 GB |
| Peak Windows Pagefile | 64.59 GB |
| Expert Cache Hit p50 / PCIe Share p50 | 91.6% / 1.8% |
| SSD Spill Requests (`file_mb > 0`) | 0 |

## Summary by Source

| Source | Samples | Weighted Reuse | Zero Reuse | Prefill p50 | Prefill p90 | Answer p50 | Decode p50 | Reason p50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `api` | 15418 | 7.2% | 14705 | 4.00s | 6.02s | — | 86.6 tok/s | 433.0 |
| `omp` | 34 | 91.9% | 7 | 1.03s | 2.34s | 3.46s | 59.4 tok/s | 60.5 |

## Summary by Input Length

| Input Bucket | Samples | Weighted Reuse | Zero Reuse | Prefill p50 | Answer p50 | Decode p50 |
|---|---:|---:|---:|---:|---:|---:|
| <32K | 15067 | 6.9% | 14387 | 3.98s | 2.87s | 87.2 tok/s |
| 32K-90K | 286 | 12.7% | 251 | 23.60s | — | 67.2 tok/s |
| 90K-128K | 88 | 27.7% | 63 | 53.21s | 4.34s | 64.5 tok/s |
| >128K | 11 | 0.0% | 11 | 80.89s | — | 67.8 tok/s |

Raw de-identified metadata snapshot: [results/measurements.csv](results/measurements.csv) (no prompts or completions stored).
