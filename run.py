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
from src.ai_provider import create_provider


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
        help="Use Mock AI provider for testing",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["vertexai", "anthropic", "openrouter", "zhipu", "mock"],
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

    args = parser.parse_args()

    # Load config
    print("Loading config...")
    config = load_config(args.config)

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

    # Create AI provider
    print(f"Using AI provider: {provider}")
    ai_provider = create_provider(config.ai, provider_override=provider)

    # Run game
    print("\n" + "=" * 50)
    print("Starting Dreams & Disruptions Simulation")
    print("=" * 50 + "\n")

    engine = GameEngine(personas, deck, ai_provider, topic=config.game.topic)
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
