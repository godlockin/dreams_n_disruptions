#!/usr/bin/env python3
"""Fill missing persona by ID."""
import asyncio
import sys
from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.ai_provider.vertex_ai import VertexAIProvider


def main():
    db_path = './data/personas.db'
    missing_id = 24

    print(f'= 补充生成缺失的 persona #{missing_id} =\n')

    config = load_config()
    provider = VertexAIProvider(
        project_id=config.ai.project_id,
        model=config.ai.model,
        fallback_model=config.ai.fallback_model,
        location=config.ai.location,
        max_retries=config.ai.max_retries,
    )
    factory = PersonaFactory(provider)

    with PersonaRepository(db_path) as repo:
        # Check if already exists
        existing = repo.get_by_id(missing_id)
        if existing:
            print(f'Persona #{missing_id} 已存在：{existing.name} ({existing.country}, {existing.occupation})')
            return

        # Generate new persona
        try:
            persona = factory.generate_random(missing_id)
            enriched = asyncio.run(factory.enrich_persona(persona))
            repo.save(enriched)

            story_len = len(enriched.background_story)
            quality = "高" if story_len > 200 else "中" if story_len > 100 else "低"
            print(f'[{missing_id}] {enriched.name} ({enriched.country}, {enriched.occupation}) - 故事：{story_len} chars (质量：{quality})')
            print(f'\n完成！缺失的 persona 已补充生成。')
        except Exception as e:
            print(f'Error: {e}')
            sys.exit(1)

    # Final count
    with PersonaRepository(db_path) as repo:
        total = repo.count()
        print(f'数据库现在共有 {total} 个 persona')


if __name__ == "__main__":
    main()
