"""
Persona 约束逻辑测试

生成 100 个 persona 并验证所有约束：
- 年龄 ↔ 职业
- 教育 ↔ 职业
- 教育 ↔ 职级
- 职业 ↔ 经济状况
- 职业 ↔ 职级

验收标准：
- 100 个测试 persona 中逻辑不一致 < 1%
- 无明显不合理组合（如 65 岁运动员、小学学历 C-level）
"""
import sys
import os

# 添加 src 到路径
src_path = os.path.join(os.path.dirname(__file__), 'src')
if src_path not in sys.path:
    sys.path.insert(0, src_path)

from persona_factory import PersonaFactory
from ai_provider.base import AIProvider


class MockAIProvider(AIProvider):
    """用于测试的 Mock AI Provider"""
    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return ""

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return ""

    async def generate_background(self, persona_data: dict) -> dict:
        return {}


def validate_age_occupation_constraint(age_group: str, occupation: str) -> bool:
    """验证年龄 ↔ 职业约束"""
    HIGH_PHYSICAL_DEMAND_OCCUPATIONS = [
        "运动员", "消防员", "建筑工人", "矿工", "伐木工", "搬运工",
        "警察", "军人", "救生员", "工厂流水线工人", "农民",
        "船员", "外卖员", "快递员",
    ]

    # 65 岁以上不应从事高体力职业
    if age_group == "65 岁以上" and occupation in HIGH_PHYSICAL_DEMAND_OCCUPATIONS:
        return False

    # 18-25 岁不应是退休/流浪汉/囚犯
    if age_group == "18-25 岁" and occupation in ["退休", "流浪汉", "囚犯"]:
        return False

    return True


def validate_education_occupation_constraint(education: str, occupation: str) -> bool:
    """验证教育 ↔ 职业约束"""
    PROFESSIONAL_OCCUPATIONS = [
        "医生", "律师", "软件工程师", "建筑工程师", "机械工程师", "电气工程师",
        "化工工程师", "环境工程师", "教师", "会计", "药剂师", "理疗师",
        "验光师", "护士",
    ]

    # 小学/初中学历不应从事专业职业
    if education in ["小学及以下", "初中"] and occupation in PROFESSIONAL_OCCUPATIONS:
        return False

    return True


def validate_education_job_level_constraint(education: str, job_level: str) -> bool:
    """验证教育 ↔ 职级约束"""
    # 小学/初中学历不应是总监、C-level
    if education in ["小学及以下", "初中"] and job_level in ["总监", "副总裁", "C-level"]:
        return False

    # 高中/中专学历不应是 C-level
    if education == "高中/中专" and job_level == "C-level":
        return False

    return True


def validate_occupation_economic_constraint(occupation: str, economic_status: str) -> bool:
    """验证职业 ↔ 经济状况约束"""
    # 流浪汉/无业/囚犯不应是高收入/超高净值
    POOR_OCCUPATIONS = ["流浪汉", "无业", "囚犯"]
    if occupation in POOR_OCCUPATIONS and economic_status in ["高收入", "超高净值"]:
        return False

    # 企业家/CEO/投资人不应是贫困线以下
    RICH_ONLY_OCCUPATIONS = ["企业家", "CEO", "投资人"]
    if occupation in RICH_ONLY_OCCUPATIONS and economic_status == "贫困线以下":
        return False

    # 公职人员不应是超高净值
    PUBLIC_SERVANT_OCCUPATIONS = ["警察", "消防员", "军人", "狱警", "教师"]
    if occupation in PUBLIC_SERVANT_OCCUPATIONS and economic_status == "超高净值":
        return False

    return True


def validate_occupation_job_level_constraint(occupation: str, job_level: str) -> bool:
    """验证职业 ↔ 职级约束"""
    # 基础体力劳动不应是高管
    LABOR_OCCUPATIONS = [
        "清洁工", "搬运工", "工厂流水线工人", "建筑工人", "农民",
        "矿工", "伐木工", "船员", "餐厅服务员", "酒店前台", "零售店员",
        "保安", "家政佣人", "宾馆保洁", "外卖员", "快递员", "司机",
    ]
    EXECUTIVE_LEVELS = ["总监", "副总裁", "C-level"]
    if occupation in LABOR_OCCUPATIONS and job_level in EXECUTIVE_LEVELS:
        return False

    return True


