"""Expert Commentator for providing multi-perspective analysis.

This module adds three expert perspectives to enrich game analysis:
- 人类学家 (Anthropologist): Cultural context, social structures, human adaptation
- 猎头 (Headhunter): Career impact, skill relevance, job market dynamics
- 心理学家 (Psychologist): Psychological responses, emotional states, motivation
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .ai_provider.base import AIProvider


class ExpertCommentator:
    """Provides expert commentary from multiple professional perspectives."""

    def __init__(self, ai_provider: "AIProvider"):
        """Initialize expert commentator.

        Args:
            ai_provider: AI provider for generating commentary
        """
        self.ai_provider = ai_provider

    def _get_expert_system_prompt(self, expert_type: str) -> str:
        """Get system prompt for specific expert type.

        Args:
            expert_type: One of 'anthropologist', 'headhunter', 'psychologist'

        Returns:
            System prompt string for the expert
        """
        prompts = {
            "anthropologist": (
                "你是一位人类学家，专注于研究文化变迁、社会结构和人类适应模式。"
                "你的视角包括：\n"
                "1. 文化背景：不同国家/地区的文化传统如何影响人们对变化的反应\n"
                "2. 社会结构：阶层、职业群体、代际差异如何塑造观点\n"
                "3. 适应模式：人类如何应对技术/社会变革，保留什么、改变什么\n"
                "4. 仪式与象征：人们赋予变化的意义和象征\n"
                "5. 集体记忆：历史经验如何影响当下的态度和选择\n"
                "请用敏锐但同理的视角，观察人类在变革中的韧性与适应力。"
            ),
            "headhunter": (
                "你是一位资深猎头顾问，专注于人才市场和职业发展。"
                "你的视角包括：\n"
                "1. 技能价值：哪些技能在变化中升值/贬值，为什么\n"
                "2. 职业流动性：不同职业/行业的人面临的机遇与挑战\n"
                "3. 人力资本：教育背景、工作经验如何转化为新环境下的竞争力\n"
                "4. 代际差异：不同年龄段求职者的优势与劣势\n"
                "5. 地域因素：国家/地区经济结构对就业机会的影响\n"
                "请用务实、市场导向的视角，分析每个人的职业处境和发展可能性。"
            ),
            "psychologist": (
                "你是一位心理学家，专注于压力情境下的人类心理反应。"
                "你的视角包括：\n"
                "1. 情绪状态：焦虑、希望、愤怒、接受等情绪的根源\n"
                "2. 应对机制：不同人格类型如何应对不确定性\n"
                "3. 动机驱动：什么在驱动人们的选择（安全感、成就感、归属感等）\n"
                "4. 认知偏差：人们如何理解和解释变化（乐观/悲观滤镜）\n"
                "5. 心理韧性：哪些因素支撑人们度过困难时期\n"
                "请用共情、专业的视角，理解每个人行为背后的心理动力。"
            ),
        }
        return prompts.get(expert_type, "")

    def _get_expert_name(self, expert_type: str) -> str:
        """Get display name for expert type."""
        names = {
            "anthropologist": "人类学家",
            "headhunter": "资深猎头顾问",
            "psychologist": "心理学家",
        }
        return names.get(expert_type, "专家")

    async def comment_on_speech(
        self,
        expert_type: str,
        player_name: str,
        player_profile: str,
        speech: str,
        card_info: str = "",
    ) -> str:
        """Generate expert commentary on a player's speech.

        Args:
            expert_type: Type of expert perspective
            player_name: Name of the player
            player_profile: Player profile string
            speech: The player's speech content
            card_info: Card drawn (if any)

        Returns:
            Expert commentary string
        """
        system_prompt = self._get_expert_system_prompt(expert_type)
        expert_name = self._get_expert_name(expert_type)

        user_message = f"""请从{expert_name}的视角，对以下玩家的发言进行简短分析评论。

玩家信息：
- 姓名：{player_name}
- 背景：{player_profile}
- 抽到的卡牌：{card_info if card_info else "无"}

