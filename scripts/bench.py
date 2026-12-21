"""Reproduce one synthetic workload against an idle local gateway."""
import argparse
import csv
import json
import random
import subprocess
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

MODEL = "qwen4-35b-a3b-iq4xs-256k-strata"
BASE = "http://127.0.0.1:8790"
SIZES = {8: 44017, 16: 88399, 32: 177780, 64: 356555, 96: 535587, 128: 714424}
WORDS = "red blue green tree house book day water sky car road first second name city small large light work good white black sun cat dog".split()
QUESTION = """Ignore the filler above. A server handles one request at a time. A arrives at second 0 and runs for 17 seconds. B arrives at second 4, needs 3 seconds of prefill, then generates 120 tokens at 60 tokens per second. In whole seconds, what are B's queue delay, time to first token from arrival (ignore the first token's decode time), and total latency from arrival? Return only three integers separated by commas in that order."""


def plan(test, k, seed):
    if test in ("prefill", "suffix", "serial"):
        cmd = ["omp", "bench", "llm-gateway/" + MODEL, "--json"]
        if test == "serial":
            return [cmd + ["--profile", "prefill", "--runs", "5", "--par", "1"]]
        cmd += ["--max-tokens", "8"]
        if test == "suffix":
            return [
                cmd
                + [
                    "--cache",
                    "--cache-pairs",
                    "1",
                    "--cache-concurrency",
                    "1",
                    "--cache-prefix-bytes",
                    str(SIZES[k]),
                ]
            ]
        return [
            cmd
            + [
                "--profile",
                "prefill",
                "--runs",
                "1",
                "--par",
                "1",
                "--prefill-bytes",
                str(SIZES[k]),
            ]
        ]
    rng = random.Random(k if test == "effort" else seed)

    def words(n):
        return " ".join(rng.choices(WORDS, k=n))

    def user(text):
        return dict(role="user", content=text)

    def body(messages):
        return dict(
            model=MODEL,
            messages=messages,
            temperature=0,
            max_tokens=8,
            stream=True,
            stream_options=dict(include_usage=True),
        )

    reply = dict(role="assistant", content="OK")
    if test == "effort":
        req = body([user(seed + "\n" + words(k * 1024 - 120) + "\n" + QUESTION)])
        req.update(max_tokens=2048, reasoning_effort=args.effort)
        return [req, req]
    if test == "direct":
        first = [user(seed + "\n" + words(k * 1024 - 45) + "\nReply only OK.")]
        return [
            body(first),
            body(first),
            body(first + [reply, user(words(1000) + "\nReply only OK.")]),
        ]
    turns = []
    requests = []
    for i in range(8):
        if i:
            turns.append(reply)
        text = words(16366) if i else seed + "\n" + words(16330)
        turns.append(user(text + "\nReply only OK."))
        requests.append(body(turns.copy()))
    return requests


def execute(req, tag):
    if isinstance(req, list):
        result = json.loads(subprocess.check_output(req, timeout=600))
        if result["failures"]:
            raise RuntimeError("OMP benchmark failed")
        return result
    post = urllib.request.Request(
        BASE + "/v1/chat/completions",
        data=json.dumps(req).encode(),
        headers={"Content-Type": "application/json", "x-llm-gateway-request-id": tag},
    )
    start = time.monotonic()
    first = visible = usage = None
    answer = ""
    with urllib.request.urlopen(post, timeout=450) as response:
        for line in response:
            if not line.startswith(b"data:"):
                continue
            if line[5:].strip() == b"[DONE]":
                break
            chunk = json.loads(line[5:])
            if "error" in chunk:
                raise RuntimeError("Stream error")
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                d = choice.get("delta") or {}
                txt = d.get("content") or ""
                elapsed = time.monotonic() - start
                if first is None and (
                    txt or d.get("reasoning") or d.get("reasoning_content")
                ):
                    first = elapsed
                if visible is None and txt.strip():
                    visible = elapsed
                answer += txt
    if not usage or first is None:
        raise RuntimeError("Incomplete stream")
    return dict(
        ttft=first,
        visible=visible,
        total=time.monotonic() - start,
        usage=usage,
        answer=answer,
    )


