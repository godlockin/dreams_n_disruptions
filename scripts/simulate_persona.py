#!/usr/bin/env python3
"""Interactive persona generator with approval workflow.

支持输入：
    - 名人名字：如 "毛泽东"、"Donald Trump"
    - 群体描述：如 "90 后程序员"、"20 年的小朋友"
    - 个人描述：如 "一个 35 岁的单身母亲，在科技公司工作"

Usage:
    # 生成名人
    python scripts/simulate_persona.py --name "毛泽东"

    # 生成特定职业的人
    python scripts/simulate_persona.py --name "张三" --country "中国" --occupation "医生"

    # 根据描述生成
    python scripts/simulate_persona.py --prompt "一个 35 岁的单身母亲，在科技公司工作"

    # 使用真实 AI API
    python scripts/simulate_persona.py --name "马斯克" --provider vertexai
"""
import asyncio
import argparse
import sys
from pathlib import Path
from typing import Optional

from src.config import load_config
from src.persona_repository import PersonaRepository
from src.persona_factory import PersonaFactory
from src.persona import Persona
from src.ai_provider.vertex_ai import VertexAIProvider
from src.ai_provider.mock_ai import MockAIProvider
from src.ai_provider.anthropic_api import AnthropicProvider


async def check_if_celebrity_and_get_info(
    ai_provider,
    name_or_description: str,
) -> tuple[bool, str, Optional[list[dict]]]:
    """Check if input is a celebrity name and get info.

    Returns:
        (is_celebrity, clarified_name, candidate_list)
        - If celebrity: is_celebrity=True, candidates contains possible matches
        - If not celebrity: is_celebrity=False, clarified_name is the description
    """
    system_prompt = """你是一个知识渊博的百科全书助手。你的任务是：
1. 判断用户输入的是否为名人名字
2. 如果是名人，提供该名人的关键信息
3. 如果有重名情况，列出所有可能的候选人

**输出格式**：
- 如果不是名人或只有唯一一个名人匹配，返回纯 JSON 对象
- 如果有多个同名名人，返回包含候选列表的 JSON

**JSON 格式**：
{
    "is_celebrity": true/false,
    "name": "规范名字",
    "description": "如果不是名人，原样返回描述",
    "candidates": [  // 仅在有多位同名名人时返回
        {
            "id": "唯一标识",
            "name": "完整名字",
            "country": "国家",
            "occupation": "职业",
            "birth_era": "年代或生卒年",
            "key_achievement": "主要成就"
        }
    ],
    "single_match": {  // 仅当唯一匹配时返回
        "name": "完整名字",
        "country": "国家",
        "occupation": "职业",
        "birth_era": "年代或生卒年",
        "key_achievements": "主要成就",
        "background_story": "详细生平（200-300 字）"
    }
}"""

    user_message = f"""请分析以下输入：

"{name_or_description}"

1. 这是一个名人名字吗？
2. 如果是，是否有多个同名名人？
3. 请根据历史知识提供准确信息

**注意**：
- 如果是普通描述（如"90 后程序员"），直接标记为非名人
- 如果是名人但有多位同名，请列出所有候选人
- 如果是唯一名人或普通描述，直接返回对应信息

直接返回纯 JSON，不要有任何其他文字："""

    try:
        import json

        response = await ai_provider.generate_async(
            system_prompt,
            user_message,
            max_tokens=3000,
            temperature=0.5
        )

        # Clean up response
        response = response.strip()
        import re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)

        data = json.loads(response)

        is_celebrity = data.get('is_celebrity', False)
        candidates = data.get('candidates', [])

        return is_celebrity, data, candidates

    except Exception as e:
        print(f"Error checking celebrity: {e}")
        return False, {"is_celebrity": False, "description": name_or_description}, []


