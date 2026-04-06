"""Player Agent for AI role-playing."""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .persona import Persona
    from .ai_provider.base import AIProvider
    from .game_engine import Phase
    from .card import Card


class PlayerAgent:
    """AI agent that role-plays a specific persona."""

    def __init__(self, persona: "Persona", ai_provider: "AIProvider"):
        """Initialize player agent.

        Args:
            persona: The persona this agent will role-play
            ai_provider: AI provider for generating responses
        """
        self.persona = persona
        self.ai_provider = ai_provider

    def generate_speech(
        self,
        phase: "Phase",
        drawn_cards: dict,
        previous_speeches: list[str],
    ) -> str:
        """Generate a speech for the current phase.

        Args:
            phase: Current game phase
            drawn_cards: Cards drawn in this phase
            previous_speeches: Speeches from previous players in this round

        Returns:
            Generated speech text
        """
        system_prompt = self.persona.to_system_prompt()
        user_message = self._build_prompt(phase, drawn_cards, previous_speeches)

        response = self.ai_provider.generate(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=500,
            temperature=0.8,
        )

        return response

    def generate_speech_v2(
        self,
        phase: "Phase",
        round_number: int,
        phase_cards: list[dict],
        all_cards_drawn: dict,
        previous_speeches_in_phase: list[str],
        context_summary: str,
    ) -> str:
        """Generate a speech for the current round (v2 flow).

        Args:
            phase: Current game phase
            round_number: Round number (1-8)
            phase_cards: Cards drawn for this phase
            all_cards_drawn: All cards drawn in the game so far
            previous_speeches_in_phase: Previous speeches in THIS phase
            context_summary: Compressed context from previous phases

        Returns:
            Generated speech text
        """
        system_prompt = self.persona.to_system_prompt()
        user_message = self._build_prompt_v2(
            phase=phase,
            round_number=round_number,
            phase_cards=phase_cards,
            all_cards_drawn=all_cards_drawn,
            previous_speeches=previous_speeches_in_phase,
            context_summary=context_summary,
        )

        response = self.ai_provider.generate(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=2048,
            temperature=0.8,
        )

        return response

    def _build_prompt(
        self,
        phase: "Phase",
        drawn_cards: dict,
        previous_speeches: list[str],
    ) -> str:
        """Build the prompt for generating a speech.

        Args:
            phase: Current game phase
            drawn_cards: Cards drawn in this phase
            previous_speeches: Previous speeches in this round

        Returns:
            Formatted prompt string
        """
        # Phase instructions
        phase_instructions = {
            1: (
                "这是第一阶段：Building Hybrid Futures。"
                "你们看到了以下卡牌，请结合你的人设背景，阐述你对这个未来场景的看法。"
            ),
            2: (
                "这是第二阶段：Forging Pathways。"
                "你们看到了新的领导者/运动卡牌，请阐述这如何影响你的处境。"
            ),
            3: (
                "这是第三阶段：Transcending Disruptions。"
                "你们看到了颠覆者卡牌，请阐述你如何在这个危机中生存、适应或繁荣。"
            ),
            4: (
                "这是第四阶段：Wrapping Up。"
                "请回顾整个旅程，分享你的最终感悟。"
            ),
        }

        # Build card descriptions
        card_desc = []
        for card_type, card in drawn_cards.items():
            if isinstance(card, list):
                for c in card:
                    card_desc.append(f"- {c.title}: {c.description}")
            else:
                card_desc.append(f"- {card.title}: {c.description}")

        cards_text = "\n".join(card_desc) if card_desc else "无"

        # Build previous speeches context
        previous_context = ""
        if previous_speeches:
            previous_context = "\n\n前面玩家的发言：\n"
            for i, speech in enumerate(previous_speeches, 1):
                previous_context += f"{i}. {speech[:100]}...\n"

        instruction = phase_instructions.get(phase.value, "")

        return f"""{instruction}

本轮卡牌：
{cards_text}
{previous_context}

请用第一人称发言，保持角色一致性。"""

    def _build_prompt_v2(
        self,
        phase: "Phase",
        round_number: int,
        phase_cards: list[dict],
        all_cards_drawn: dict,
        previous_speeches: list[str],
        context_summary: str,
    ) -> str:
        """Build the prompt for generating a speech (v2 flow).

        Args:
            phase: Current game phase
            round_number: Round number (1-8)
            phase_cards: Cards drawn for this phase
            all_cards_drawn: All cards drawn in the game so far
            previous_speeches: Previous speeches in THIS phase
            context_summary: Compressed context from previous phases

        Returns:
            Formatted prompt string
        """
        # Phase instructions
        phase_instructions = {
            1: (
                "【阶段】情景设置阶段（Building Hybrid Futures）\n"
                "这是游戏的第一个阶段。你将看到未来设定卡和时间卡。\n"
                "请结合你的人设背景，阐述你对这个未来场景的看法。\n"
                "这是你的首次发言，不需要参考其他玩家的发言。"
            ),
            2: (
                "【阶段】事件响应阶段（Forging Pathways）\n"
                "这是游戏的第二个阶段。每位玩家会抽取一张事件卡。\n"
                "请根据：1) 世界设定（第一阶段的内容） 2) 你的事件卡 3) 你的背景 4) 前面玩家的发言\n"
                "来阐述这个事件如何影响你的处境。"
            ),
            3: (
                "【阶段】身份响应阶段（Transcending Disruptions）\n"
                "这是游戏的第三个阶段。每位玩家会抽取一张身份卡（领导者/运动）。\n"
                "请结合之前所有的内容和你的新身份，阐述你如何在这个变化中生存、适应或繁荣。"
            ),
            4: (
                "【阶段】总结阶段（Wrapping Up）\n"
                "这是游戏的最后一个阶段。\n"
                "请回顾整个旅程，分享你的最终感悟和对未来的展望。"
            ),
        }

        # Build current phase card descriptions
        current_cards_text = ""
        if phase_cards:
            card_lines = []
            for card_info in phase_cards:
                card = card_info.get("card", {})
                card_type = card_info.get("type", "卡牌")
                card_lines.append(f"- [{card_type}] {card.get('title', '')}: {card.get('description', '')}")
            current_cards_text = "\n".join(card_lines)

        # Build all cards context for Phases 2+
        all_cards_context = ""
        if phase.value >= 2 and all_cards_drawn:
            all_cards_context = "\n【已抽取的所有卡牌】\n"
            for key, card in all_cards_drawn.items():
                if isinstance(card, dict):
                    all_cards_context += f"- {card.get('title', '')}: {card.get('description', '')}\n"

        # Build previous speeches context
        previous_context = ""
        if previous_speeches:
            previous_context = "\n【前面玩家的发言】\n"
            for i, speech in enumerate(previous_speeches, 1):
                # Show truncated version to save tokens
                truncated = speech[:150] + "..." if len(speech) > 150 else speech
                previous_context += f"玩家{i}: {truncated}\n"

        # Context summary from previous phases
        context_summary_text = ""
        if context_summary:
            context_summary_text = f"\n【前情提要】\n{context_summary}\n"

        instruction = phase_instructions.get(phase.value, "")

        # Add reminder about responding to previous speeches
        respond_reminder = ""
        if previous_speeches and round_number > 1:
            respond_reminder = "\n\n注意：请参考前面玩家的发言内容，在你的发言中回应或延续他们的观点。"

        return f"""{instruction}

【你的人设】
{self.persona.to_system_prompt()}

【本轮抽取的卡牌】
{current_cards_text}
{all_cards_context}
{context_summary_text}
{previous_context}
{respond_reminder}

请用第一人称发言，保持角色一致性。发言长度约 200-300 字。"""

    async def generate_speech_v2_async(
        self,
        phase: "Phase",
        round_number: int,
        phase_cards: list[dict],
        all_cards_drawn: dict,
        previous_speeches_in_phase: list[str],
        context_summary: str,
    ) -> str:
        """Generate a speech asynchronously for the current round (v2 flow).

        Args:
            phase: Current game phase
            round_number: Round number (1-8)
            phase_cards: Cards drawn for this phase
            all_cards_drawn: All cards drawn in the game so far
            previous_speeches_in_phase: Previous speeches in THIS phase
            context_summary: Compressed context from previous phases

        Returns:
            Generated speech text
        """
        system_prompt = self.persona.to_system_prompt()
        user_message = self._build_prompt_v2(
            phase=phase,
            round_number=round_number,
            phase_cards=phase_cards,
            all_cards_drawn=all_cards_drawn,
            previous_speeches=previous_speeches_in_phase,
            context_summary=context_summary,
        )

        response = await self.ai_provider.generate_async(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=2048,
            temperature=0.8,
        )

        return response

    def respond_to(self, previous_speeches: list[str]) -> str:
        """Generate a response to previous speeches (optional).

        Args:
            previous_speeches: List of previous speeches

        Returns:
            Response text or None if no response needed
        """
        # TODO: Implement optional response mechanism
        # For now, return None
        return None
