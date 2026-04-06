#!/usr/bin/env python3
"""Test persona generation for comprehensive logical consistency."""
from src.persona_factory import PersonaFactory
from src.ai_provider.mock_ai import MockAIProvider
from collections import Counter

# Create factory with mock AI
factory = PersonaFactory(MockAIProvider())

# Generate 50 personas and verify logical consistency
print('测试综合逻辑一致性（职业↔经济状况、职业↔职级、年龄↔职级）...')
print('=' * 120)

inconsistencies = []
all_personas = []

for i in range(1, 51):
    persona = factory.generate_with_logic(i)
    all_personas.append(persona)

    # Check for logical inconsistencies
    occ = persona.occupation
    econ = persona.economic_status
    job_level = persona.job_level
    age = persona.age_group

    # 1. 职业 ↔ 经济状况约束
    if occ in ['警察', '消防员', '军人', '狱警', '边检人员', '安检员', '救生员', '图书管理员', '博物馆讲解员']:
        if econ == '超高净值':
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (公职不能是超高净值)')

    if occ in ['清洁工', '搬运工', '餐厅服务员', '酒店前台', '零售店员', '保安', '家政佣人', '宾馆保洁']:
        if econ in ['高收入', '超高净值']:
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (基础服务不能是高收入/超高净值)')

    if occ in ['工厂流水线工人', '建筑工人', '农民', '矿工', '伐木工', '船员']:
        if econ == '超高净值':
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (体力劳动不能是超高净值)')

    if occ == '流浪汉':
        if econ != '贫困线以下':
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (流浪汉只能是贫困线以下)')

    if occ == '囚犯':
        if econ not in ['贫困线以下', '中低收入']:
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (囚犯只能是贫困/中低收入)')

    if occ in ['快递员', '外卖员', '司机']:
        if econ in ['高收入', '超高净值']:
            inconsistencies.append(f'{persona.name}: {occ} + {econ} (配送职业不能是高收入/超高净值)')

    # 2. 职业 ↔ 职级约束
    blue_collar_low_levels = ['清洁工', '搬运工', '农民', '流浪汉', '家政佣人', '宾馆保洁', '帮厨']
    if occ in blue_collar_low_levels:
        if job_level in ['总监', '副总裁', 'C-level']:
            inconsistencies.append(f'{persona.name}: {occ} + {job_level} (体力劳动不能有高管职级)')

    service_low_levels = ['餐厅服务员', '酒店前台', '零售店员', '保安', '停车场管理员', '电影院服务员']
    if occ in service_low_levels:
        if job_level in ['副总裁', 'C-level']:
            inconsistencies.append(f'{persona.name}: {occ} + {job_level} (基础服务业不能有高管职级)')

    # 3. 年龄 ↔ 职级约束（宽松检查）
    if age == '18-25 岁':
        if job_level in ['C-level', '副总裁']:
            inconsistencies.append(f'{persona.name}: {age} + {job_level} (18-25 岁不可能是高管)')

# Print summary
print(f'生成完成！发现 {len(inconsistencies)} 个逻辑不一致的组合:')
print()

if inconsistencies:
    for item in inconsistencies:
        print(f'  ✗ {item}')
else:
    print('  ✓ 所有 50 个人设都符合逻辑约束!')

# Show distribution
print()
print('=' * 120)
print('职级分布示例（按职业类型）:')

# Group occupations by category
categories = {
    '体力劳动': ['清洁工', '搬运工', '工厂流水线工人', '建筑工人', '农民'],
    '基础服务': ['餐厅服务员', '酒店前台', '零售店员', '保安'],
    '专业职业': ['医生', '软件工程师', '会计', '教师', '工程师'],
    '特殊': ['流浪汉', '囚犯', '退休', '学生'],
}

for category, occupations in categories.items():
    level_dist = [(p.occupation, p.job_level) for p in all_personas if p.occupation in occupations]
    if level_dist:
        print(f'\n{category}:')
        for occ, level in level_dist[:10]:
            print(f'  {occ}: {level}')

print()
print('前 10 个人设详情:')
for p in all_personas[:10]:
    print(f'  {p.name} ({p.age_group}): {p.occupation} | {p.economic_status} | {p.job_level}')