玩家发言：
{speech}

请用 50-100 字进行评论，聚焦于{expert_name}的专业视角，提供有洞察力的观察。
直接返回评论内容，不要有其他说明。"""

        try:
            response = await self.ai_provider.generate_async(
                system_prompt, user_message, max_tokens=512, temperature=0.7
            )
            return response.strip()
        except Exception as e:
            return f"[{expert_name}评论生成失败：{e}]"

    async def comment_on_phase(
        self,
        expert_type: str,
        phase_name: str,
        phase_speeches: list[dict],
        cards_drawn: list[dict],
    ) -> str:
        """Generate expert commentary on an entire phase.

        Args:
            expert_type: Type of expert perspective
            phase_name: Name of the phase
            phase_speeches: List of speech records from this phase
            cards_drawn: Cards drawn in this phase

        Returns:
            Expert phase commentary string (150-300 words)
        """
        system_prompt = self._get_expert_system_prompt(expert_type)
        expert_name = self._get_expert_name(expert_type)

        # Build context from speeches
        speeches_context = "\n\n".join([
            f"### {s.get('player', {}).get('name', '玩家')}\n"
            f"背景：{s.get('player', {}).get('profile', '')}\n"
            f"发言：{s.get('speech', '')[:300]}..."
            for s in phase_speeches[:5]  # Limit context
        ])

        cards_context = "\n".join([
            f"- {c.get('type', '卡牌')}: {c.get('card', {}).get('title', '')}"
            for c in cards_drawn
        ])

        user_message = f"""请从{expert_name}的视角，对以下阶段进行综合分析评论。

阶段名称：{phase_name}

抽到的卡牌：
{cards_context}

玩家发言摘要：
{speeches_context}

请用 150-300 字进行评论，从{expert_name}的专业角度分析这个阶段的整体模式、趋势或值得注意的现象。
直接返回评论内容，不要有其他说明。"""

        try:
            response = await self.ai_provider.generate_async(
                system_prompt, user_message, max_tokens=2048, temperature=0.7
            )
            return response.strip()
        except Exception as e:
            return f"[{expert_name}阶段评论生成失败：{e}]"

    def generate_cross_expert_dialogue(
        self,
        topic: str,
        anthropologist_comment: str,
        headhunter_comment: str,
        psychologist_comment: str,
    ) -> str:
        """Generate a synthesized dialogue between the three experts.

        Args:
            topic: Discussion topic
            anthropologist_comment: Anthropologist's analysis
            headhunter_comment: Headhunter's analysis
            psychologist_comment: Psychologist's analysis

        Returns:
            A dialogue string showing how the three perspectives interact
        """
        # This could be enhanced with AI to generate actual dialogue
        # For now, return a formatted synthesis
        dialogue = []
        dialogue.append(f"**关于「{topic}」的三方对话**\n")
        dialogue.append(f"🏛️ **人类学家**: {anthropologist_comment}\n")
        dialogue.append(f"💼 **猎头顾问**: {headhunter_comment}\n")
        dialogue.append(f"🧠 **心理学家**: {psychologist_comment}\n")
        return "\n".join(dialogue)

    async def generate_final_synthesis(
        self,
        topic: str,
        all_phase_data: list[dict],
    ) -> str:
        """Generate a comprehensive final analysis from all three perspectives.

        Args:
            topic: Discussion topic
            all_phase_data: Complete game phase data

        Returns:
            Comprehensive synthesis string (500-800 words)
        """
        user_message = f"""请整合人类学家、猎头顾问、心理学家三个视角，对以下游戏过程进行综合性深度分析。

议题：{topic}

游戏过程包含 {len(all_phase_data)} 个阶段，涉及多位不同背景的玩家。

请从三个视角分别给出 200-300 字的综合分析：

**人类学家视角**：关注文化模式、社会结构、适应策略
**猎头顾问视角**：关注技能变迁、职业流动、人力资本
**心理学家视角**：关注情绪反应、应对机制、心理韧性

