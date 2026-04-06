#!/usr/bin/env python3
"""Verify game output personas."""
import json

with open('output/game_20260403_235824.json') as f:
    data = json.load(f)

print('游戏使用的 8 位玩家:')
print('=' * 120)

inconsistencies = []
for i, p in enumerate(data['intro']['personas'], 1):
    occ, econ, job_level = p['occupation'], p['economic_status'], p.get('job_level', 'N/A')
    issue = '✓'

    # Check 职业 ↔ 经济状况
    if occ in ['警察', '消防员', '军人'] and econ == '超高净值':
        issue = '✗ 公职不能超高净值'
        inconsistencies.append(f'{p["name"]}: {occ} + {econ}')
    elif occ == '流浪汉' and econ != '贫困线以下':
        issue = '✗ 流浪汉必须贫困'
        inconsistencies.append(f'{p["name"]}: {occ} + {econ}')
    elif occ in ['清洁工', '餐厅服务员', '酒店前台', '零售店员', '保安'] and econ in ['高收入', '超高净值']:
        issue = '✗ 基础服务不能高收入'
        inconsistencies.append(f'{p["name"]}: {occ} + {econ}')
    elif occ in ['快递员', '外卖员', '司机'] and econ in ['高收入', '超高净值']:
        issue = '✗ 配送不能高收入'
        inconsistencies.append(f'{p["name"]}: {occ} + {econ}')
    elif occ in ['工厂流水线工人', '建筑工人', '农民'] and econ == '超高净值':
        issue = '✗ 体力劳动不能超高净值'
        inconsistencies.append(f'{p["name"]}: {occ} + {econ}')

    # Check 职业 ↔ 职级
    if occ in ['清洁工', '搬运工', '农民', '流浪汉'] and job_level in ['总监', '副总裁', 'C-level']:
        issue = '✗ 体力劳动不能有高管职级'
        inconsistencies.append(f'{p["name"]}: {occ} + {job_level}')

    print(f'{i}. {p["name"]} ({p["country"]}) - {occ} | {econ} | {job_level} {issue}')

print('=' * 120)
if inconsistencies:
    print(f'发现 {len(inconsistencies)} 个逻辑不一致:')
    for item in inconsistencies:
        print(f'  {item}')
else:
    print('✓ 所有 8 位玩家都符合逻辑约束!')

# Show background story quality
print()
print('背景故事质量检查:')
for i, p in enumerate(data['intro']['personas'][:3], 1):
    story = p.get('background_story', '')[:100] if p.get('background_story') else 'N/A'
    print(f'  {i}. {p["name"]}: {story}...')
