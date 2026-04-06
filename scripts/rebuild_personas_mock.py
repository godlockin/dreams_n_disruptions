#!/usr/bin/env python3
"""使用 Mock AI 重建人设库进行测试。"""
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
from src.ai_provider.mock_ai import MockAIProvider


DEFAULT_MAX_CONCURRENT_REQUESTS = 10


async def generate_single_persona(
    factory: PersonaFactory,
    index: int,
    semaphore: asyncio.Semaphore,
) -> Optional[Persona]:
    """Generate a single persona with concurrency control."""
    async with semaphore:
        try:
            persona = factory.generate_with_logic(index)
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
    """使用 Mock AI 生成 personas 并保存到数据库。"""
    config = load_config()
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # 备份旧数据库
    db_file = Path(db_path)
    if db_file.exists() and backup:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = db_file.with_suffix(f".db.bak_{timestamp}")
        db_file.rename(backup_path)
        print(f"已备份旧数据库到：{backup_path}")

    # 创建 Mock AI Provider
    print(f"初始化 Mock AI Provider...")
    print(f"  最大并发请求：{max_concurrent}")
    ai_provider = MockAIProvider()
    factory = PersonaFactory(ai_provider)

    print(f"\n开始生成 {count} 个人设...")
    print(f"并行度：{max_concurrent} 个并发请求")
    print("=" * 60)

    personas: list[Persona] = []
    success_count = 0
    error_count = 0

    semaphore = asyncio.Semaphore(max_concurrent)

    tasks = [
        generate_single_persona(factory, i, semaphore)
        for i in range(1, count + 1)
    ]

    import time
    start_time = time.time()

    for i, task in enumerate(asyncio.as_completed(tasks), 1):
        result = await task
        if result:
            personas.append(result)
            success_count += 1
            print(f"[{i}/{count}] ✓ {result.name} | {result.country} | {result.occupation} | {result.economic_status}")

            if len(personas) % batch_size == 0:
                with PersonaRepository(db_path) as repo:
                    repo.save_many(personas[-batch_size:])
                print(f"  -> 已保存 {len(personas)} 个到数据库")
        else:
            error_count += 1

    elapsed = time.time() - start_time

    print("\n" + "=" * 60)
    print(f"保存最终结果...")

    with PersonaRepository(db_path) as repo:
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

        # 验证逻辑一致性
        print("\n逻辑一致性检查:")
        inconsistencies = []
        for p in drawn:
            occ, econ = p.occupation, p.economic_status
            if occ in ['警察', '消防员', '军人'] and econ == '超高净值':
                inconsistencies.append(f"{p.name}: {occ} + {econ}")
            if occ == '流浪汉' and econ != '贫困线以下':
                inconsistencies.append(f"{p.name}: {occ} + {econ}")
        
        if inconsistencies:
            print(f"  ✗ 发现 {len(inconsistencies)} 个不一致:")
            for item in inconsistencies:
                print(f"    {item}")
        else:
            print("  ✓ 所有抽取的人设都符合逻辑约束")

        # 展示一个完整示例
        print("\n完整人设示例:")
        p = drawn[0]
        print(f"  姓名：{p.name}")
        print(f"  国家：{p.country}")
        print(f"  职业：{p.occupation}")
        print(f"  经济状况：{p.economic_status}")
        print(f"  教育：{p.education}")

    print(f"\n生成完成!")
    print(f"  成功：{success_count}/{count}")
    print(f"  失败：{error_count}/{count}")
    print(f"  耗时：{elapsed:.1f} 秒 (平均 {elapsed/count:.2f} 秒/人设)")

    return 0


def main():
    parser = argparse.ArgumentParser(description="使用 Mock AI 重建人设库")
    parser.add_argument("--count", type=int, default=100, help="生成的人设数量")
    parser.add_argument("--output", type=str, default="./data/personas.db", help="输出数据库路径")
    parser.add_argument("--no-backup", action="store_true", help="不备份旧数据库")
    parser.add_argument("--concurrent", type=int, default=DEFAULT_MAX_CONCURRENT_REQUESTS, help="最大并发请求数")
    parser.add_argument("--batch-size", type=int, default=10, help="每生成 N 个保存一次")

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