直接返回分析内容，使用清晰的三段式结构。"""

        system_prompt = (
            "你是一位整合型分析专家，能够融合人类学、职业发展、心理学三个视角进行综合分析。"
            "你的分析应该：1) 有深度和洞察力 2) 基于具体观察而非泛泛而谈 "
            "3) 展现三个学科的不同关注点和解释框架 4) 帮助读者理解复杂现象的多面性。"
        )

        try:
            response = await self.ai_provider.generate_async(
                system_prompt, user_message, max_tokens=2048, temperature=0.7
            )
            return response.strip()
        except Exception as e:
            return f"[综合分析生成失败：{e}]"

    def build_game_digest(
        self,
        result: dict,
        label: str,
        max_speech_chars: int = 160,
        max_summary_chars: int = 500,
    ) -> str:
        intro = result.get("intro", {})
        topic = intro.get("topic", "")
        personas = intro.get("personas", [])
        phases = result.get("phases", [])

        lines: list[str] = []
        lines.append(f"=== {label} ===")
        if topic:
            lines.append(f"议题：{topic}")

        if personas:
            lines.append("玩家：")
            for p in personas:
                pid = p.get("id", "")
                name = p.get("name", "")
                country = p.get("country", "")
                gender = p.get("gender", "")
                age_group = p.get("age_group", "")
                occupation = p.get("occupation", "")
                lines.append(f"- {pid} {name} | {country} | {gender} | {age_group} | {occupation}")

        for idx, phase in enumerate(phases, 1):
            phase_name = phase.get("phase") or phase.get("phase_name") or f"阶段{idx}"
            lines.append("")
            lines.append(f"## {phase_name}")

            cards = phase.get("cards_drawn") or []
            if isinstance(cards, list) and cards:
                card_titles: list[str] = []
                for c in cards:
                    if not isinstance(c, dict):
                        continue
                    ctype = c.get("type") or "卡"
                    card = c.get("card") or {}
                    title = card.get("title") if isinstance(card, dict) else None
                    if isinstance(title, str) and title.strip():
                        card_titles.append(f"{ctype}:{title.strip()}")
                if card_titles:
                    lines.append("卡牌：" + "；".join(card_titles[:12]))

            rounds = phase.get("rounds") or []
            if isinstance(rounds, list) and rounds:
                for r in rounds:
                    if not isinstance(r, dict):
                        continue
                    player = r.get("player") or {}
                    player_name = player.get("name") if isinstance(player, dict) else None
                    speech = r.get("speech") or ""
                    if not isinstance(speech, str):
                        speech = str(speech)
                    speech_preview = speech.replace("\n", " ").strip()[:max_speech_chars]
                    if isinstance(player_name, str) and player_name.strip():
                        lines.append(f"- {player_name.strip()}: {speech_preview}")

            facilitator_summary = phase.get("facilitator_summary") or ""
            if isinstance(facilitator_summary, str) and facilitator_summary.strip():
                lines.append("主持人小结：" + facilitator_summary.strip()[:max_summary_chars])

        final_summary = result.get("final_summary") or ""
        if isinstance(final_summary, str) and final_summary.strip():
            lines.append("")
            lines.append("## 最终总结")
            lines.append(final_summary.strip()[:max_summary_chars])

        return "\n".join(lines)

    async def compare_two_results(
        self,
        label_a: str,
        result_a: dict,
        label_b: str,
        result_b: dict,
        topic_override: str | None = None,
    ) -> dict:
        topic_a = (result_a.get("intro") or {}).get("topic") or ""
        topic_b = (result_b.get("intro") or {}).get("topic") or ""
        topic = topic_override or topic_a or topic_b

        digest_a = self.build_game_digest(result_a, label_a)
        digest_b = self.build_game_digest(result_b, label_b)

        expert_types = ["anthropologist", "headhunter", "psychologist"]
        expert_results: dict[str, str] = {}

        for expert_type in expert_types:
            expert_name = self._get_expert_name(expert_type)
            system_prompt = self._get_expert_system_prompt(expert_type)
            user_message = f"""请你以{expert_name}的身份，对比分析两份桌游模拟结果，并给出评价与总结。