def run_tests(num_personas: int = 100):
    """运行约束测试"""
    print(f"\n{'='*60}")
    print(f"开始生成并验证 {num_personas} 个 persona")
    print(f"{'='*60}\n")

    factory = PersonaFactory(MockAIProvider())

    # 统计结果
    total_personas = num_personas
    violations = {
        "age_occupation": [],
        "education_occupation": [],
        "education_job_level": [],
        "occupation_economic": [],
        "occupation_job_level": [],
    }

    all_personas = []

    for i in range(num_personas):
        persona = factory.generate_with_logic(i + 1)
        all_personas.append(persona)

        # 验证约束
        if not validate_age_occupation_constraint(persona.age_group, persona.occupation):
            violations["age_occupation"].append({
                "id": persona.id,
                "age_group": persona.age_group,
                "occupation": persona.occupation,
            })

        if not validate_education_occupation_constraint(persona.education, persona.occupation):
            violations["education_occupation"].append({
                "id": persona.id,
                "education": persona.education,
                "occupation": persona.occupation,
            })

        if not validate_education_job_level_constraint(persona.education, persona.job_level):
            violations["education_job_level"].append({
                "id": persona.id,
                "education": persona.education,
                "job_level": persona.job_level,
            })

        if not validate_occupation_economic_constraint(persona.occupation, persona.economic_status):
            violations["occupation_economic"].append({
                "id": persona.id,
                "occupation": persona.occupation,
                "economic_status": persona.economic_status,
            })

        if not validate_occupation_job_level_constraint(persona.occupation, persona.job_level):
            violations["occupation_job_level"].append({
                "id": persona.id,
                "occupation": persona.occupation,
                "job_level": persona.job_level,
            })

    # 打印报告
    print(f"测试结果报告")
    print(f"{'='*60}\n")

    print(f"生成 persona 总数：{total_personas}")
    print()

    # 各类违规统计
    total_violations = sum(len(v) for v in violations.values())

    print("约束验证结果：")
    print(f"-"*60)

    print(f"\n1. 年龄 ↔ 职业约束")
    print(f"   违规数量：{len(violations['age_occupation'])}")
    if violations['age_occupation']:
        print(f"   违规详情：")
        for v in violations['age_occupation'][:5]:  # 只显示前 5 个
            print(f"   - ID {v['id']}: {v['age_group']} + {v['occupation']}")

    print(f"\n2. 教育 ↔ 职业约束")
    print(f"   违规数量：{len(violations['education_occupation'])}")
    if violations['education_occupation']:
        print(f"   违规详情：")
        for v in violations['education_occupation'][:5]:
            print(f"   - ID {v['id']}: {v['education']} + {v['occupation']}")

    print(f"\n3. 教育 ↔ 职级约束")
    print(f"   违规数量：{len(violations['education_job_level'])}")
    if violations['education_job_level']:
        print(f"   违规详情：")
        for v in violations['education_job_level'][:5]:
            print(f"   - ID {v['id']}: {v['education']} + {v['job_level']}")

    print(f"\n4. 职业 ↔ 经济状况约束")
    print(f"   违规数量：{len(violations['occupation_economic'])}")
    if violations['occupation_economic']:
        print(f"   违规详情：")
        for v in violations['occupation_economic'][:5]:
            print(f"   - ID {v['id']}: {v['occupation']} + {v['economic_status']}")

    print(f"\n5. 职业 ↔ 职级约束")
    print(f"   违规数量：{len(violations['occupation_job_level'])}")
    if violations['occupation_job_level']:
        print(f"   违规详情：")
        for v in violations['occupation_job_level'][:5]:
            print(f"   - ID {v['id']}: {v['occupation']} + {v['job_level']}")

    print()
    print(f"{'='*60}")
    print(f"总违规数量：{total_violations}")
    violation_rate = total_violations / total_personas * 100
    print(f"违规率：{violation_rate:.2f}%")
    print(f"验收标准：< 1%")

    if violation_rate < 1.0:
        print(f"\n[通过] 验收标准达成！")
    else:
        print(f"\n[未通过] 违规率超过 1%，需要改进约束逻辑")

    print(f"{'='*60}\n")

    # 打印统计数据
    print("补充统计：")
    print(f"-"*60)

    # 年龄段分布
    age_dist = {}
    for p in all_personas:
        age_dist[p.age_group] = age_dist.get(p.age_group, 0) + 1
    print("\n年龄段分布：")
    for age, count in sorted(age_dist.items()):
        print(f"  {age}: {count} ({count/total_personas*100:.1f}%)")

    # 教育分布
    edu_dist = {}
    for p in all_personas:
        edu_dist[p.education] = edu_dist.get(p.education, 0) + 1
    print("\n教育水平分布：")
    for edu, count in sorted(edu_dist.items()):
        print(f"  {edu}: {count} ({count/total_personas*100:.1f}%)")

    # 职级分布
    level_dist = {}
    for p in all_personas:
        level_dist[p.job_level] = level_dist.get(p.job_level, 0) + 1
    print("\n职级分布：")
    for level, count in sorted(level_dist.items()):
        print(f"  {level}: {count} ({count/total_personas*100:.1f}%)")

    return {
        "total": total_personas,
        "violations": violations,
        "total_violations": total_violations,
        "violation_rate": violation_rate,
        "passed": violation_rate < 1.0,
    }


if __name__ == "__main__":
    result = run_tests(100)

    # 如果失败，退出码为 1
    sys.exit(0 if result["passed"] else 1)
