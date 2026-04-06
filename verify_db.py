#!/usr/bin/env python3
"""Verify regenerated personas database."""
from src.persona_repository import PersonaRepository

with PersonaRepository('./data/personas.db') as repo:
    total = repo.count()
    print(f'数据库包含：{total} 个人设')

    # 抽取 8 个检查
    drawn = repo.draw(count=8, ensure_diversity=True)
    print('\n抽取的 8 个人设:')
    print('=' * 80)

    inconsistencies = []
    for p in drawn:
        occ, econ = p.occupation, p.economic_status
        issue = ''

        # Check constraints
        if occ in ['警察', '消防员', '军人'] and econ == '超高净值':
            issue = '✗ 逻辑矛盾'
            inconsistencies.append(f'{p.name}: {occ} + {econ}')
        elif occ == '流浪汉' and econ != '贫困线以下':
            issue = '✗ 逻辑矛盾'
            inconsistencies.append(f'{p.name}: {occ} + {econ}')
        elif occ in ['清洁工', '餐厅服务员'] and econ in ['高收入', '超高净值']:
            issue = '✗ 逻辑矛盾'
            inconsistencies.append(f'{p.name}: {occ} + {econ}')
        else:
            issue = '✓'

        print(f'{issue} {p.name} | {p.country} | {p.occupation} | {p.economic_status}')

    print('=' * 80)
    if inconsistencies:
        print(f'发现 {len(inconsistencies)} 个逻辑不一致')
    else:
        print('✓ 所有抽取的人设都符合逻辑约束')