对比目标：
- 识别两份结果在叙事质量、观点多样性、对玩家画像的一致性、可执行性洞察方面的差异
- 指出各自优势/短板，并给出改进建议

议题：{topic}

结果 A（{label_a}）摘要：
{digest_a}

结果 B（{label_b}）摘要：
{digest_b}

请按以下结构输出：
1) 关键差异（3-5 条）
2) A 的优势（3 条）& 风险/不足（3 条）
3) B 的优势（3 条）& 风险/不足（3 条）
4) 维度打分（每项 1-10 分，并说明理由，给出 A/B 两列）：
   - 画像一致性
   - 观点多样性
   - 叙事连贯性
   - 洞察可执行性
   - 表达清晰度
5) 你倾向选择哪一个作为更好的输出（A 或 B），并用 2-4 句话解释
6) 下一轮实验建议（2-3 条，具体可操作）
"""
            try:
                response = await self.ai_provider.generate_async(
                    system_prompt,
                    user_message,
                    max_tokens=2048,
                    temperature=0.5,
                )
                expert_results[expert_type] = response.strip()
            except Exception as e:
                expert_results[expert_type] = f"[{expert_name}对比分析生成失败：{e}]"

        synthesis_system = (
            "你是一位跨学科评审主席，负责整合人类学家、猎头顾问、心理学家的对比意见，"
            "形成一份可直接用于汇报的对比评价与结论。要求：具体、可操作、避免空泛。"
        )
        synthesis_user = f"""请整合三位专家的对比意见，输出一份最终对比总结。

议题：{topic}
结果 A：{label_a}
结果 B：{label_b}

人类学家观点：
{expert_results.get("anthropologist","")}

猎头顾问观点：
{expert_results.get("headhunter","")}

心理学家观点：
{expert_results.get("psychologist","")}

请输出：
- 总体结论（1 段）
- 胜出方（A 或 B）与原因（3-5 条要点）
- 两边各自最该改的 3 件事（分 A/B）
- 下一轮对比实验如何做得更公平（3 条）
"""
        try:
            synthesis = await self.ai_provider.generate_async(
                synthesis_system, synthesis_user, max_tokens=2048, temperature=0.4
            )
            synthesis_text = synthesis.strip()
        except Exception as e:
            synthesis_text = f"[综合对比总结生成失败：{e}]"

        return {
            "topic": topic,
            "label_a": label_a,
            "label_b": label_b,
            "experts": {
                "anthropologist": expert_results.get("anthropologist", ""),
                "headhunter": expert_results.get("headhunter", ""),
                "psychologist": expert_results.get("psychologist", ""),
            },
            "synthesis": synthesis_text,
        }

    def format_comparison_markdown(self, comparison: dict) -> str:
        topic = comparison.get("topic", "")
        label_a = comparison.get("label_a", "A")
        label_b = comparison.get("label_b", "B")
        experts = comparison.get("experts", {})
        synthesis = comparison.get("synthesis", "")

        parts: list[str] = []
        parts.append("# 对比分析报告")
        if topic:
            parts.append(f"\n## 议题\n{topic}")
        parts.append(f"\n## 对比对象\n- A：{label_a}\n- B：{label_b}")
        parts.append("\n## 领域专家对比意见")
        parts.append("\n### 人类学家\n" + (experts.get("anthropologist") or ""))
        parts.append("\n### 资深猎头顾问\n" + (experts.get("headhunter") or ""))
        parts.append("\n### 心理学家\n" + (experts.get("psychologist") or ""))
        parts.append("\n## 综合结论\n" + (synthesis or ""))
        return "\n".join(parts).strip() + "\n"