async def generate_celebrity_persona(
    ai_provider,
    celebrity_name: str,
    target_id: Optional[int] = None,
) -> Optional[Persona]:
    """Generate persona for a known celebrity.

    Args:
        ai_provider: AI provider instance
        celebrity_name: Name of the celebrity
        target_id: Optional specific ID to assign

    Returns:
        Generated Persona or None
    """
    system_prompt = f"""你是一位传记作家和历史学家。你的任务是为以下名人生成详细、准确的人物档案。

**重要**：所有信息必须基于历史事实，不能虚构。

**输出格式要求**：
- **必须且只能返回纯 JSON 格式**
- **不要有任何开场白、解释、说明文字**
- **不要使用 ```json 或 ``` 包裹**
- **直接以 {{ 开头，以 }} 结尾**

**必需的 JSON 字段**（所有字段都是必需的）：
{{
    "name": "{celebrity_name}",
    "country": "国家（字符串）",
    "gender": "性别：男/女（字符串）",
    "age_group": "根据其生平选择年龄段：18-25 岁/26-35 岁/36-50 岁/51-65 岁/65 岁以上（字符串）",
    "occupation": "主要职业（字符串）",
    "economic_status": "经济状况：贫困线以下/中低收入/中产阶级/高收入/超高净值（字符串）",
    "political_leaning": "政治倾向：保守主义/温和保守/中立/无党派/温和进步/进步主义/自由意志主义（字符串）",
    "tech_attitude": "技术态度（根据其时代和成就判断）（字符串）",
    "education": "教育水平（字符串）",
    "hometown": "家乡城市/地区（字符串）",
    "work_experience": "工作年限（字符串）",
    "experience_level": "经验水平（字符串）",
    "job_level": "职级（字符串）",
    "professional_skills": ["技能 1", "技能 2", ...]（数组）",
    "background_story": "详细的生平故事（300-500 字，包含具体地名、事件、成就、历史背景）（字符串）",
    "core_values": "核心价值观（字符串）",
    "mbti": "推测的 MBTI 类型（字符串）",
    "personality_traits": "性格特征（字符串）",
    "relationship_status": "感情状况（字符串）"
}}

直接返回纯 JSON。"""

    user_message = f"""请为{celebrity_name}生成完整的人物档案。

要求：
1. 所有信息基于历史事实
2. 背景故事要详细（300-500 字），包含具体地名、事件、成就
3. 体现其历史地位和社会影响
4. 如果已去世，按照其巅峰时期的状态来填写

直接返回纯 JSON，不要有任何其他文字："""

    try:
        import json

        response = await ai_provider.generate_async(
            system_prompt,
            user_message,
            max_tokens=4000,
            temperature=0.5
        )

        # Clean up response
        response = response.strip()
        import re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)

        data = json.loads(response)

        # Validate required fields
        required_fields = {
            'name': celebrity_name,
            'country': '未知',
            'gender': '男',
            'age_group': '51-65 岁',
            'occupation': '未知',
            'economic_status': '中产阶级',
            'political_leaning': '中立/无党派',
            'tech_attitude': '中立接受',
            'education': '大学本科',
            'hometown': '未知',
            'work_experience': '30 年',
            'experience_level': '专家',
            'job_level': '总监',
            'professional_skills': [],
            'background_story': f'{celebrity_name}的详细生平待补充',
            'core_values': '价值观待补充',
            'mbti': 'INTJ',
            'personality_traits': '独特',
            'relationship_status': '已婚'
        }

        for field, default in required_fields.items():
            if field not in data:
                data[field] = default

        if target_id:
            data['id'] = target_id
        else:
            data['id'] = 0

        return Persona.from_dict(data)

    except Exception as e:
        print(f"Error generating celebrity persona: {e}")
        return None


