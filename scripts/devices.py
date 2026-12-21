"""Build the equipment index from hardware profiles and experiment reports."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "devices"


def slug(name):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"Use lowercase letters, numbers and hyphens: {name}")
    return name


def cell(value):
    return " ".join(value.split()).replace("|", "\\|")


def build(home):
    home.extend([
        "| CPU | GPU / VRAM | RAM | Model / Quantization | Engine / Context | Report |",
        "|---|---|---|---|---|---|",
    ])
    reports = [
        "## 實驗報告",
        "",
        "| Model | Quantization | Device | Engine | Context | Report |",
        "|---|---|---|---|---:|---|",
    ]
    lines = [
        "# Devices & Models · 設備與模型",
        "",
        "[首頁](../README.md) · [新增設備、模型與實驗](../docs/devices.md)",
        "",
        "| Device | CPU | GPU | VRAM | RAM | OS |",
        "|---|---|---|---:|---|---|",
    ]
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        name = slug(folder.name)
        h = json.loads((folder / "hardware.json").read_bytes())
        for field in ("cpu", "gpu", "ram_type", "os"):
            if not isinstance(h[field], str) or not h[field].strip():
                raise ValueError(f"{name}: missing {field}")
        for field in ("ram_gb", "vram_gb"):
            if type(h[field]) not in (int, float) or not 0 <= h[field] < float("inf"):
                raise ValueError(f"{name}: invalid {field}")
        for model in sorted(p for p in folder.iterdir() if p.is_dir()):
            mid = slug(model.name)
            meta = json.loads((ROOT.parent / "models" / (mid + ".json")).read_bytes())
            for run in sorted((p for p in model.iterdir() if p.is_dir()), reverse=True):
                rid = slug(run.name)
                info = json.loads((run / "experiment.json").read_bytes())
                if not (run / "README.md").is_file():
                    raise ValueError(f"Missing report: {run}")
                if type(info["context_tokens"]) is not int or info["context_tokens"] <= 0:
                    raise ValueError(f"Invalid context: {run}")
                n = info["context_tokens"]
                context = f"{n // 1024}K" if n % 1024 == 0 else f"{n:,}"
                home.append(
                    f"| {cell(h['cpu'])} | {cell(h['gpu'])} · {h['vram_gb']} GB "
                    f"| {h['ram_gb']} GB {cell(h['ram_type'])} "
                    f"| {cell(meta['name'])}<br>{cell(meta['quantization'])} "
                    f"| {cell(info['engine'])}<br>{context} "
                    f"| [查看報告](devices/{name}/{mid}/{rid}/README.md) |"
                )
                reports.append(
                    f"| [{cell(meta['name'])}](../models/{mid}.json) | {cell(meta['quantization'])} "
                    f"| [{name}]({name}/hardware.json) | {cell(info['engine'])} "
                    f"| {info['context_tokens']:,} | [{rid}]({name}/{mid}/{rid}/README.md) |"
                )
        lines.append(
            f"| [{name}]({name}/hardware.json) | {cell(h['cpu'])} | {cell(h['gpu'])} "
            f"| {h['vram_gb']} GB | {h['ram_gb']} GB {cell(h['ram_type'])} "
            f"| {cell(h['os'])} |"
        )
    return "\n".join(lines + [""] + reports) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check without writing")
    args = parser.parse_args()
    home = []
    index = build(home)
    readme = ROOT.parent / "README.md"
    start, end = "<!-- reports:start -->", "<!-- reports:end -->"
    before, rest = readme.read_text(encoding="utf8").split(start)
    _, after = rest.split(end)
    updated = before + start + "\n\n" + "\n".join(home) + "\n\n" + end + after
    for target, content in [(ROOT / "README.md", index), (readme, updated)]:
        if args.check:
            if target.read_text(encoding="utf8") != content:
                raise SystemExit(f"{target} outdated. Run python scripts/devices.py")
        else:
            target.write_bytes(content.encode("utf8"))
    if args.check:
        print("Device index and homepage OK")
