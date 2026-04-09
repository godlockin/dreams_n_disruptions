#!/usr/bin/env python3
"""CLI entry point for Dreams & Disruptions simulator."""
import argparse
import random
import sys
from pathlib import Path

from src.config import load_config, validate_environment
from src.card import Deck
from src.persona_repository import PersonaRepository
from src.game_engine import GameEngine
from src.reporter import Reporter
from src.ai_provider import create_multi_task_providers, create_provider


async def generate_topic(ai_provider, base_topic: str = None) -> str:
    """Generate a unique discussion topic using AI based on current affairs.

    Args:
        ai_provider: AI provider instance
        base_topic: Optional base topic theme (default: "AI 对未来工作的影响")

    Returns:
        A unique, thought-provoking topic for the game session
    """
    if base_topic is None:
        base_topic = "AI 对未来工作的影响"

    system_prompt = (
        "你是一位未来学家和社会观察家，擅长洞察时代脉搏并提出深刻的探讨议题。"
        "你的任务是生成独特、有深度、能引发多元视角讨论的议题。"
        "议题应该：1) 紧扣当下时事热点 2) 有多个合理的观点角度 3) 避免非黑即白的简单对立 "
        "4) 能让不同背景的人产生共鸣或分歧 5) 有实际的社会影响。"
    )

    user_message = f"""请为"{base_topic}"这个主题生成一个独特的变体议题。

要求：
- 不要直接使用"{base_topic}"这个表述，而是创造一个更具体、更有时代感的变体
- 参考当前（2024-2026 年）的时事热点和技术发展趋势
- 议题应该能引发多元视角的讨论（不同国家、年龄、职业、经济状况的人有不同看法）
- 议题长度在 20-60 字之间
- **必须生成完整句子，以问号、句号或感叹号结尾**
- 不要返回被截断的内容，确保语义完整

示例输出风格（不要直接用这些）：
- "生成式 AI 大规模替代白领工作的前夜，我们该如何重新定义'技能'的价值？"
- "当 AI 助理成为职场标配，人类工作者的独特竞争力究竟在哪里？"
- "远程办公 +AI 协作文具普及，传统办公室文化还有存在的必要吗？"

请直接返回议题本身，不要有其他说明文字。"""

    try:
        response = await ai_provider.generate_async(
            system_prompt, user_message, max_tokens=1000, temperature=0.9
        )
        topic = response.strip()
        # Remove surrounding quotes if present
        if (topic.startswith('"') and topic.endswith('"')) or \
           (topic.startswith('""') and topic.endswith('""')) or \
           (topic.startswith("'") and topic.endswith("'")):
            topic = topic.strip('"\'')
        # Validate: must end with proper punctuation and be a complete sentence
        if not topic or not any(topic.endswith(p) for p in ('。', '！', '？', '.', '!', '?')):
            # If invalid, append a question mark to make it a valid question
            if topic and not topic.endswith(('。', '！', '？', '.', '!', '?')):
                topic = topic.rstrip('"\'') + '？'
        if not topic:
            return base_topic
        return topic
    except Exception as e:
        print(f"Warning: Failed to generate topic, using default: {e}")
        return base_topic


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Dreams & Disruptions Simulator"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to config file (default: config.yaml)",
    )
    parser.add_argument(
        "--mock-ai",
        action="store_true",
        help="Use Mock AI provider for testing (deprecated, use --provider mock instead)",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["vertexai", "anthropic", "openrouter", "zhipu", "multi", "mock"],
        default=None,
        help="AI provider to use (default: vertexai or from config.yaml)",
    )
    parser.add_argument(
        "--personas",
        type=int,
        default=8,
        help="Number of personas to draw (default: 8)",
    )
    parser.add_argument(
        "--persona-ids",
        type=int,
        nargs="+",
        metavar="ID",
        help="Use fixed persona IDs from personas.db (overrides --personas and filters)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./output",
        help="Output directory (default: ./output)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for deterministic card draws (and other random operations)",
    )
    parser.add_argument(
        "--topic",
        type=str,
        default=None,
        help="Custom topic for discussion (default: AI-generated based on config)",
    )
    parser.add_argument(
        "--skip-topic-generation",
        action="store_true",
        help="Use the topic from config.yaml without AI generation",
    )
    parser.add_argument(
        "--enable-expert-commentary",
        action="store_true",
        help="Enable expert commentary from anthropologist, headhunter, and psychologist perspectives",
    )
    parser.add_argument(
        "--expert-commentary-async",
        action="store_true",
        help="Generate expert commentary in background processes (non-blocking)",
    )
    parser.add_argument(
        "--more",
        type=str,
        nargs="+",
        metavar="KEYWORD",
        help="Prefer personas with these attributes (occupation keywords, e.g., --more IT 工程师 医生)",
    )
    parser.add_argument(
        "--fewer",
        type=str,
        nargs="+",
        metavar="KEYWORD",
        help="Exclude or reduce personas with these attributes (occupation keywords, e.g., --fewer 囚犯 家庭主妇)",
    )
    parser.add_argument(
        "--age-group",
        type=str,
        nargs="+",
        choices=["18-25 岁", "26-35 岁", "36-50 岁", "51-65 岁", "65 岁以上"],
        metavar="AGE_GROUP",
        help="Filter by age groups (e.g., --age-group 18-25 岁 26-35 岁)",
    )
    parser.add_argument(
        "--education",
        type=str,
        nargs="+",
        choices=["小学", "初中", "高中/中专", "大学本科", "硕士研究生", "博士研究生"],
        metavar="EDUCATION",
        help="Filter by education level (e.g., --education 大学本科 硕士研究生)",
    )
    parser.add_argument(
        "--gender",
        type=str,
        nargs="+",
        choices=["男", "女"],
        metavar="GENDER",
        help="Filter by gender (e.g., --gender 男)",
    )
    parser.add_argument(
        "--country-exclude",
        type=str,
        nargs="+",
        metavar="COUNTRY",
        help="Exclude specific countries (e.g., --country-exclude 美国 日本)",
    )
    parser.add_argument(
        "--custom",
        type=str,
        nargs="+",
        metavar="NAME",
        help="Summon specific custom personas by name (e.g., --custom 马云 毛泽东)",
    )

    args = parser.parse_args()

    # Load config
    print("Loading config...")
    config = load_config(args.config)

    # Determine AI provider early (needed for name resolution and environment validation)
    # --provider CLI arg takes precedence, then --mock-ai, then config.yaml
    provider = args.provider
    if provider is None and args.mock_ai:
        provider = "mock"
    if provider is None:
        provider = config.ai.provider

    # Validate environment
    print("Validating environment...")
    errors = validate_environment(config, provider_override=provider)
    if errors:
        print("Environment validation failed:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    # Load deck
    print(f"Loading cards from {config.cards.database}...")
    if not Path(config.cards.database).exists():
        print(f"Error: Cards database not found: {config.cards.database}")
        print("Run with --init first to create cards.")
        sys.exit(1)
    deck = Deck.from_json(config.cards.database)

    if args.seed is not None:
        random.seed(args.seed)

    # Load personas
    print(f"Loading personas from {config.personas.database}...")
    if not Path(config.personas.database).exists():
        print(f"Error: Personas database not found: {config.personas.database}")
        print("Run with --init-personas first to generate personas.")
        sys.exit(1)

    multi_providers = None
    if provider == "multi":
        multi_providers = create_multi_task_providers(config.ai)
        if not multi_providers:
            print(
                "Environment validation failed:\n"
                "  - Multi provider is enabled but not configured. "
                "Set DND_MULTI_MODEL_ENABLED=true and DND_TASK_* env vars."
            )
            sys.exit(1)
        print("Using AI provider: multi (multi-task multi-model)")
        ai_provider = multi_providers.player
    else:
        print(f"Using AI provider: {provider}")
        ai_provider = create_provider(config.ai, provider_override=provider)

    with PersonaRepository(config.personas.database, ai_provider=ai_provider) as repo:
        total = repo.count()
        custom_total = repo.count_custom()
        print(f"Found {total} personas in main table, {custom_total} in custom_personas table")

        if args.persona_ids:
            personas = repo.get_by_ids(args.persona_ids)
            missing = [pid for pid in args.persona_ids if not any(p.id == pid for p in personas)]
            if missing:
                print(f"Error: Personas not found for IDs: {missing}")
                sys.exit(1)
        else:
            if total + custom_total < args.personas:
                print(f"Error: Not enough personas. Need {args.personas}, have {total + custom_total}")
                sys.exit(1)

            # Build filters from CLI arguments
            filters = {}
            if args.more:
                filters["occupation_contains"] = args.more
                print(f"Filter: Prefer occupations containing: {', '.join(args.more)}")
            if args.fewer:
                filters["occupation_exclude"] = args.fewer
                print(f"Filter: Exclude occupations containing: {', '.join(args.fewer)}")
            if args.age_group:
                filters["age_group"] = args.age_group
                print(f"Filter: Age groups: {', '.join(args.age_group)}")
            if args.education:
                filters["education"] = args.education
                print(f"Filter: Education levels: {', '.join(args.education)}")
            if args.gender:
                filters["gender"] = args.gender
                print(f"Filter: Gender: {', '.join(args.gender)}")
            if args.country_exclude:
                filters["country_exclude"] = args.country_exclude
                print(f"Filter: Exclude countries: {', '.join(args.country_exclude)}")

            # Draw personas with optional custom summons
            if args.custom:
                print(f"\nSummoning custom personas: {', '.join(args.custom)}")
                resolved_names = []
                for name in args.custom:
                    resolved = repo.resolve_name_with_alias(name)
                    if resolved != name:
                        print(f"  [Alias] {name} → {resolved}")
                        resolved_names.append(resolved)
                    else:
                        resolved_names.append(name)

                personas = repo.draw_with_custom(
                    count=args.personas,
                    custom_names=resolved_names,
                    filters=filters if filters else None,
                )
            else:
                if filters:
                    print(f"Applying filters: {filters}")
                personas = repo.draw(
                    count=args.personas,
                    ensure_diversity=True,
                    filters=filters if filters else None,
                )

            if len(personas) < args.personas:
                print(f"Warning: Only found {len(personas)} personas matching filters (needed {args.personas})")
                if len(personas) == 0:
                    print("Error: No personas match the specified filters. Try relaxing constraints.")
                    sys.exit(1)

        print(f"\nSelected {len(personas)} diverse personas")

    # Generate or use topic
    if args.topic:
        topic = args.topic
        print(f"Using custom topic: {topic}")
    elif args.skip_topic_generation:
        topic = config.game.topic
        print(f"Using topic from config: {topic}")
    else:
        print("\nGenerating unique discussion topic with AI...")
        topic_provider = multi_providers.topic if multi_providers else ai_provider
        topic = await generate_topic(topic_provider, config.game.topic)
        print(f"Generated topic: {topic}\n")

    reporter = Reporter(args.output)

    # Run game
    print("=" * 50)
    print("Starting Dreams & Disruptions Simulation")
    print("=" * 50 + "\n")

    engine = GameEngine(
        personas=personas,
        deck=deck,
        ai_provider=ai_provider,
        topic=topic,
        enable_expert_commentary=args.enable_expert_commentary,
        ai_provider_player=multi_providers.player if multi_providers else None,
        ai_provider_facilitator=multi_providers.facilitator if multi_providers else None,
        ai_provider_facilitator_final=multi_providers.facilitator_final if multi_providers else None,
        ai_provider_expert=multi_providers.expert if multi_providers else None,
        expert_commentary_async=args.expert_commentary_async,
    )
    result = await engine.run(checkpoint_dir=args.output)

    # Generate output
    print("\nGenerating reports...")
    output_files = reporter.generate(result, format="both")

    print("\nOutput files:")
    for format_name, path in output_files.items():
        print(f"  {format_name}: {path}")

    print("\nSimulation complete!")
    return 0


if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(main()))
