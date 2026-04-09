#!/usr/bin/env python3
import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from src.ai_provider import create_provider
from src.config import load_config, validate_environment
from src.expert_commentator import ExpertCommentator


def _load_json(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


async def _run(args: argparse.Namespace) -> int:
    config = load_config(args.config)

    provider = args.provider or config.ai.provider
    errors = validate_environment(config, provider_override=provider)
    if errors:
        for e in errors:
            print(f"- {e}")
        return 1

    ai_provider = create_provider(config.ai, provider_override=provider)
    commentator = ExpertCommentator(ai_provider)

    result_a = _load_json(args.a)
    result_b = _load_json(args.b)

    label_a = args.label_a or Path(args.a).stem
    label_b = args.label_b or Path(args.b).stem

    comparison = await commentator.compare_two_results(
        label_a=label_a,
        result_a=result_a,
        label_b=label_b,
        result_b=result_b,
        topic_override=args.topic,
    )

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    md_path = out_dir / f"comparison_{label_a}_vs_{label_b}.md"
    json_path = out_dir / f"comparison_{label_a}_vs_{label_b}.json"

    md_path.write_text(commentator.format_comparison_markdown(comparison), encoding="utf-8")
    json_path.write_text(json.dumps(comparison, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Output files:")
    print(f"  markdown: {md_path}")
    print(f"  json: {json_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare two game results with domain-expert analysis")
    parser.add_argument("--config", type=str, default="config.yaml")
    parser.add_argument("--provider", type=str, choices=["vertexai", "anthropic", "openrouter", "zhipu", "mock"])
    parser.add_argument("--a", type=str, required=True, help="Path to result A json")
    parser.add_argument("--b", type=str, required=True, help="Path to result B json")
    parser.add_argument("--label-a", type=str, default=None)
    parser.add_argument("--label-b", type=str, default=None)
    parser.add_argument("--topic", type=str, default=None, help="Override topic shown in report")
    parser.add_argument("--output-dir", type=str, default="./output/compare_analysis")
    args = parser.parse_args()
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
