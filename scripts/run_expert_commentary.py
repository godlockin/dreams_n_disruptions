#!/usr/bin/env python3
import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from src.ai_provider import create_multi_task_providers, create_provider
from src.config import load_config, validate_environment
from src.expert_commentator import ExpertCommentator


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _phase_to_inputs(phase_data: dict[str, Any]) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    phase_name = str(phase_data.get("phase") or phase_data.get("phase_name") or "")
    rounds = phase_data.get("rounds") or []
    phase_speeches: list[dict[str, Any]] = []
    for r in rounds:
        if not isinstance(r, dict):
            continue
        phase_speeches.append(
            {
                "player": (r.get("player") or {}),
                "speech": r.get("speech") or "",
            }
        )
    cards_drawn = phase_data.get("cards_drawn") or []
    if not isinstance(cards_drawn, list):
        cards_drawn = []
    return phase_name, phase_speeches, cards_drawn


async def _run(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    provider = args.provider or config.ai.provider

    errors = validate_environment(config, provider_override=provider)
    if errors:
        for e in errors:
            print(f"- {e}")
        return 1

    if provider == "multi":
        multi = create_multi_task_providers(config.ai)
        if not multi:
            print(
                "Multi provider is enabled but not configured. "
                "Set DND_MULTI_MODEL_ENABLED=true and DND_TASK_* env vars."
            )
            return 1
        ai_provider = multi.expert
    else:
        ai_provider = create_provider(config.ai, provider_override=provider)

    commentator = ExpertCommentator(ai_provider)

    phase_path = Path(args.phase_json)
    phase_data = _load_json(phase_path)
    phase_name, phase_speeches, cards_drawn = _phase_to_inputs(phase_data)

    experts = ["anthropologist", "headhunter", "psychologist"]
    results: dict[str, Any] = {
        "phase_name": phase_name,
        "phase_json": str(phase_path),
        "experts": {},
    }

    tasks = [
        commentator.comment_on_phase(expert, phase_name, phase_speeches, cards_drawn) for expert in experts
    ]
    outputs = await asyncio.gather(*tasks, return_exceptions=True)
    for expert, out in zip(experts, outputs, strict=False):
        if isinstance(out, Exception):
            results["experts"][expert] = f"[生成失败：{type(out).__name__}: {str(out)[:200]}]"
        else:
            results["experts"][expert] = out

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    base = args.output_basename or phase_path.stem.replace("_draft", "")
    json_out = out_dir / f"{base}_experts.json"
    md_out = out_dir / f"{base}_experts.md"

    json_out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [
        f"# 领域专家点评 - {phase_name}",
        "",
        f"- phase: {phase_name}",
        f"- source: {phase_path}",
        "",
        "## 人类学家",
        str(results["experts"].get("anthropologist") or ""),
        "",
        "## 资深猎头顾问",
        str(results["experts"].get("headhunter") or ""),
        "",
        "## 心理学家",
        str(results["experts"].get("psychologist") or ""),
        "",
    ]
    md_out.write_text("\n".join(md), encoding="utf-8")
    print(f"wrote: {json_out}")
    print(f"wrote: {md_out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate expert commentary for a single phase JSON")
    parser.add_argument("--config", type=str, default="config.yaml")
    parser.add_argument("--provider", type=str, default=None, choices=["vertexai", "anthropic", "openrouter", "zhipu", "multi", "mock"])
    parser.add_argument("--phase-json", type=str, required=True)
    parser.add_argument("--output-dir", type=str, required=True)
    parser.add_argument("--output-basename", type=str, default=None)
    args = parser.parse_args()
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
