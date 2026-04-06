#!/usr/bin/env python3
"""使用真实 AI 接口重建人设库，包含深度背景故事。"""
import asyncio
import argparse
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.persona import Persona
from src.ai_provider.vertex_ai import VertexAIProvider


# Default concurrency limit for API calls
DEFAULT_MAX_CONCURRENT_REQUESTS = 5


async def generate_single_persona(
    factory: PersonaFactory,
    index: int,
    semaphore: asyncio.Semaphore,
) -> Optional[Persona]:
    """Generate a single persona with concurrency control.

    Args:
        factory: PersonaFactory instance
        index: Persona index (1-based)
        semaphore: Semaphore for concurrency control

    Returns:
        Generated persona or None on failure
    """
    async with semaphore:
        try:
            # Generate base persona with logic
            persona = factory.generate_with_logic(index)

            # Enrich with AI
            enriched = await factory.enrich_persona(persona)

            return enriched
        except Exception as e:
            print(f"  [{index}] 错误：{e}")
            return None


async def rebuild_personas(
    count: int = 100,
    db_path: str = "./data/personas.db",
    backup: bool = True,
    max_concurrent: int = DEFAULT_MAX_CONCURRENT_REQUESTS,
    batch_size: int = 10,
):
    """使用真实 AI 接口生成 personas 并保存到数据库。

    Args:
        count: 生成的人设数量
        db_path: SQLite 数据库路径
        backup: 是否备份旧数据库
        max_concurrent: Maximum concurrent AI API calls (default: 5)
        batch_size: Save to database every N successful generations (default: 10)
    """
    # 加载配置
    config = load_config()

    # 创建输出目录
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # 备份旧数据库
    db_file = Path(db_path)
    if db_file.exists() and backup:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = db_file.with_suffix(f".db.bak_{timestamp}")
        db_file.rename(backup_path)
        print(f"已备份旧数据库到：{backup_path}")

    # 创建 AI Provider
    print(f"初始化 Vertex AI Provider (model: {config.ai.model})...")
    print(f"  连接池大小：{config.ai.connection_pool_size}")
    print(f"  最大并发请求：{max_concurrent}")
    ai_provider = VertexAIProvider(
        project_id=config.ai.project_id,
        model=config.ai.model,
        fallback_model=config.ai.fallback_model,
        location=config.ai.location,
        max_retries=config.ai.max_retries,
        initial_retry_delay=config.ai.initial_retry_delay,
        max_retry_delay=config.ai.max_retry_delay,
        retry_exponential_base=config.ai.retry_exponential_base,
        request_timeout=config.ai.request_timeout,
        connection_pool_size=config.ai.connection_pool_size,
        connection_pool_timeout=config.ai.connection_pool_timeout,
    )

    factory = PersonaFactory(ai_provider)

    # 生成人设
    print(f"\n开始生成 {count} 个人设...")
    print(f"并行度：{max_concurrent} 个并发请求")
    print("=" * 60)

    personas: list[Persona] = []
    success_count = 0
    error_count = 0

    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(max_concurrent)

    # Generate personas in parallel
    tasks = [
        generate_single_persona(factory, i, semaphore)
        for i in range(1, count + 1)
    ]

    # Process tasks as they complete
    import time
    start_time = time.time()

    for i, task in enumerate(asyncio.as_completed(tasks), 1):
        result = await task
        if result:
            personas.append(result)
            success_count += 1
            print(f"[{i}/{count}] ✓ {result.name} | {result.country} | {result.occupation} | {result.education}")

            # Save in batches to avoid data loss
            if len(personas) % batch_size == 0:
                with PersonaRepository(db_path) as repo:
                    repo.save_many(personas[-batch_size:])
                print(f"  -> 已保存 {len(personas)} 个到数据库")
        else:
            error_count += 1

    elapsed = time.time() - start_time

    # 最终保存
    print("\n" + "=" * 60)
    print(f"保存最终结果...")

    with PersonaRepository(db_path) as repo:
        # Ensure all personas are saved
        repo.save_many(personas)
        total = repo.count()
        print(f"数据库现在包含 {total} 个人设")

        # 验证多样性
        print("\n多样性检查：抽取 8 个人设...")
        drawn = repo.draw(count=8, ensure_diversity=True)
        countries = set(p.country for p in drawn)
        occupations = set(p.occupation for p in drawn)
        print(f"  来自 {len(countries)} 个不同国家：{', '.join(sorted(countries))}")
        print(f"  涵盖 {len(occupations)} 种不同职业：{', '.join(sorted(occupations))}")

        # 展示一个完整示例
        print("\n完整人设示例：")
        p = drawn[0]
        print(f"  姓名：{p.name}")
        print(f"  国家：{p.country}")
        print(f"  职业：{p.occupation}")
        print(f"  教育：{p.education}")
        print(f"  经济状况：{p.economic_status}")
        print(f"  背景故事：{p.background_story[:100]}...")
        print(f"  童年环境：{p.childhood_environment[:50]}...")
        print(f"  家庭背景：{p.family_background[:50]}...")
        print(f"  最开心回忆：{p.happiest_memory[:50]}...")
        print(f"  未实现梦想：{p.unfulfilled_dream[:50]}...")

    print(f"\n生成完成!")
    print(f"  成功：{success_count}/{count}")
    print(f"  失败：{error_count}/{count}")
    print(f"  耗时：{elapsed:.1f} 秒 (平均 {elapsed/count:.2f} 秒/人设)")

    return 0


def main():
    """主入口。"""
    parser = argparse.ArgumentParser(description="使用真实 AI 接口重建人设库")
    parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="生成的人设数量 (default: 100)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./data/personas.db",
        help="输出数据库路径 (default: ./data/personas.db)",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="不备份旧数据库",
    )
    parser.add_argument(
        "--concurrent",
        type=int,
        default=DEFAULT_MAX_CONCURRENT_REQUESTS,
        help=f"最大并发请求数 (default: {DEFAULT_MAX_CONCURRENT_REQUESTS})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="每生成 N 个保存一次数据库 (default: 10)",
    )

    args = parser.parse_args()

    return asyncio.run(rebuild_personas(
        count=args.count,
        db_path=args.output,
        backup=not args.no_backup,
        max_concurrent=args.concurrent,
        batch_size=args.batch_size,
    ))


if __name__ == "__main__":
    sys.exit(main())
