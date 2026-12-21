"""Check the frozen dataset offline and rebuild the 85-row analysis table."""
import csv
import io
import json
import sys
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parents[1] / (
    "devices/i5-11400-rtx3060-12gb-32gb/qwen4-35b-a3b-ud-iq4-xs/2026-12-20-strata-256k/results"
)
raw = root / "raw"
columns = "test target_k phase input_tokens reused_tokens read_tokens prefill_ms ttft_s visible_s total_s output_tokens reasoning_tokens exact_match source".split()
rows = []


def add(
    test,
    k,
    phase,
    path,
    n,
    cache,
    ms,
    ttft,
    total,
    out,
    visible="",
    reason="",
    correct="",
):
    read = n - cache if cache != "" else ""
    assert n > 0 and ttft > 0 and (read == "" or 0 <= read <= n)
    rows.append(
        [
            test,
            k,
            phase,
            n,
            cache,
            read,
            ms,
            round(ttft, 4),
            visible,
            total,
            out,
            reason,
            correct,
            path.relative_to(root).as_posix(),
        ]
    )


def load(path):
    return json.loads(path.read_bytes())


def table(name):
    return list(csv.DictReader((root / name).read_text().splitlines()))


def omp(path):
    d = load(path)
    assert (
        d["failures"] == 0
        and d["models"][0]["model"] == "llm-gateway/qwen4-35b-a3b-iq4xs-256k-strata"
    )
    return d["models"][0]


def timing(x):
    assert x["ok"]
    return x["ttftMs"] / 1000, round(x["durationMs"] / 1000, 4), x["outputTokens"]


for item in table("engine-baseline.csv"):
    f = raw / "prefill" / item["file"]
    x = omp(f)["results"][0]
    n = x["inputTokens"]
    assert int(item["total"]) == n == int(item["read"]) and int(item["reused"]) == 0
    add(
        "prefill",
        int(f.stem.split("-")[1 if f.name.startswith("r") else 0].rstrip("k")),
        f.name[1] if f.name.startswith("r") else "1",
        f,
        n,
        0,
        int(item["prefill_ms"]),
        *timing(x),
    )
assert len(rows) == 18
for k in [8, 16, 32, 64, 96, 128]:
    group = [r for r in rows if r[1] == k]
    assert sorted(r[2] for r in group) == ["1", "2", "3"]
    print(
        k,
        "K cold median (s, tok/s)",
        median(r[7] for r in group),
        round(median(omp(root / r[-1])["results"][0]["prefillTps"] for r in group), 1),
    )
f = raw / "prefill/control.json"
for i, x in enumerate(omp(f)["results"], 1):
    add("serial", 6, i, f, x["inputTokens"], "", "", *timing(x))
for item in table("omp.csv"):
    k = int(item["K"])
    f = raw / "prefix" / f"r1-{k}k.json"
    pair = omp(f)["cachePairs"][0]
    assert pair["stablePrefix"] and pair["suffixChanged"]
    part = pair[item["phase"]]
    x = part["result"]
    n = x["inputTokens"]
    cache = part["usage"]["cacheReadTokens"]
    assert int(item["input"]) == n == cache + int(item["engine_read"])
    assert int(item["engine_reused"]) == cache == int(item["OMP_cacheRead"])
    assert round(x["ttftMs"] / 1000, 3) == float(item["TTFT_s"])
    add(
        "suffix",
        k,
        "first" if item["phase"] == "cold" else "changed",
        f,
        n,
        cache,
        int(item["engine_ms"]),
        *timing(x),
    )
for f in sorted((raw / "prefix").glob("direct-*.json")) + [raw / "prefix/chain.json"]:
    chain = f.name == "chain.json"
    group = load(f) if chain else load(f)["rows"]
    if chain:
        assert [x["k"] for x in group] == list(range(16, 129, 16))
    else:
        assert group[0]["body_sha256"] == group[1]["body_sha256"]
        assert [x["phase"] for x in group] == ["cold", "identical", "next_turn"]
    assert group[0]["reused"] == 0
    for x in group:
        u = x["usage"]
        assert u["prompt_tokens"] == x["total"] == x["read"] + x["reused"]
        assert x["reused"] == u["prompt_tokens_details"]["cached_tokens"]
        add(
            "chain" if chain else "direct",
            x["k"],
            x["phase"],
            f,
            x["total"],
            x["reused"],
            x["ms"],
            x["ttft"],
            "",
            u["completion_tokens"],
            reason=u["completion_tokens_details"]["reasoning_tokens"],
        )
for f in sorted((raw / "effort").glob("*.json")):
    group = load(f)["rows"]
    assert [x["phase"] for x in group] == ["cold", "replay"]
    assert group[0]["cache"] == 0 and group[1]["read"] <= 5
    for x in group:
        u = x["usage"]
        assert x["cache"] == u["prompt_tokens_details"]["cached_tokens"]
        assert x["n"] == x["read"] + x["cache"] == u["prompt_tokens"]
        assert x["reason"] == u["completion_tokens_details"]["reasoning_tokens"]
        assert x["ttft"] <= x["visible"] <= x["total"]
        assert x["correct"] == (x["answer"].replace(" ", "").strip() == "13,16,18")
        add(
            "effort_" + x["effort"],
            x["k"],
            x["phase"],
            f,
            x["n"],
            x["cache"],
            x["pre_ms"],
            x["ttft"],
            x["total"],
            x["generated"],
            x["visible"],
            x["reason"],
            x["correct"],
        )
assert len(rows) == 85 and len(set(r[-1] for r in rows)) == 44
for f in (root / "monitor").glob("*.csv"):
    samples = table(f.relative_to(root))
    assert all(r["queue"] == "0" and r["clean"] in ("True", "") for r in samples)
    print(
        f.stem,
        len(samples),
        "samples, request delta",
        samples[-1]["requests_delta"] or "unknown",
    )
buf = io.StringIO()
csv.writer(buf, lineterminator="\n").writerows([columns] + rows)
path = root / "measurements.csv"
if sys.argv[1:] == ["--write"]:
    path.write_bytes(buf.getvalue().encode())
elif path.read_text() != buf.getvalue():
    raise SystemExit("Table differs. Inspect the raw data before running with --write.")
print("Verified 85 measurements.")