async def generate_persona_by_description(
    ai_provider,
    description: str,
    target_id: Optional[int] = None,
) -> Optional[Persona]:
    """Generate persona based on group description or general prompt.

    Args:
        ai_provider: AI provider instance
        description: Description like "90 后程序员" or "一个 35 岁的单身母亲"
        target_id: Optional specific ID to assign

    Returns:
        Generated Persona or None
    """
    system_prompt = """你是一位专业的人物档案生成器。你的任务是根据用户的描述生成完整、详细的人物档案。

**描述类型**：
1. 群体标签：如"90 后程序员"、"20 年的小朋友"、"退休老人"
2. 个人描述：如"一个 35 岁的单身母亲，在科技公司工作"

**输出格式要求**：
- **必须且只能返回纯 JSON 格式**
- **不要有任何开场白、解释、说明文字**
- **不要使用 ```json 或 ``` 包裹**
- **直接以 { 开头，以 } 结尾**

**必需的 JSON 字段**（所有字段都是必需的）：
{
    "name": "根据描述生成合适的名字（字符串）",
    "country": "国家（字符串）",
    "gender": "性别：男/女（字符串）",
    "age_group": "年龄段（字符串）",
    "occupation": "职业（字符串）",
    "economic_status": "经济状况（字符串）",
    "political_leaning": "政治倾向（字符串）",
    "tech_attitude": "技术态度（字符串）",
    "education": "教育水平（字符串）",
    "hometown": "家乡（字符串）",
    "work_experience": "工作年限（字符串）",
    "experience_level": "经验水平（字符串）",
    "job_level": "职级（字符串）",
    "professional_skills": ["技能 1", "技能 2", ...]（数组）",
    "background_story": "背景故事（150-250 字）（字符串）",
    "core_values": "核心价值观（字符串）",
    "mbti": "MBTI 类型（字符串）",
    "personality_traits": "性格特征（字符串）",
    "relationship_status": "感情状况（字符串）"
}

**群体标签的处理**：
- "90 后"：1990 年代出生，现在约 26-35 岁
- "80 后"：1980 年代出生，现在约 36-50 岁
- "00 后"/"20 年的小朋友"：2000 年后出生，现在约 18-25 岁
- "70 后"：1970 年代出生，现在约 51-65 岁

确保所有字段都符合逻辑一致性。"""

    user_message = f"""请根据以下描述生成一个完整的人物档案：

{description}

**如果是群体标签**（如"90 后程序员"），请生成一个典型的代表人物。
**如果是个人描述**，请根据描述补充完整档案。

直接返回纯 JSON，不要有任何其他文字："""

    try:
        import json

        response = await ai_provider.generate_async(
            system_prompt,
            user_message,
            max_tokens=2500,
            temperature=0.8
        )

        # Clean up response
        response = response.strip()
        import re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)

        data = json.loads(response)

        # Validate required fields
        required_fields = {
            'name': '未命名',
            'country': '中国',
            'gender': '男',
            'age_group': '26-35 岁',
            'occupation': '无业',
            'economic_status': '中产阶级',
            'political_leaning': '中立/无党派',
            'tech_attitude': '中立接受',
            'education': '大学本科',
            'hometown': '未知',
            'work_experience': '5 年',
            'experience_level': '中级',
            'job_level': '普通员工',
            'professional_skills': [],
            'background_story': '背景故事待补充',
            'core_values': '价值观待补充',
            'mbti': 'INTJ',
            'personality_traits': '普通',
            'relationship_status': '单身'
        }

        for field, default in required_fields.items():
            if field not in data:
                data[field] = default

        if target_id:
            data['id'] = target_id
        else:
            data['id'] = 0

        return Persona.from_dict(data)

    except Exception as e:
        print(f"Error generating persona: {e}")
        return None


def display_persona(persona: Persona, index: int = 0) -> None:
    """Display persona in a readable format."""
    prefix = f"[{index}] " if index > 0 else ""

    print(f"\n{prefix}{'=' * 60}")
    print(f"{prefix}姓名：{persona.name}")
    print(f"{prefix}{'=' * 60}")
    print(f"  国家：{persona.country} | 性别：{persona.gender} | 年龄：{persona.age_group}")
    print(f"  职业：{persona.occupation}")
    print(f"  家乡：{persona.hometown or 'N/A'}")
    print(f"  学历：{persona.education or 'N/A'} | MBTI: {persona.mbti or 'N/A'}")
    print(f"  工龄：{persona.work_experience or 'N/A'} | 职级：{persona.job_level or 'N/A'}")
    print(f"  经济：{persona.economic_status} | 政治：{persona.political_leaning} | 技术：{persona.tech_attitude}")

    if persona.professional_skills:
        skills = persona.professional_skills
        if isinstance(skills, str):
            skills = skills.split(',')
        print(f"  技能：{', '.join(skills[:5])}{'...' if len(skills) > 5 else ''}")

    if persona.background_story:
        print(f"\n  背景故事:")
        story = persona.background_story
        if len(story) > 200:
            story = story[:200] + "..."
        print(f"  > {story}")

    if persona.core_values:
        print(f"\n  核心价值观:")
        print(f"  > {persona.core_values}")

    print(f"{prefix}{'=' * 60}")