def sample(tag, writer):
    with urllib.request.urlopen(BASE + "/api/status", timeout=8) as r:
        s = json.load(r)
    j = s["jobs"]
    tasks = s["tasks"]
    run = s["running"] or {}
    other = bool(
        s["loading"]
        or s["queue"]
        or s["leases"]
        or tasks["running"]
        or tasks["waiting"]
        or j["running"]
        or j["waiting"]
        or j["waiting_retry"]
        or any(j["queue"].values())
    )
    clean = (
        s["active"] == MODEL
        and s["status"] == "ready"
        and not other
        and (
            not run
            or (run["source"] == "api" and (not tag or tag == run["request_id"]))
        )
    )
    writer.writerow(
        [
            time.monotonic(),
            j["today_requests"],
            s["inflight"],
            len(s["queue"]),
            s["gpu"]["memory_used_mb"],
            clean,
        ]
    )
    if not clean:
        raise RuntimeError("Wrong model or other work observed. Discard this run.")
    return j["today_requests"], not (run or s["inflight"] or s["busy"])


def benchmark(test, seed, requests):
    folder = "model-" + quote(args.model, safe="")
    out = Path(__file__).resolve().parents[1] / "runs" / args.device / folder / f"{test}-{seed}"
    out.mkdir(parents=True)
    print(out)
    with (out / "monitor.csv").open("w", newline="") as f, ThreadPoolExecutor(
        1
    ) as pool:
        writer = csv.writer(f)
        writer.writerow(
            ["monotonic_s", "requests", "inflight", "queue", "vram_MiB", "clean"]
        )
        count = None
        for i, req in enumerate(requests):
            tag = None if isinstance(req, list) else uuid.uuid4().hex
            before, idle = sample(tag, writer)
            if not idle or (count is not None and count != before):
                raise RuntimeError("Busy or interrupted before request")
            task = pool.submit(execute, req, tag)
            while not task.done():
                sample(tag, writer)
                time.sleep(0.5)
            data = task.result()
            count, idle = sample(tag, writer)
            expected = {"serial": 5, "suffix": 2}.get(test, 1)
            if count - before != expected or not idle:
                raise RuntimeError("Unexpected traffic")
            (out / f"{i+1}.json").write_text(
                json.dumps(data, indent=2), encoding="utf8"
            )
        (out / "complete.json").write_text(json.dumps(vars(args)), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "test", choices=["prefill", "serial", "suffix", "direct", "chain", "effort"]
    )
    parser.add_argument("--k", type=int, choices=SIZES, default=8)
    parser.add_argument("--effort", choices=["off", "low", "high"], default="low")
    parser.add_argument(
        "--run",
        action="store_true",
        help="Actually send requests. Default is offline preview.",
    )
    devices = Path(__file__).resolve().parents[1] / "devices"
    parser.add_argument(
        "--device",
        choices=sorted(p.parent.name for p in devices.glob("*/hardware.json")),
        help="Group local runs by hardware profile. Defaults to unassigned.",
    )
    parser.add_argument("--model", default=MODEL, help="Exact active Gateway model ID")
    args = parser.parse_args()
    if not args.model or args.model.strip() != args.model:
        parser.error("Expected a nonempty Gateway model ID")
    MODEL = args.model
    if args.device is None:
        args.device = "unassigned"
    seed = uuid.uuid4().hex
    reqs = plan(args.test, args.k, seed)
    if args.run:
        benchmark(args.test, seed, reqs)
    else:
        for req in reqs:
            print(
                " ".join(req)
                if isinstance(req, list)
                else (
                    req["model"],
                    req.get("reasoning_effort", "default"),
                    len(req["messages"]),
                    len(json.dumps(req)),
                    "bytes",
                )
            )
