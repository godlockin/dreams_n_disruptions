"""Facilitator Agent for game hosting and summarization."""
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .ai_provider.base import AIProvider
    from .game_engine import Phase, PhaseRecord


class FacilitatorAgent:
    """AI agent that acts as the game facilitator/host."""

    def __init__(self, ai_provider: "AIProvider", ai_provider_final: Optional["AIProvider"] = None):
        """Initialize facilitator agent.

        Args:
            ai_provider: AI provider for generating responses
        """
        self.ai_provider = ai_provider
        self.ai_provider_final = ai_provider_final or ai_provider
        self._context_history: list[str] = []

    def summarize_phase(
        self,
        phase: "Phase",
        speeches: list[str],
        drawn_cards: dict,
    ) -> str:
        """Generate summary for a completed phase.

        Args:
            phase: The phase that was completed
            speeches: List of all player speeches in this phase
            drawn_cards: Cards that were drawn in this phase

        Returns:
            Facilitator's summary text
        """
        system_prompt = (
            "你是一位专业的桌游主持人，擅长总结玩家的发言并提炼关键洞见。"
            "请保持客观、中立，同时突出有趣的观点。"
        )

        speeches_text = "\n\n".join([f"玩家{i + 1}: {speech}" for i, speech in enumerate(speeches)])

        user_message = f"""请总结以下阶段 {phase} 的玩家发言：

{speeches_text}

请用简洁的语言总结关键观点和有趣的思想碰撞。"""

        try:
            response = self.ai_provider.generate(
                system_prompt=system_prompt,
                user_message=user_message,
                max_tokens=2048,
                temperature=0.7,
            )
            text = response.strip()
            if text:
                return text
        except Exception:
            pass

        fallback = "\n".join(s.strip() for s in speeches if s and s.strip())
        return fallback[:400].strip() or "（本阶段总结生成失败）"

    def compress_context(
        self,
        previous_summary: str,
        phase_record: "PhaseRecord",
    ) -> str:
        """Compress phase context for passing to next phase.

        Args:
            previous_summary: Summary from previous phases
            phase_record: Current phase record with speeches and cards

        Returns:
            Compressed context summary for next phase
        """
        system_prompt = (
            "你是一位专业的桌游主持人，擅长提炼和压缩游戏上下文信息。"
            "请将以下内容压缩为 200 字以内的摘要，保留关键信息供下一轮使用。"
        )

        # Build phase content
        phase_content = f"阶段：{phase_record.phase_name}\n"
        phase_content += f"抽取卡牌：{len(phase_record.cards_drawn)}张\n"
        phase_content += "玩家发言要点：\n"
        for i, round_rec in enumerate(phase_record.rounds, 1):
            # Truncate each speech to 100 chars for compression
            speech_preview = round_rec.speech[:100].replace("\n", " ")
            phase_content += f"玩家{i}({round_rec.player_name}): {speech_preview}...\n"

        user_message = f"""请压缩以下游戏内容：

之前的摘要：
{previous_summary if previous_summary else "无"}

本阶段内容：
{phase_content}

请输出 200 字以内的摘要，包含：
1. 本阶段抽取的关键卡牌
2. 各玩家发言的核心观点（每人一句话）
3. 整体氛围和趋势

压缩后的摘要："""

        try:
            response = self.ai_provider.generate(
                system_prompt=system_prompt,
                user_message=user_message,
                max_tokens=300,
                temperature=0.5,
            )
            text = response.strip()
            if text:
                return text
        except Exception:
            pass

        compact = phase_content.replace("\n", " ").strip()
        if previous_summary:
            combined = f"{previous_summary.strip()} | {compact}"
        else:
            combined = compact
        return combined[:200].strip() or "（上下文压缩失败）"

    def _is_complete_sentence(self, text: str) -> bool:
        """Check if text ends with a complete sentence.

        Args:
            text: The text to check

        Returns:
            True if text ends with proper punctuation indicating a complete sentence
        """
        if not text or len(text) < 50:
            return False
        # Check for sentence-ending punctuation (Chinese and English)
        complete_endings = ('。', '！', '？', '!', '?', '”', '"', '」', '』', '\n\n')
        stripped = text.rstrip()
        return any(stripped.endswith(ending) for ending in complete_endings)

    def _validate_summary(self, summary: str) -> tuple[bool, str]:
        """Validate summary completeness.

        Args:
            summary: The summary text to validate

        Returns:
            Tuple of (is_valid, reason_if_invalid)
        """
        if not summary:
            return False, "empty"
        if len(summary) < 200:
            return False, "too_short"
        if not self._is_complete_sentence(summary):
            return False, "incomplete_sentence"
        return True, ""

    def generate_final_summary(self, rounds: list[dict]) -> str:
        """Generate final comprehensive summary.

        Args:
            rounds: List of phase results from the complete game

        Returns:
            Final summary text
        """
        system_prompt = (
            "你是一位专业的桌游主持人，擅长综合整个游戏流程并给出深刻的总结。"
            "请突出玩家观点的演变、认知多样性、以及反脆弱的策略。"
            "请确保总结完整、全面，能够涵盖所有四个阶段的核心洞察。"
        )

        # Build rounds summary
        rounds_text = []
        for i, round_data in enumerate(rounds, 1):
            phase_name = round_data.get("phase", f"阶段{i}")
            summary = round_data.get("facilitator_summary", "")
            rounds_text.append(f"阶段{i} ({phase_name}): {summary}")

        full_summary = "\n\n".join(rounds_text)

        user_message = f"""请综合以下四个阶段的游戏流程，给出最终的总结：

{full_summary}

请包括：
1. 玩家观点的主要演变轨迹
2. 不同背景玩家展现的认知多样性
3. 从成功应对策略中提炼的模式

**重要要求**：
- 请确保输出完整，不要在中途截断
- 如果内容较长，请继续输出直到完成
- 总结长度应该在 800-1500 字之间
- **必须以完整的句子结束，不要用省略号或未完成的方式结尾**
- **请在结尾用一句话总结整体游戏体验**"""

        max_retries = 3
        last_response: Optional[str] = None

        for attempt in range(max_retries):
            try:
                response = self.ai_provider_final.generate(
                    system_prompt=system_prompt,
                    user_message=user_message,
                    max_tokens=4096,
                    temperature=0.7,
                )

                last_response = response
                is_valid, reason = self._validate_summary(response)

                if is_valid:
                    return response

                # Log retry reason
                print(f"[尝试 {attempt + 1}/{max_retries}] 总结验证失败 ({reason})，重试生成...")

                # Add specific instruction for retry
                retry_instruction = f"""

**注意**: 上次生成的内容在以下位置被截断或不完整。请重新生成一个完整的总结。
上次内容的最后 50 个字符："...{response[-50:] if len(response) > 50 else response}"

请确保：
1. 输出完整的 800-1500 字总结
2. 以完整的句子结束（使用句号、感叹号或问号）
3. 在结尾处有一个清晰的总结性陈述
"""
                user_message += retry_instruction

            except Exception as e:
                print(f"[尝试 {attempt + 1}/{max_retries}] 生成失败：{e}")
                if attempt == max_retries - 1:
                    raise

        # Return last response even if incomplete (better than nothing)
        if last_response:
            print(f"[警告] 返回可能不完整的总结 (长度：{len(last_response)} 字符)")
            return last_response

        raise RuntimeError("无法生成最终总结")
