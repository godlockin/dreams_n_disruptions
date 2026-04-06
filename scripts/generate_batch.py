#!/usr/bin/env python3
"""Generate personas in batches with progress output."""
import asyncio
import time
from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.ai_provider.vertex_ai import VertexAIProvider


async def generate_batch(start: int, count: int, db_path: str) -> int:
    """Generate a batch of personas and save immediately."""
    config = load_config()
    provider = VertexAIProvider(
        project_id=config.ai.project_id,
        model=config.ai.model,
        fallback_model=config.ai.fallback_model,
        location=config.ai.location,
        max_retries=config.ai.max_retries,
    )
    factory = PersonaFactory(provider)

    saved = 0
    with PersonaRepository(db_path) as repo:
        for i in range(start, start + count):
            try:
                persona = factory.generate_random(i)
                enriched = await factory.enrich_persona(persona)
                repo.save(enriched)
                saved += 1
                print(f'  [{saved}] {enriched.name} ({enriched.country}, {enriched.occupation}) - story: {len(enriched.background_story)} chars')
            except Exception as e:
                print(f'  [{i}] Error: {e}')
                continue
    return saved


async def main():
    db_path = './data/personas.db'
    total_target = 100
    batch_size = 10

    print(f'= 开始生成 {total_target} 个 persona，每批 {batch_size} 个 =\n')
    start_time = time.time()

    for batch in range(0, total_target, batch_size):
        current = batch + 1
        print(f'--- 批次 {batch // batch_size + 1}: 生成 #{current}-{current + batch_size - 1} ---')
        saved = await generate_batch(current, batch_size, db_path)
        print(f'-> 本批保存 {saved} 个\n')

    elapsed = time.time() - start_time
    print(f'\n完成！总耗时 {elapsed:.1f} 秒')

    # Final stats
    with PersonaRepository(db_path) as repo:
        total = repo.count()
        print(f'数据库共有 {total} 个 persona')


if __name__ == "__main__":
    asyncio.run(main())