def prompt_approval() -> str:
    """Prompt user for approval decision."""
    print("\n请选择操作:")
    print("  [a]pprove - 批准并保存到数据库")
    print("  [r]egenerate - 重新生成")
    print("  [e]dit - 编辑字段")
    print("  [q]uit - 放弃并退出")

    while True:
        choice = input("\n你的选择 > ").strip().lower()
        if choice in ['a', 'approve', '批准', 'save', 'yes', 'y']:
            return 'approve'
        elif choice in ['r', 'regenerate', 'retry', 'again', 'n', 'no']:
            return 'regenerate'
        elif choice in ['e', 'edit', 'modify', 'change']:
            return 'edit'
        elif choice in ['q', 'quit', 'exit', 'cancel', 'abort']:
            return 'quit'
        else:
            print("无效输入，请重新输入")


def edit_persona_fields(persona: Persona) -> Persona:
    """Allow user to edit persona fields interactively."""
    import json

    print("\n可编辑字段:")
    editable_fields = [
        'name', 'country', 'gender', 'age_group', 'occupation',
        'economic_status', 'hometown', 'education', 'work_experience',
        'job_level', 'background_story', 'core_values', 'mbti',
        'personality_traits', 'relationship_status'
    ]

    for i, field in enumerate(editable_fields, 1):
        value = getattr(persona, field, 'N/A')
        if isinstance(value, str) and len(value) > 50:
            value = value[:50] + "..."
        print(f"  [{i}] {field}: {value}")

    print(f"  [0] 完成编辑")
    print(f"  [b]ack - 返回不编辑")

    while True:
        choice = input("\n选择要编辑的字段编号 > ").strip().lower()

        if choice == '0':
            break
        elif choice == 'b':
            return persona
        elif choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(editable_fields):
                field = editable_fields[idx]
                current_value = getattr(persona, field, '')
                print(f"\n当前值：{current_value}")
                new_value = input(f"新值 > ").strip()
                if new_value:
                    setattr(persona, field, new_value)
                    print(f"已更新 {field}")
        else:
            print("无效输入")

    return persona


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Interactive persona generator with approval workflow"
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["vertexai", "anthropic", "mock"],
        default="vertexai",
        help="AI provider to use (default: vertexai)",
    )
    parser.add_argument(
        "--db",
        type=str,
        default="./data/personas.db",
        help="Path to personas database (default: ./data/personas.db)",
    )
    parser.add_argument(
        "--custom",
        action="store_true",
        help="Save to custom_personas table instead of main personas table",
    )

    # Input mode arguments
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--name",
        type=str,
        help="Name of the persona to generate (can be a celebrity name or group description like '90 后程序员')",
    )
    input_group.add_argument(
        "--prompt",
        type=str,
        help="Natural language prompt describing the persona",
    )

    # Additional parameters
    parser.add_argument(
        "--country",
        type=str,
        help="Specific country (used with --name)",
    )
    parser.add_argument(
        "--occupation",
        type=str,
        help="Specific occupation (used with --name)",
    )
    parser.add_argument(
        "--start-id",
        type=int,
        help="Starting ID for generated personas (default: auto-increment from max)",
    )

    args = parser.parse_args()

    # Load config and create AI provider
    print("Loading config...")
    config = load_config()

    if args.provider == "mock":
        print("Using Mock AI provider")
        ai_provider = MockAIProvider()
    elif args.provider == "anthropic":
        print(f"Using Anthropic provider (model: {config.ai.anthropic_model})")
        ai_provider = AnthropicProvider(
            api_key=config.ai.anthropic_api_key or None,
            model=config.ai.anthropic_model,
            max_tokens=config.ai.max_tokens,
            temperature=config.ai.temperature,
            max_retries=config.ai.max_retries,
        )
    else:  # vertexai
        print(f"Using Vertex AI provider (model: {config.ai.model})")
        ai_provider = VertexAIProvider(
            project_id=config.ai.project_id,
            model=config.ai.model,
            fallback_model=config.ai.fallback_model,
            location=config.ai.location,
            max_retries=config.ai.max_retries,
        )

    # Determine target ID
    target_id = args.start_id
    if target_id is None:
        with PersonaRepository(args.db) as repo:
            all_personas = repo.get_all()
            if all_personas:
                target_id = max(p.id for p in all_personas) + 1
            else:
                target_id = 1

    # Process input
    if args.name:
        # Could be: celebrity name, group description, or ordinary name
        print(f"\n分析输入：{args.name}\n")

        # First, check if it's a celebrity or group description
        is_celebrity, info, candidates = await check_if_celebrity_and_get_info(
            ai_provider, args.name
        )

        if is_celebrity and candidates:
            # Multiple candidates - ask user to choose
            print(f"找到 {len(candidates)} 位同名名人，请选择：\n")
            for i, candidate in enumerate(candidates, 1):
                print(f"  [{i}] {candidate.get('name', 'Unknown')} - "
                      f"{candidate.get('country', '')} "
                      f"{candidate.get('occupation', '')} "
                      f"({candidate.get('birth_era', '')})")
                print(f"      {candidate.get('key_achievement', '')}")

            print(f"  [0] 都不是，按群体描述处理")

            while True:
                choice = input("\n请选择编号 > ").strip()
                if choice.isdigit():
                    idx = int(choice) - 1
                    if idx == -1:
                        # Treat as group description
                        is_celebrity = False
                        break
                    elif 0 <= idx < len(candidates):
                        # Selected a candidate
                        celebrity_name = candidates[idx].get('name', args.name)
                        print(f"\n已选择：{celebrity_name}")
                        print("正在生成档案...\n")

                        # Regenerate loop
                        while True:
                            persona = await generate_celebrity_persona(
                                ai_provider, celebrity_name, target_id
                            )
                            if persona:
                                display_persona(persona)
                                approval_choice = prompt_approval()

                                if approval_choice == 'approve':
                                    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                                    with PersonaRepository(args.db) as repo:
                                        if args.custom:
                                            repo.save_custom(persona)
                                            print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                                        else:
                                            repo.save(persona)
                                            print(f"\n已保存到数据库！ID: {persona.id}")
                                    return
                                elif approval_choice == 'regenerate':
                                    print("\n重新生成...\n")
                                    continue
                                elif approval_choice == 'edit':
                                    persona = edit_persona_fields(persona)
                                    display_persona(persona)
                                    save_choice = input("\n保存修改后的版本？[y/n] > ").strip().lower()
                                    if save_choice in ['y', 'yes', '是']:
                                        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                                        with PersonaRepository(args.db) as repo:
                                            if args.custom:
                                                repo.save_custom(persona)
                                                print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                                            else:
                                                repo.save(persona)
                                                print(f"\n已保存到数据库！ID: {persona.id}")
                                    return
                                else:  # quit
                                    print("\n已取消，未保存")
                                    return
                        return
                    else:
                        print("无效编号")
        elif is_celebrity and info.get('single_match'):
            # Single celebrity match
            celebrity_name = info['single_match'].get('name', args.name)
            print(f"识别到名人：{celebrity_name}")
            print("正在根据生平生成档案...\n")

            # Regenerate loop
            while True:
                persona = await generate_celebrity_persona(
                    ai_provider, celebrity_name, target_id
                )
                if persona:
                    display_persona(persona)
                    approval_choice = prompt_approval()

                    if approval_choice == 'approve':
                        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                        with PersonaRepository(args.db) as repo:
                            if args.custom:
                                repo.save_custom(persona)
                                print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                            else:
                                repo.save(persona)
                                print(f"\n已保存到数据库！ID: {persona.id}")
                        return
                    elif approval_choice == 'regenerate':
                        print("\n重新生成...\n")
                        continue
                    elif approval_choice == 'edit':
                        persona = edit_persona_fields(persona)
                        display_persona(persona)
                        save_choice = input("\n保存修改后的版本？[y/n] > ").strip().lower()
                        if save_choice in ['y', 'yes', '是']:
                            Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                            with PersonaRepository(args.db) as repo:
                                if args.custom:
                                    repo.save_custom(persona)
                                    print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                                else:
                                    repo.save(persona)
                                    print(f"\n已保存到数据库！ID: {persona.id}")
                        return
                    else:  # quit
                        print("\n已取消，未保存")
                        return
        else:
            # Not a celebrity - treat as group description or ordinary name
            prompt_parts = [f"生成一个叫{args.name}的人物"]
            if args.country:
                prompt_parts.append(f"来自{args.country}")
            if args.occupation:
                prompt_parts.append(f"职业是{args.occupation}")
            prompt = "，".join(prompt_parts) + "。请确保档案完整且逻辑一致。"

            print(f"按描述生成档案：{prompt}\n")

            while True:
                persona = await generate_persona_by_description(ai_provider, prompt, target_id)

                if persona:
                    display_persona(persona)
                    choice = prompt_approval()

                    if choice == 'approve':
                        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                        with PersonaRepository(args.db) as repo:
                            if args.custom:
                                repo.save_custom(persona)
                                print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                            else:
                                repo.save(persona)
                                print(f"\n已保存到数据库！ID: {persona.id}")
                        break
                    elif choice == 'regenerate':
                        print("\n重新生成...\n")
                        continue
                    elif choice == 'edit':
                        persona = edit_persona_fields(persona)
                        display_persona(persona)
                        save_choice = input("\n保存修改后的版本？[y/n] > ").strip().lower()
                        if save_choice in ['y', 'yes', '是']:
                            Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                            with PersonaRepository(args.db) as repo:
                                if args.custom:
                                    repo.save_custom(persona)
                                    print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                                else:
                                    repo.save(persona)
                                    print(f"\n已保存到数据库！ID: {persona.id}")
                            break
                    else:  # quit
                        print("\n已取消，未保存")
                        break
                else:
                    print("\n生成失败，是否重试？[y/n]")
                    if input("> ").strip().lower() != 'y':
                        break

    elif args.prompt:
        # Natural language prompt - treat as group/description
        print(f"\n根据描述生成档案：{args.prompt}\n")

        # Regenerate loop
        while True:
            persona = await generate_persona_by_description(ai_provider, args.prompt, target_id)

            if persona:
                display_persona(persona)
                choice = prompt_approval()

                if choice == 'approve':
                    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                    with PersonaRepository(args.db) as repo:
                        if args.custom:
                            repo.save_custom(persona)
                            print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                        else:
                            repo.save(persona)
                            print(f"\n已保存到数据库！ID: {persona.id}")
                    break
                elif choice == 'regenerate':
                    print("\n重新生成...\n")
                    continue
                elif choice == 'edit':
                    persona = edit_persona_fields(persona)
                    display_persona(persona)
                    save_choice = input("\n保存修改后的版本？[y/n] > ").strip().lower()
                    if save_choice in ['y', 'yes', '是']:
                        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
                        with PersonaRepository(args.db) as repo:
                            if args.custom:
                                repo.save_custom(persona)
                                print(f"\n已保存到 custom_personas 表！ID: {persona.id}")
                            else:
                                repo.save(persona)
                                print(f"\n已保存到数据库！ID: {persona.id}")
                    break
                else:  # quit
                    print("\n已取消，未保存")
                    break
            else:
                print("\n生成失败，是否重试？[y/n]")
                if input("> ").strip().lower() != 'y':
                    break
            sys.exit(1)

    # Summary
    print("\n" + "=" * 60)
    print("生成完成！")
    print(f"  数据库路径：{Path(args.db).absolute()}")
    with PersonaRepository(args.db) as repo:
        total = repo.count()
        print(f"  数据库总人数：{total}")
    print("=" * 60)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
