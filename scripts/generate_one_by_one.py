#!/usr/bin/env python3
"""Generate personas one by one with immediate save."""
import asyncio
import time
from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.ai_provider.vertex_ai import VertexAIProvider


async def main():
    db_path = './data/personas.db'
    total_target = 100

    config = load_config()
    provider = VertexAIProvider(
        project_id=config.ai.project_id,
        model=config.ai.model,
        fallback_model=config.ai.fallback_model,
        location=config.ai.location,
        max_retries=config.ai.max_retries,
    )
    factory = PersonaFactory(provider)

    print(f'= 开始生成 {total_target} 个 persona（逐个生成模式）=\n')
    start_time = time.time()

    with PersonaRepository(db_path) as repo:
        for i in range(1, total_target + 1):
            try:
                persona = factory.generate_random(i)
                enriched = await factory.enrich_persona(persona)
                repo.save(enriched)

                story_len = len(enriched.background_story)
                quality = "高" if story_len > 200 else "中" if story_len > 100 else "低"
                print(f'[{i}/{total_target}] {enriched.name} ({enriched.country}, {enriched.occupation}) - 故事：{story_len} chars (质量：{quality})')
            except Exception as e:
                print(f'[{i}/{total_target}] Error: {e}')
                continue

    elapsed = time.time() - start_time
    print(f'\n完成！总耗时 {elapsed:.1f} 秒 ({elapsed/total_target:.2f}s/persona)')

    # Final stats
    with PersonaRepository(db_path) as repo:
        total = repo.count()
        print(f'数据库共有 {total} 个 persona')

        # Check story quality
        all_personas = repo.get_all()
        stories = [len(p.background_story) for p in all_personas]
        high_quality = sum(1 for s in stories if s > 200)
        print(f'高质量故事 (>200 字符): {high_quality} ({high_quality/len(stories)*100:.1f}%)')


if __name__ == "__main__":
    asyncio.run(main())
