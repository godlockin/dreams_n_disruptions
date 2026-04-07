#!/usr/bin/env python3
"""Generate personas with specific IDs to fill gaps in the database."""
import asyncio
import sys
from pathlib import Path

from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.persona import Persona
from src.ai_provider.vertex_ai import VertexAIProvider
from src.ai_provider.mock_ai import MockAIProvider


async def generate_missing_personas(
    start_id: int,
    end_id: int,
    db_path: str = "./data/personas.db",
    use_mock: bool = False,
    max_concurrent: int = 5,
):
    """Generate personas with specific IDs and save to database.

    Args:
        start_id: Starting ID (inclusive)
        end_id: Ending ID (inclusive)
        db_path: Path to SQLite database
        use_mock: Use Mock AI provider for testing
        max_concurrent: Maximum concurrent AI API calls
    """
    # Create output directory
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Create AI provider
    if use_mock:
        print("Using Mock AI provider for testing...")
        ai_provider = MockAIProvider()
    else:
        config = load_config()
        print(f"Using Vertex AI provider (model: {config.ai.model})...")
        ai_provider = VertexAIProvider(
            project_id=config.ai.project_id,
            model=config.ai.model,
            fallback_model=config.ai.fallback_model,
            location=config.ai.location,
            max_retries=config.ai.max_retries,
        )

    factory = PersonaFactory(ai_provider)

    # Generate personas with specific IDs
    count = end_id - start_id + 1
    print(f"Generating {count} personas with IDs {start_id} to {end_id}...")
    print(f"Concurrency: {max_concurrent} parallel requests")

    personas: list[Persona] = []
    semaphore = asyncio.Semaphore(max_concurrent)

    async def generate_single(persona_id: int):
        """Generate a single persona with specific ID."""
        async with semaphore:
            try:
                base_persona = factory.generate_random(persona_id)
                enriched = await factory.enrich_persona(base_persona)
                personas.append(enriched)
                print(f"[{len(personas)}/{count}] ID={persona_id} - {enriched.name} from {enriched.country}")
                return enriched
            except Exception as e:
                print(f"[{persona_id}] Error: {e}")
                return None

    # Generate all personas in parallel
    tasks = [generate_single(sid) for sid in range(start_id, end_id + 1)]
    await asyncio.gather(*tasks)

    # Save to database
    print(f"\nSaving {len(personas)} personas to {db_path}...")
    with PersonaRepository(db_path) as repo:
        repo.save_many(personas)
        total = repo.count()
        print(f"Database now contains {total} personas")

        # Verify no missing IDs
        all_personas = repo.get_all()
        ids = sorted(p.id for p in all_personas)
        min_id, max_id = min(ids), max(ids)
        expected_ids = set(range(min_id, max_id + 1))
        actual_ids = set(ids)
        missing_ids = sorted(expected_ids - actual_ids)

        if missing_ids:
            print(f"\nWARNING: Missing IDs: {missing_ids}")
        else:
            print(f"\nNo missing IDs! Continuous range from {min_id} to {max_id}")

        # Diversity check
        drawn = repo.draw(count=8, ensure_diversity=True)
        countries = set(p.country for p in drawn)
        print(f"\nDiversity check: Drew 8 personas from {len(countries)} different countries")
        print(f"Countries: {', '.join(sorted(countries))}")

    print(f"\nGeneration complete!")
    return len(personas)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Generate personas with specific IDs")
    parser.add_argument(
        "--start-id",
        type=int,
        required=True,
        help="Starting ID (inclusive)",
    )
    parser.add_argument(
        "--end-id",
        type=int,
        required=True,
        help="Ending ID (inclusive)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./data/personas.db",
        help="Output database path (default: ./data/personas.db)",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use Mock AI provider for testing",
    )
    parser.add_argument(
        "--concurrent",
        type=int,
        default=5,
        help="Maximum concurrent AI API calls (default: 5)",
    )

    args = parser.parse_args()

    # Run generation
    num_generated = asyncio.run(generate_missing_personas(
        start_id=args.start_id,
        end_id=args.end_id,
        db_path=args.output,
        use_mock=args.mock,
        max_concurrent=args.concurrent,
    ))

    return 0 if num_generated == (args.end_id - args.start_id + 1) else 1


if __name__ == "__main__":
    sys.exit(main())
