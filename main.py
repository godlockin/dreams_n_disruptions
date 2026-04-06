#!/usr/bin/env python3
"""CLI entry point for Dreams & Disruptions simulator."""
import argparse
import sys
from pathlib import Path

from src.config import load_config, validate_environment
from src.card import Deck
from src.persona_repository import PersonaRepository
from src.game_engine import GameEngine
from src.reporter import Reporter
from src.ai_provider.vertex_ai import VertexAIProvider
from src.ai_provider.mock_ai import MockAIProvider
from src.ai_provider.anthropic_api import AnthropicProvider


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
        choices=["vertexai", "anthropic", "mock"],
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
        "--output",
        type=str,
        default="./output",
        help="Output directory (default: ./output)",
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

    args = parser.parse_args()

    # Load config
    print("Loading config...")
    config = load_config(args.config)

    # Validate environment
    print("Validating environment...")
    errors = validate_environment(config)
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

    # Load personas
    print(f"Loading personas from {config.personas.database}...")
    if not Path(config.personas.database).exists():
        print(f"Error: Personas database not found: {config.personas.database}")
        print("Run with --init-personas first to generate personas.")
        sys.exit(1)

    with PersonaRepository(config.personas.database) as repo:
        total = repo.count()
        print(f"Found {total} personas in database")

        if total < args.personas:
            print(f"Error: Not enough personas. Need {args.personas}, have {total}")
            sys.exit(1)

        # Draw diverse personas
        personas = repo.draw(count=args.personas, ensure_diversity=True)
        print(f"Selected {len(personas)} diverse personas")

    # Determine AI provider
    # --provider CLI arg takes precedence, then --mock-ai, then config.yaml
    provider = args.provider
    if provider is None and args.mock_ai:
        provider = "mock"
    if provider is None:
        provider = config.ai.provider

    # Create AI provider
    if provider == "mock":
        print("Using Mock AI provider")
        ai_provider = MockAIProvider()
    elif provider == "anthropic":
        print(f"Using Anthropic provider (model: {config.ai.anthropic_model})")
        ai_provider = AnthropicProvider(
            api_key=config.ai.anthropic_api_key or None,  # None means use env var
            model=config.ai.anthropic_model,
            max_tokens=config.ai.max_tokens,
            temperature=config.ai.temperature,
            max_retries=config.ai.max_retries,
            initial_retry_delay=config.ai.initial_retry_delay,
            max_retry_delay=config.ai.max_retry_delay,
            retry_exponential_base=config.ai.retry_exponential_base,
            request_timeout=config.ai.request_timeout,
        )
    else:  # vertexai
        print(f"Using Vertex AI provider (model: {config.ai.model})")
        ai_provider = VertexAIProvider(
            project_id=config.ai.project_id,
            model=config.ai.model,
            fallback_model=config.ai.fallback_model,
            location=config.ai.location,
            max_retries=config.ai.max_retries,
            credentials_path=config.ai.credentials_path or None,
        )

    # Generate or use topic
    if args.skip_topic_generation:
        topic = config.game.topic
        print(f"Using topic from config: {topic}")
    elif args.topic:
        topic = args.topic
        print(f"Using custom topic: {topic}")
    else:
        print("\nGenerating unique discussion topic with AI...")
        topic = await generate_topic(ai_provider, config.game.topic)
        print(f"Generated topic: {topic}\n")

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
    )
    result = await engine.run()

    # Generate output
    print("\nGenerating reports...")
    reporter = Reporter(args.output)
    output_files = reporter.generate(result, format="both")

    print("\nOutput files:")
    for format_name, path in output_files.items():
        print(f"  {format_name}: {path}")

    print("\nSimulation complete!")
    return 0


if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(main()))
