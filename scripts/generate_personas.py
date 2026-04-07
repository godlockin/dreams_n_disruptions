#!/usr/bin/env python3
"""Generate 100 personas and save to database with parallel processing."""
import asyncio
import argparse
import sys
from pathlib import Path
from typing import Optional

from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.persona import Persona
from src.ai_provider.vertex_ai import VertexAIProvider
from src.ai_provider.mock_ai import MockAIProvider


# Default concurrency limit for API calls
DEFAULT_MAX_CONCURRENT_REQUESTS = 5


async def generate_persona(
    factory: PersonaFactory,
    index: int,
    semaphore: asyncio.Semaphore,
    db_path: str,
    batch_size: int,
    personas: list[Persona],
    count: int,
) -> Optional[Persona]:
    """Generate a single persona with concurrency control."""
    async with semaphore:
        try:
            persona = factory.generate_random(index)
            enriched = await factory.enrich_persona(persona)
            personas.append(enriched)
            print(f"[{len(personas)}/{count}] Done - {enriched.name} from {enriched.country}")

            # Save in batches
            if len(personas) % batch_size == 0:
                with PersonaRepository(db_path) as repo:
                    repo.save_many(personas[-batch_size:])
                print(f"  -> Saved {len(personas)} personas to database")

            return enriched
        except Exception as e:
            print(f"  [{index}] Error: {e}")
            return None


async def generate_personas(
    count: int = 100,
    db_path: str = "./data/personas.db",
    use_mock: bool = False,
    max_concurrent: int = DEFAULT_MAX_CONCURRENT_REQUESTS,
    batch_size: int = 10,
):
    """Generate personas and save to database.

    Args:
        count: Number of personas to generate
        db_path: Path to SQLite database
        use_mock: Use Mock AI provider instead of Vertex AI
        max_concurrent: Maximum concurrent AI API calls (default: 5)
        batch_size: Save to database every N successful generations (default: 10)
    """
    import time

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

    # Check existing personas in database to avoid overwriting
    print(f"Checking existing personas in database...")
    existing_count = 0
    max_existing_id = 0
    with PersonaRepository(db_path) as repo:
        existing_count = repo.count()
        if existing_count > 0:
            all_personas = repo.get_all()
            max_existing_id = max(p.id for p in all_personas)

    start_id = max_existing_id + 1
    print(f"Existing personas: {existing_count} (max ID: {max_existing_id})")
    print(f"Starting new persona generation from ID: {start_id}")

    # Generate personas
    print(f"Generating {count} personas...")
    print(f"Concurrency: {max_concurrent} parallel requests")

    personas: list[Persona] = []
    start_time = time.time()

    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(max_concurrent)

    # Create tasks for all personas, starting from next available ID
    tasks = [
        generate_persona(factory, start_id + i, semaphore, db_path, batch_size, personas, count)
        for i in range(count)
    ]

    # Run all tasks and collect results
    await asyncio.gather(*tasks)

    elapsed = time.time() - start_time

    # Save to database
    print(f"\nSaving {len(personas)} personas to {db_path}...")
    with PersonaRepository(db_path) as repo:
        repo.save_many(personas)
        total = repo.count()
        print(f"Database now contains {total} personas")

        # Verify diversity
        drawn = repo.draw(count=8, ensure_diversity=True)
        countries = set(p.country for p in drawn)
        print(f"\nDiversity check: Drew 8 personas from {len(countries)} different countries")
        print(f"Countries: {', '.join(sorted(countries))}")

    print(f"\nGeneration complete!")
    print(f"  Total time: {elapsed:.1f} seconds ({elapsed/count:.2f}s per persona)")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate personas for Dreams & Disruptions")
    parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="Number of personas to generate (default: 100)",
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
        default=DEFAULT_MAX_CONCURRENT_REQUESTS,
        help=f"Maximum concurrent AI API calls (default: {DEFAULT_MAX_CONCURRENT_REQUESTS})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Save to database every N personas (default: 10)",
    )

    args = parser.parse_args()

    # Run generation
    asyncio.run(generate_personas(
        count=args.count,
        db_path=args.output,
        use_mock=args.mock,
        max_concurrent=args.concurrent,
        batch_size=args.batch_size,
    ))

    return 0


if __name__ == "__main__":
    sys.exit(main())
