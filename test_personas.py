#!/usr/bin/env python3
"""Test persona generation for logical consistency."""
from src.persona_factory import PersonaFactory
from src.ai_provider.mock_ai import MockAIProvider
from collections import Counter

# Create factory with mock AI
factory = PersonaFactory(MockAIProvider())

# Generate 50 personas and verify logical consistency
print('使用修复后的逻辑生成 50 个人设...')
print('=' * 100)

inconsistencies = []
all_personas = []

for i in range(1, 51):
    persona = factory.generate_with_logic(i)
    all_personas.append(persona)

    # Check for logical inconsistencies
    occ = persona.occupation
    econ = persona.economic_status

    # Define all constraints
    is_inconsistent = False
    reason = ''

    # 公职/固定工资职业不能是超高净值
    if occ in ['警察', '消防员', '军人', '狱警', '边检人员', '安检员', '救生员', '图书管理员', '博物馆讲解员']:
        if econ == '超高净值':
            is_inconsistent = True
            reason = '公职不能是超高净值'

    # 基础服务业不能有高收入/超高净值
    if occ in ['清洁工', '搬运工', '餐厅服务员', '酒店前台', '零售店员', '保安', '家政佣人', '宾馆保洁']:
        if econ in ['高收入', '超高净值']:
            is_inconsistent = True
            reason = '基础服务不能是高收入/超高净值'

    # 体力劳动不能是超高净值
    if occ in ['工厂流水线工人', '建筑工人', '农民', '矿工', '伐木工', '船员']:
        if econ == '超高净值':
            is_inconsistent = True
            reason = '体力劳动不能是超高净值'

    # 特殊职业
    if occ == '流浪汉':
        if econ != '贫困线以下':
            is_inconsistent = True
            reason = '流浪汉只能是贫困线以下'

    if occ == '囚犯':
        if econ not in ['贫困线以下', '中低收入']:
            is_inconsistent = True
            reason = '囚犯只能是贫困/中低收入'

    # 快递员/外卖员不能是高收入/超高净值
    if occ in ['快递员', '外卖员', '司机']:
        if econ in ['高收入', '超高净值']:
            is_inconsistent = True
            reason = '配送职业不能是高收入/超高净值'

    if is_inconsistent:
        inconsistencies.append((persona, reason))

# Print summary
print(f'生成完成！发现 {len(inconsistencies)} 个逻辑不一致的组合:')
print()

if inconsistencies:
    for p, reason in inconsistencies:
        print(f'  ✗ {p.name} | {p.occupation} + {p.economic_status} - {reason}')
else:
    print('  ✓ 所有 50 个人设都符合逻辑约束!')

# Show distribution
print()
print('=' * 100)
print('经济状况分布:')
econ_counts = Counter(p.economic_status for p in all_personas)
for status, count in sorted(econ_counts.items()):
    print(f'  {status}: {count} 人')

print()
print('职业类型示例（前 20 个）:')
for p in all_personas[:20]:
    print(f'  {p.name} ({p.country}): {p.occupation} | {p.economic_status}')
